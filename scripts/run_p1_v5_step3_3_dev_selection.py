"""Step 3.3 Resumable Runner: 40 DEV scenes x 3 samples x {P1, LLM-only} + paired 1-SE selection & Gate 1."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_dev_selection import evaluate_dev_selection  # noqa: E402
from fourgraph.p1_v5_llm_extractor import (  # noqa: E402
    PRIMARY_OPENAI_MODEL,
    OpenAIResponsesAdapter,
    build_llm_only_request_spec,
    build_p1_request_spec,
    compute_call_cost_usd,
    validate_llm_only_response,
    validate_p1_response,
)
from fourgraph.p1_v5_scm_generator import generate_cohort_scenes  # noqa: E402

DEV_STAT_PATH = ROOT / "data" / "manifests" / "p1_v5_dev_statistical_parents" / "dev_stat_parents.jsonl"
DEV_BLOCKS_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "dev_cell_a_blocks.jsonl"
OUT_DIR_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_step3_3_dev_selection"


def _load_dev_inputs() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    stats: list[dict[str, Any]] = []
    for raw in DEV_STAT_PATH.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            obj = json.loads(raw)
            sid = str(obj["scene_id"])
            if not sid.startswith("DEV_"):
                raise RuntimeError(f"Non-DEV scene forbidden in Step 3.3: {sid}")
            stats.append(obj)
    stats.sort(key=lambda r: r["scene_id"])

    blocks_by_sid: dict[str, list[dict[str, Any]]] = {}
    for raw in DEV_BLOCKS_PATH.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            blk = json.loads(raw)
            sid = str(blk["scene_id"])
            if not sid.startswith("DEV_"):
                raise RuntimeError(f"Non-DEV block forbidden in Step 3.3: {sid}")
            blocks_by_sid.setdefault(sid, []).append(blk)

    scenes_obj = {sc.scene_id: sc for sc in generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=10)}
    specs_by_sid: dict[str, dict[str, Any]] = {}
    for st in stats:
        sid = str(st["scene_id"])
        sc = scenes_obj[sid]
        blks = blocks_by_sid.get(sid, [])
        specs_by_sid[sid] = {
            "p1_spec": build_p1_request_spec(
                scene_id=sid,
                nodes=list(sc.dag.nodes),
                neutral_aliases=dict(sc.neutral_aliases),
                union_skeleton=st["union_skeleton"],
                blocks=blks,
            ),
            "llm_only_spec": build_llm_only_request_spec(
                scene_id=sid,
                nodes=list(sc.dag.nodes),
                neutral_aliases=dict(sc.neutral_aliases),
                blocks=blks,
            ),
        }
    return stats, specs_by_sid, {s["scene_id"]: s for s in stats}


def _load_call_cache(path: Path) -> dict[tuple[str, str, int], dict[str, Any]]:
    done: dict[tuple[str, str, int], dict[str, Any]] = {}
    if not path.is_file():
        return done
    valid_lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        k = (str(obj["scene_id"]), str(obj["method"]), int(obj["sample_idx"]))
        done[k] = obj
        valid_lines.append(json.dumps(obj))
    path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")
    return done


def _load_dotenv_if_live() -> None:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Step 3.3 DEV Selection (40 scenes x 3 samples x {P1, LLM-only}).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Verify 240 planned payloads offline (0 API, 0 .env reads)")
    mode.add_argument("--live", action="store_true", help="Run live OpenAI DEV calls with resumable JSONL checkpoint")
    mode.add_argument("--score-only", action="store_true", help="Score cached dev_openai_calls.jsonl offline (0 API)")
    parser.add_argument("--model", default=PRIMARY_OPENAI_MODEL)
    parser.add_argument("--samples", type=int, default=3, help="Samples per method per scene (default: 3)")
    parser.add_argument("--input-rate", type=float, default=0.75)
    parser.add_argument("--output-rate", type=float, default=4.50)
    parser.add_argument("--max-spend-usd", type=float, default=3.00)
    parser.add_argument("--n-boot", type=int, default=10000)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR_DEFAULT)
    args = parser.parse_args()

    scene_stats, specs_by_sid, _ = _load_dev_inputs()
    planned = [
        (str(st["scene_id"]), method, sample_idx)
        for sample_idx in range(1, args.samples + 1)
        for st in scene_stats
        for method in ("P1", "LLM-only")
    ]

    if args.dry_run:
        p1_chars = [len(specs_by_sid[sid]["p1_spec"]["prompt"]) for sid in specs_by_sid]
        lo_chars = [len(specs_by_sid[sid]["llm_only_spec"]["prompt"]) for sid in specs_by_sid]
        print(
            f"[STEP 3.3 DRY-RUN OK] dev_scenes={len(scene_stats)} samples={args.samples} "
            f"planned_calls={len(planned)} model={args.model} "
            f"p1_chars_range=({min(p1_chars)}, {max(p1_chars)}) llm_only_chars_range=({min(lo_chars)}, {max(lo_chars)})"
        )
        return 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = args.out_dir / "dev_openai_calls.jsonl"
    cached = _load_call_cache(cache_path)

    if args.live:
        pending = [k for k in planned if k not in cached]
        print(f"[DEV SELECTION LIVE] total={len(planned)} completed={len(cached)} pending={len(pending)} model={args.model}")
        if pending:
            _load_dotenv_if_live()
            api_key = os.environ.get("OPENAI_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError("OPENAI_API_KEY not set")
            from openai import OpenAI

            client = OpenAI(api_key=api_key, max_retries=0)
            adapter = OpenAIResponsesAdapter(client, model=args.model)
            spent_usd = sum(float(row.get("cost_usd", 0.0)) for row in cached.values())

            with cache_path.open("a", encoding="utf-8") as handle:
                for sid, method, sample_idx in pending:
                    if spent_usd > args.max_spend_usd:
                        raise RuntimeError(f"DEV spend guard exceeded: ${spent_usd:.4f} > ${args.max_spend_usd:.4f}")
                    spec = specs_by_sid[sid]["p1_spec"] if method == "P1" else specs_by_sid[sid]["llm_only_spec"]
                    validator = validate_p1_response if method == "P1" else validate_llm_only_response
                    raw_res = adapter(spec)
                    if raw_res["status"] != "completed":
                        raise RuntimeError(f"Non-completed status for {(sid, method, sample_idx)}: {raw_res['status']}")
                    val = validator(spec, raw_res["response"])
                    if not val["valid"]:
                        raise RuntimeError(f"Tier-1 invalid response for {(sid, method, sample_idx)}: {val['errors']}")
                    cost = (
                        compute_call_cost_usd(
                            raw_res["usage"], input_per_1m_usd=args.input_rate, output_per_1m_usd=args.output_rate
                        )
                        if raw_res["usage"]
                        else 0.0
                    )
                    spent_usd += cost
                    rec = {
                        "scene_id": sid,
                        "method": method,
                        "sample_idx": sample_idx,
                        "model_requested": args.model,
                        "model_returned": raw_res["model"],
                        "request_id": raw_res["request_id"],
                        "status": raw_res["status"],
                        "tier1_valid": val["valid"],
                        "candidates": [[list(e), int(t)] for e, t in val["candidates"]],
                        "usage": raw_res["usage"],
                        "cost_usd": cost,
                        "raw_text": raw_res["raw_text"],
                    }
                    handle.write(json.dumps(rec) + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                    cached[(sid, method, sample_idx)] = rec
                    if len(cached) % 20 == 0 or len(cached) == len(planned):
                        print(f"  [DEV CALLS {len(cached):3d}/{len(planned)}] last={(sid, method, sample_idx)} spent=${spent_usd:.4f}")

    missing = [k for k in planned if k not in cached]
    if missing:
        raise RuntimeError(f"Cannot score incomplete DEV cache: missing {len(missing)} calls (first={missing[0]})")

    p1_samples_by_scene: dict[str, list[list[tuple[tuple[str, str], int]]]] = {}
    lo_samples_by_scene: dict[str, list[list[tuple[tuple[str, str], int]]]] = {}
    for st in scene_stats:
        sid = str(st["scene_id"])
        p1_samples_by_scene[sid] = [
            [((str(e[0]), str(e[1])), int(t)) for e, t in cached[(sid, "P1", s_idx)]["candidates"]]
            for s_idx in range(1, args.samples + 1)
        ]
        lo_samples_by_scene[sid] = [
            [((str(e[0]), str(e[1])), int(t)) for e, t in cached[(sid, "LLM-only", s_idx)]["candidates"]]
            for s_idx in range(1, args.samples + 1)
        ]

    eval_res = evaluate_dev_selection(
        scene_stats, p1_samples_by_scene, lo_samples_by_scene, n_boot=args.n_boot
    )
    total_tokens = sum(int(r["usage"]["total_tokens"]) for r in cached.values() if r.get("usage"))
    total_cost = sum(float(r.get("cost_usd", 0.0)) for r in cached.values())
    summary = {
        "model": args.model,
        "samples_per_method": args.samples,
        "total_calls": len(planned),
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost,
        "cache_jsonl": str(cache_path),
        "cache_sha256": _sha256_file(cache_path),
        "selection": eval_res,
    }
    summary_path = args.out_dir / "dev_selection_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"[DEV SELECTION DONE] status={eval_res['status']} m*={eval_res['selected_m_star']} "
        f"m_shared_dev={eval_res['m_shared_dev']} tokens={total_tokens} cost=${total_cost:.4f}"
    )
    print(f"Wrote {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

