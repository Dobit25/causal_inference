"""Deterministic successor entry point for the S0/S1 CPDAG diagnostic.

The scientific protocol is unchanged.  This wrapper fixes the execution-only
identity defect found in v1 by sorting Single-BOSS undirected edges before
assigning pair identifiers.  It delegates all other behavior to the frozen v1
runner implementation.
"""

from __future__ import annotations

import importlib.util
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "scripts/run_p1_v3_cpdag_conditioned_diagnostic.py"
EXPECTED_BASE_SHA256 = "A869B597F8FA4338639764C5556CBB37BCF98BEC3DFDFD5DB1EA2080E986BF04"
if hashlib.sha256(BASE.read_bytes()).hexdigest().upper() != EXPECTED_BASE_SHA256:
    raise RuntimeError("base CPDAG diagnostic runner drift")
SPEC = importlib.util.spec_from_file_location("cpdag_diagnostic_base", BASE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load base CPDAG diagnostic runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)

RUNNER.CONFIG = ROOT / "configs/p1_v3_cpdag_conditioned_diagnostic_v2.yaml"
RUNNER.__file__ = __file__


def stable_pairs(graph, aliases):
    return tuple(
        RUNNER.StablePair(f"pair_{index:03d}", aliases[left], aliases[right], left, right)
        for index, (left, right) in enumerate(sorted(graph.undirected), 1)
    )


RUNNER.stable_pairs = stable_pairs

_base_build_inputs = RUNNER.build_inputs


def build_inputs(config):
    inputs, singles = _base_build_inputs(config)
    for row in inputs:
        row["public_cpdag"]["directed"] = sorted(row["public_cpdag"]["directed"])
        row["public_cpdag"]["undirected"] = sorted(row["public_cpdag"]["undirected"])
    return inputs, singles


RUNNER.build_inputs = build_inputs


if __name__ == "__main__":
    raise SystemExit(RUNNER.main())
