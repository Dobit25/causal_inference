"""Tier 2(b) Resumable TEST Runner: 40 stratified TEST scenes x 2 cells x m*=1 on pinned OpenRouter ZDR endpoint."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_llm_extractor import (  # noqa: E402
    OpenAICompatibleAdapter,
    compute_call_cost_usd,
    validate_llm_only_response,
    validate_p1_response,
)
from fourgraph.p1_v5_test_runner_lib import (  # noqa: E402
    TIER2B_40_SEED,
    append_jsonl_record,
    load_dotenv_file,
    load_resumable_jsonl_cache,
    load_test_cohort_inputs,
    select_tier2b_stratified_scenes,
    sha256_file,
)

STAT_PATH_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_test_statistical_parents" / "test_stat_parents.jsonl"
CELL_A_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_a_blocks.jsonl"
CELL_B_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_b_blocks.jsonl"
OUT_DIR_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_tier2b_test"

LOCKED_TIER2B_MODEL = "anthropic/claude-haiku-5.5"
LOCKED_TIER2B_PROVIDER_ROUTE = "Google"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P1V5 v5.6 Tier 2(b) stratified 40-scene TEST evaluation.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Verify 160 Tier 2(b) payloads offline (0 API, 0 .env reads)")
    mode.add_argument("--live", action="store_true", help="Execute gated live Tier 2(b) OpenRouter ZDR calls")
    parser.add_argument(
        "--confirm-osf-post-dev-amended",
        action="store_true",
        help="Required gate proving OSF Post-DEV Amendment was registered before any TEST API call",
    )
    parser.add_argument("--model", default=LOCKED_TIER2B_MODEL)
    parser.add_argument("--provider-route", default=LOCKED_TIER2B_PROVIDER_ROUTE)
    parser.add_argument("--no-zdr", action="store_true", help="Disable ZDR (forbidden for default locked config)")
    parser.add_argument("--data-collection", choices=("deny", "allow"), default="deny")
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--per-stratum", type=int, default=10)
    parser.add_argument("--input-rate", type=float, default=0.10)
    parser.add_argument("--output-rate", type=float, default=0.50)
    parser.add_argument("--max-spend-usd", type=float, default=10.00)
    parser.add_argument("--stat-path", type=Path, default=STAT_PATH_DEFAULT)
    parser.add_argument("--cell-a-path", type=Path, default=CELL_A_DEFAULT)
    parser.add_argument("--cell-b-path", type=Path, default=CELL_B_DEFAULT)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR_DEFAULT)
    args = parser.parse_args()

    if args.live and not args.confirm_osf_post_dev_amended:
        raise RuntimeError(
            "BLOCKED: --live requires --confirm-osf-post-dev-amended proving OSF Post-DEV Amendment is registered."
        )
    if args.no_zdr:
        raise RuntimeError("BLOCKED: Tier 2(b) OSF Post-DEV Amendment locks ZDR=true.")

    cohort = load_test_cohort_inputs(
        stat_path=args.stat_path, cell_a_path=args.cell_a_path, cell_b_path=args.cell_b_path
    )
    selected_sids = select_tier2b_stratified_scenes(
        cohort["scene_stats"], seed=TIER2B_40_SEED, per_stratum=args.per_stratum
    )
    specs = cohort["specs"]
    planned = [
        (sid, cell, method, s_idx)
        for s_idx in range(1, args.samples + 1)
        for cell in ("A", "B")
        for sid in selected_sids
        for method in ("P1", "LLM-only")
    ]

    if args.dry_run:
        p1_lens = [len(specs[(sid, "A")]["p1_spec"]["prompt"]) for sid in selected_sids]
        lo_lens = [len(specs[(sid, "A")]["llm_only_spec"]["prompt"]) for sid in selected_sids]
        print(
            f"[TIER 2B DRY-RUN OK] scenes={len(selected_sids)} samples={args.samples} planned_calls={len(planned)} "
            f"model={args.model} route={args.provider_route} zdr=True data_collection={args.data_collection} "
            f"p1_chars=({min(p1_lens)},{max(p1_lens)}) lo_chars=({min(lo_lens)},{max(lo_lens)})"
        )
        return 0

    load_dotenv_file(ROOT / ".env")
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")

    from openai import OpenAI

    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key, max_retries=0)
    adapter = OpenAICompatibleAdapter(
        client,
        model=args.model,
        provider_route=args.provider_route,
        zdr=True,
        data_collection=args.data_collection,
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = args.out_dir / "tier2b_openrouter_calls.jsonl"
    cached = load_resumable_jsonl_cache(cache_path)
    pending = [k for k in planned if k not in cached]
    spent_usd = sum(float(row.get("cost_usd", 0.0)) for row in cached.values())
    print(f"[TIER 2B LIVE] total={len(planned)} completed={len(cached)} pending={len(pending)} model={args.model} route={args.provider_route}")

    if pending:
        with cache_path.open("a", encoding="utf-8") as handle:
            for sid, cell, method, sample_idx in pending:
                if spent_usd > args.max_spend_usd:
                    raise RuntimeError(f"Tier 2(b) spend guard exceeded: ${spent_usd:.4f} > ${args.max_spend_usd:.4f}")
                bundle = specs[(sid, cell)]
                spec = bundle["p1_spec"] if method == "P1" else bundle["llm_only_spec"]
                validator = validate_p1_response if method == "P1" else validate_llm_only_response

                raw_res = adapter(spec)
                if raw_res["status"] != "completed":
                    raise RuntimeError(f"Non-completed status for {(sid, cell, method, sample_idx)}: {raw_res['status']}")
                if args.provider_route and raw_res.get("provider_used") != args.provider_route:
                    raise RuntimeError(
                        f"Provider route drift for {(sid, cell, method, sample_idx)}: "
                        f"expected {args.provider_route!r}, got {raw_res.get('provider_used')!r}"
                    )
                val = validator(spec, raw_res["response"])
                if not val["valid"]:
                    raise RuntimeError(f"Tier-1 invalid response for {(sid, cell, method, sample_idx)}: {val['errors']}")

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
                    "cell": cell,
                    "method": method,
                    "sample_idx": sample_idx,
                    "model_requested": args.model,
                    "model_returned": raw_res["model"],
                    "provider_used": raw_res.get("provider_used"),
                    "request_id": raw_res["request_id"],
                    "status": raw_res["status"],
                    "tier1_valid": val["valid"],
                    "candidates": [[list(e), int(t)] for e, t in val["candidates"]],
                    "usage": raw_res["usage"],
                    "cost_usd": cost,
                    "raw_text": raw_res["raw_text"],
                }
                append_jsonl_record(handle, rec)
                cached[(sid, cell, method, sample_idx)] = rec
                if len(cached) % 20 == 0 or len(cached) == len(planned):
                    print(f"  [TIER2B {len(cached):3d}/{len(planned)}] last={(sid, cell, method, sample_idx)} spent=${spent_usd:.4f}")

    summary = {
        "model": args.model,
        "provider_route": args.provider_route,
        "zdr": True,
        "data_collection": args.data_collection,
        "seed": TIER2B_40_SEED,
        "selected_scenes": selected_sids,
        "samples": args.samples,
        "total_calls": len(cached),
        "total_tokens": sum(int(r["usage"]["total_tokens"]) for r in cached.values() if r.get("usage")),
        "total_cost_usd": sum(float(r.get("cost_usd", 0.0)) for r in cached.values()),
        "cache_jsonl": str(cache_path),
        "cache_sha256": sha256_file(cache_path),
    }
    summary_path = args.out_dir / "tier2b_execution_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[TIER 2B LIVE DONE] calls={summary['total_calls']} tokens={summary['total_tokens']} cost=${summary['total_cost_usd']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

