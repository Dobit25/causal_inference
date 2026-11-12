#!/usr/bin/env python3
"""Run one TabCausal replacement with the official observational adapter."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p1_v4_causalarena_tranche12_baseline_worker as frozen  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-identity", required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--output-root", type=Path, required=True)
    args = ap.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    matches = [j for j in plan["jobs"] if j["method"] == "TabCausal" and j["source_identity"] == args.source_identity]
    if len(matches) != 1:
        raise RuntimeError(f"expected one frozen TabCausal job, found {len(matches)}")
    job = matches[0]
    source = ROOT / job["input_path"]
    if frozen.sha(source) != job["input_sha256"]:
        raise RuntimeError("input hash drift")
    output = args.output_root / f"{args.source_identity}.json"
    if output.exists():
        raise RuntimeError("replacement worker refuses overwrite or second attempt")
    x, nodes = frozen.load(source)
    tab_src = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal"
    sys.path.insert(0, str(tab_src))
    from tabcausal.inference import TabCausalPredictor
    from tabcausal.preprocessing import _as_two_channel

    started = time.perf_counter()
    try:
        predictor = TabCausalPredictor(tab_src / "checkpoints/tabcausal-base.pt", device="cpu")
        model_input = _as_two_channel(x)
        if model_input.shape != x.shape + (2,) or np.any(model_input[..., 1] != 0):
            raise RuntimeError("official observational two-channel adapter invariant failed")
        raw = predictor.predict_proba(model_input)[0]
        adjacency = (raw >= 0.5).astype(int)
        frozen.write(output, "TabCausal", args.source_identity, nodes, adjacency, raw,
                     time.perf_counter() - started, frozen.sha(source))
    except Exception as exc:
        frozen.fail(output, "TabCausal", args.source_identity, time.perf_counter() - started,
                    frozen.sha(source), exc)


if __name__ == "__main__":
    main()
