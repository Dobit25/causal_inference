#!/usr/bin/env python3
"""Run a graph-blind fixture for a CausalArena external baseline.

The input NPZ is required to contain only ``x`` and ``node_ids``.  This helper
never accepts a reference graph and writes only method predictions plus basic
shape/provenance metadata.  It is a conformance fixture, not a performance run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def load_input(path: Path) -> tuple[np.ndarray, list[str]]:
    with np.load(path, allow_pickle=False) as payload:
        keys = set(payload.files)
        forbidden = keys & {"g", "G", "graph", "dag", "adjacency", "A", "target"}
        if forbidden:
            raise ValueError(f"reference graph keys forbidden in fixture input: {sorted(forbidden)}")
        if keys != {"x", "node_ids"}:
            raise ValueError(f"fixture schema must be exactly x,node_ids; got {sorted(keys)}")
        x = np.asarray(payload["x"], dtype=np.float64)
        node_ids = [str(value) for value in payload["node_ids"].tolist()]
    if x.ndim == 3:
        x = x[..., 0]
    if x.ndim != 2 or x.shape[1] != len(node_ids):
        raise ValueError(f"invalid fixture shape {x.shape} for {len(node_ids)} nodes")
    if not np.isfinite(x).all():
        raise ValueError("fixture contains non-finite values")
    return x, node_ids


def standardize(x: np.ndarray) -> np.ndarray:
    std = x.std(axis=0, keepdims=True)
    std[std < 1e-8] = 1.0
    return np.clip((x - x.mean(axis=0, keepdims=True)) / std, -10.0, 10.0)


def run_pc(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    from causallearn.search.ConstraintBased.PC import pc
    from causallearn.utils.cit import fisherz

    cg = pc(standardize(x), alpha=0.05, indep_test=fisherz, stable=True, show_progress=False)
    endpoints = np.asarray(cg.G.graph)
    n = endpoints.shape[0]
    adjacency = np.zeros((n, n), dtype=np.int64)
    for left in range(n):
        for right in range(left + 1, n):
            if endpoints[left, right] == 0 and endpoints[right, left] == 0:
                continue
            if endpoints[right, left] == 1 and endpoints[left, right] == -1:
                adjacency[left, right] = 1
            elif endpoints[left, right] == 1 and endpoints[right, left] == -1:
                adjacency[right, left] = 1
            else:
                adjacency[left, right] = 1
    return endpoints.astype(float), adjacency


def run_dagma(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    from dagma.linear import DagmaLinear

    model = DagmaLinear(loss_type="l2", verbose=False, dtype=np.float64)
    # Fixture-only shortened optimization. Production remains governed by the
    # pinned upstream wrapper; this merely exercises graph-blind I/O/runtime.
    weights = model.fit(
        standardize(x), lambda1=0.02, w_threshold=0.0, T=2,
        warm_iter=50, max_iter=100, lr=0.0003, checkpoint=50,
    )
    weights = np.asarray(weights, dtype=float)
    np.fill_diagonal(weights, 0.0)
    adjacency = (np.abs(weights) >= 0.3).astype(np.int64)
    return weights, adjacency


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=("pc", "dagma"), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    x, node_ids = load_input(args.input)
    raw, adjacency = run_pc(x) if args.method == "pc" else run_dagma(x)
    if raw.shape != (len(node_ids), len(node_ids)) or adjacency.shape != raw.shape:
        raise ValueError("baseline returned an invalid matrix shape")
    np.fill_diagonal(adjacency, 0)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "fourgraph.causalarena.input_only_fixture.v1",
        "method": args.method,
        "input_sha256": sha256(args.input),
        "rows": int(x.shape[0]),
        "nodes": len(node_ids),
        "node_ids": node_ids,
        "edge_count": int(adjacency.sum()),
        "raw_matrix": raw.tolist(),
        "adjacency": adjacency.tolist(),
        "reference_graph_access": 0,
    }
    args.output.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
