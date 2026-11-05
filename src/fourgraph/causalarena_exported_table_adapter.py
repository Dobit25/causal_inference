"""CausalArena's exported observation-only X table, without reference material.

The benchmark's ``obs-only`` denotes unperturbed rows. Its public X export
contains all node_ids, including some tagged ``observed=False`` in the
operational metadata. This projection retains the released table as-is; the
alternative observed-flag projection is a distinct secondary study.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np


ALLOWLIST = ("x.npy", "node_ids.npy", "n_obs.npy", "n_int.npy", "mask.npy")


def exported_observation_view(path: Path) -> tuple[np.ndarray, tuple[str, ...]]:
    with zipfile.ZipFile(path) as archive:
        members = archive.namelist()
        if len(members) != len(set(members)) or not set(ALLOWLIST).issubset(members):
            raise ValueError("Missing or duplicate allowlisted NPZ member")

        def read(name: str) -> np.ndarray:
            with archive.open(name) as handle:
                return np.load(io.BytesIO(handle.read()), allow_pickle=False)

        x, ids, n_obs, n_int, mask = (read(name) for name in ALLOWLIST)
    if x.ndim != 3 or x.shape[2] != 2 or ids.ndim != 1 or mask.shape != x.shape[:2]:
        raise ValueError("Malformed exported observation table")
    if x.shape[1] != len(ids) or not 17 <= len(ids) <= 25:
        raise ValueError("Unexpected public semantic SCM node count")
    if n_obs.shape != (1,) or n_int.shape != (1,) or int(n_obs[0]) != 1000 or int(n_int[0]) != 0:
        raise ValueError("Only 1000-row obs-only exports are permitted")
    node_ids = tuple(str(x) for x in ids)
    if len(node_ids) != len(set(node_ids)):
        raise ValueError("Duplicate node identity")
    if not np.all(x[:, :, 1] == 0) or not np.all(mask == 1):
        raise ValueError("Intervention or missing measurement in obs-only export")
    data = np.array(x[:, :, 0], dtype=np.float64, copy=True)
    if not np.isfinite(data).all():
        raise ValueError("Nonfinite observation")
    data.setflags(write=False)
    return data, node_ids
