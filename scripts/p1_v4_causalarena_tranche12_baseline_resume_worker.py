#!/usr/bin/env python3
"""Run exactly one missing matched-baseline identity.

This successor worker imports the frozen predictor implementation and only
narrows its execution unit from one method batch to one logical prediction.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p1_v4_causalarena_tranche12_baseline_worker as frozen  # noqa: E402


def predictor_for(method: str):
    if method == "FoundCause":
        src = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/source/foundcause"
        sys.path.insert(0, str(src))
        from predict import load_model
        import torch

        return (load_model(str(ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/checkpoints/foundcause/checkpoint.pt"), torch.device("cpu")), torch)
    if method == "TabCausal":
        src = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal"
        sys.path.insert(0, str(src))
        from tabcausal.inference import TabCausalPredictor

        return TabCausalPredictor(src / "checkpoints/tabcausal-base.pt", device="cpu")
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", required=True)
    parser.add_argument("--source-identity", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    matches = [j for j in plan["jobs"] if j["method"] == args.method and j["source_identity"] == args.source_identity]
    if len(matches) != 1:
        raise RuntimeError(f"expected one frozen job, found {len(matches)}")
    job = matches[0]
    source = ROOT / job["input_path"]
    if frozen.sha(source) != job["input_sha256"]:
        raise RuntimeError("input hash drift")
    output = args.output_root / args.method / f"{args.source_identity}.json"
    if output.exists():
        raise RuntimeError("successor worker refuses to overwrite/retry an existing record")
    x, nodes = frozen.load(source)
    started = time.perf_counter()
    try:
        raw, adjacency = frozen.predict_one(args.method, x, nodes, predictor_for(args.method))
        frozen.write(output, args.method, args.source_identity, nodes, adjacency, raw,
                     time.perf_counter() - started, frozen.sha(source))
    except Exception as exc:
        frozen.fail(output, args.method, args.source_identity, time.perf_counter() - started,
                    frozen.sha(source), exc)


if __name__ == "__main__":
    main()
