"""Reference-isolated CausalArena observation-only input projection.

Only five allowlisted NPZ members and three node-table fields are read. In
particular, ``g`` and graph-derived mechanism descriptions are never opened.
This module performs no discovery or reference scoring.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import numpy as np


ALLOWED_MEMBERS = ("x.npy", "node_ids.npy", "n_obs.npy", "n_int.npy", "mask.npy")


def observed_node_ids(table_path: Path, scm_id: str) -> tuple[str, ...]:
    with table_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"scm_id", "node_id", "observed"}.issubset(reader.fieldnames or ()):
            raise ValueError("Node table lacks the required identity/observability columns")
        rows = [(row["node_id"], row["observed"])
                for row in reader if row["scm_id"] == scm_id]
    if not rows or len({node for node, _ in rows}) != len(rows):
        raise ValueError("Missing or duplicate node metadata")
    if any(flag not in ("True", "False") for _, flag in rows):
        raise ValueError("Malformed observed flag")
    return tuple(node for node, flag in rows if flag == "True")


def observational_view(npz_path: Path, table_path: Path, scm_id: str) -> tuple[np.ndarray, tuple[str, ...]]:
    """Return only observed measurements and ordered observed node IDs.

    The reference graph, other NPZ metadata, intervention rows and latent
    columns cannot reach the returned view. Fail closed on nonstandard shape.
    """
    with zipfile.ZipFile(npz_path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or not set(ALLOWED_MEMBERS).issubset(names):
            raise ValueError("Missing or duplicate allowlisted NPZ members")
        def read(name: str) -> np.ndarray:
            with archive.open(name) as handle:
                return np.load(io.BytesIO(handle.read()), allow_pickle=False)
        x = read("x.npy")
        node_ids = read("node_ids.npy")
        n_obs = read("n_obs.npy")
        n_int = read("n_int.npy")
        mask = read("mask.npy")
    if x.ndim != 3 or x.shape[2] != 2 or node_ids.ndim != 1:
        raise ValueError("Unexpected CausalArena observation shape")
    if x.shape[1] != len(node_ids) or mask.shape != x.shape[:2]:
        raise ValueError("Node/mask dimensions do not match observations")
    if n_obs.shape != (1,) or n_int.shape != (1,) or int(n_obs[0]) != 1000 or int(n_int[0]) != 0:
        raise ValueError("This protocol permits exactly 1000 obs-only rows")
    if not np.all(x[:, :, 1] == 0):
        raise ValueError("Nonzero intervention channel in obs-only source")
    all_ids = tuple(str(v) for v in node_ids)
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("Duplicate node IDs in source")
    observed = set(observed_node_ids(table_path, scm_id))
    if not observed.issubset(all_ids):
        raise ValueError("Observed metadata does not map to source node IDs")
    indexes = [i for i, node in enumerate(all_ids) if node in observed]
    if not 10 <= len(indexes) <= 25:
        raise ValueError("Outside preregistered 10–25 observed-node scope")
    if not np.all(mask[:, indexes] == 1):
        raise ValueError("Missing observed measurements")
    data = np.array(x[:, indexes, 0], dtype=np.float64, copy=True)
    if not np.isfinite(data).all():
        raise ValueError("Non-finite observed measurements")
    data.setflags(write=False)
    return data, tuple(all_ids[i] for i in indexes)
