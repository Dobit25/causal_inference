"""Step 3.2 Items #2 & #3 API Preflight runner (--dry-run is 0 API; --live requires explicit authorization)."""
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
    PRIMARY_OPENAI_MODEL,
    PRIMARY_REASONING_EFFORT,
    OpenAICompatibleAdapter,
    OpenAIResponsesAdapter,
    build_llm_only_request_spec,
    build_p1_request_spec,
    compute_call_cost_usd,
    evaluate_tier2b_budget_ladder,
    project_openai_budget,
    validate_llm_only_response,
    validate_p1_response,
)
from fourgraph.p1_v5_scm_generator import generate_cohort_scenes  # noqa: E402

DEV_STAT_PATH = ROOT / "data" / "manifests" / "p1_v5_dev_statistical_parents" / "dev_stat_parents.jsonl"
DEV_BLOCKS_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "dev_cell_a_blocks.jsonl"


def _load_preflight_dev_scenes(target_count: int = 5) -> list[dict[str, Any]]:
    stat_by_sid: dict[str, dict[str, Any]] = {}
    for raw in DEV_STAT_PATH.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            obj = json.loads(raw)
            sid = str(obj["scene_id"])
            if not sid.startswith("DEV_"):
                raise RuntimeError(f"Non-DEV scene forbidden in Step 3.2 preflight: {sid}")
            stat_by_sid[sid] = obj

    blocks_by_sid: dict[str, list[dict[str, Any]]] = {}
    for raw in DEV_BLOCKS_PATH.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            blk = json.loads(raw)
            sid = str(blk["scene_id"])
            if not sid.startswith("DEV_"):
                raise RuntimeError(f"Non-DEV block forbidden in Step 3.2 preflight: {sid}")
            blocks_by_sid.setdefault(sid, []).append(blk)

    dev_scenes = {sc.scene_id: sc for sc in generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=10)}
    # Pick stratified 10-20 node DEV scenes across strata 8_10 (n=10), 11_13, 14_16, 17_20
    candidates_10_20 = [
        sid for sid, st in sorted(stat_by_sid.items()) if 10 <= int(st["node_count"]) <= 20
    ]
    picked_sids: list[str] = []
    for stratum in ("8_10", "11_13", "14_16", "17_20"):
        matches = [sid for sid in candidates_10_20 if stat_by_sid[sid]["stratum_id"] == stratum]
        if matches:
            picked_sids.append(matches[0])
    for sid in candidates_10_20:
        if len(picked_sids) >= target_count:
            break
        if sid not in picked_sids:
            picked_sids.append(sid)
    picked_sids = picked_sids[:target_count]

    bundles: list[dict[str, Any]] = []
    for sid in picked_sids:
        st = stat_by_sid[sid]
        sc = dev_scenes[sid]
        bundles.append(
            {
                "scene_id": sid,
                "stratum_id": st["stratum_id"],
                "node_count": int(st["node_count"]),
                "nodes": list(sc.dag.nodes),
                "neutral_aliases": dict(sc.neutral_aliases),
                "union_skeleton": st["union_skeleton"],
                "blocks": blocks_by_sid.get(sid, []),
            }
        )
    return bundles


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Step 3.2 API Preflight (Items #2 & #3).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Build and verify payloads offline (0 API, 0 .env reads)")
    mode.add_argument("--live", action="store_true", help="Execute live API preflight calls")
    parser.add_argument("--provider", choices=("openai", "openrouter"), default="openai")
    parser.add_argument("--model", default=PRIMARY_OPENAI_MODEL)
    parser.add_argument("--provider-route", default=None, help="Pinned single upstream route (OpenRouter only)")
    parser.add_argument("--zdr", action="store_true", help="Enforce Zero Data Retention routing (OpenRouter only)")
    parser.add_argument(
        "--data-collection",
        choices=("deny", "allow"),
        default="deny",
        help="OpenRouter provider data_collection policy (default: deny)",
    )
    parser.add_argument("--scenes", type=int, default=5, help="Number of 10-20 node DEV scenes (default: 5)")
    parser.add_argument("--input-rate", type=float, default=0.0, help="Public input USD per 1M tokens")
    parser.add_argument("--output-rate", type=float, default=0.0, help="Public output USD per 1M tokens")
    parser.add_argument("--max-spend-usd", type=float, default=1.0, help="Hard spend guard for live preflight")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_step3_2_api_preflight_dry_run.json",
        help="Output JSON summary path",
    )
    args = parser.parse_args()

    bundles = _load_preflight_dev_scenes(args.scenes)
    specs: list[dict[str, Any]] = []
    for b in bundles:
        p1_spec = build_p1_request_spec(
            scene_id=b["scene_id"],
            nodes=b["nodes"],
            neutral_aliases=b["neutral_aliases"],
            union_skeleton=b["union_skeleton"],
            blocks=b["blocks"],
        )
        llm_spec = build_llm_only_request_spec(
            scene_id=b["scene_id"],
            nodes=b["nodes"],
            neutral_aliases=b["neutral_aliases"],
            blocks=b["blocks"],
        )
        specs.append(
            {
                "scene_id": b["scene_id"],
                "stratum_id": b["stratum_id"],
                "node_count": b["node_count"],
                "text_block_count": len(b["blocks"]),
                "union_pair_count": len(b["union_skeleton"]),
                "p1_spec": p1_spec,
                "llm_only_spec": llm_spec,
            }
        )

    if args.dry_run:
        rows = []
        for s in specs:
            rows.append(
                {
                    "scene_id": s["scene_id"],
                    "stratum_id": s["stratum_id"],
                    "node_count": s["node_count"],
                    "text_block_count": s["text_block_count"],
                    "union_pair_count": s["union_pair_count"],
                    "p1_prompt_chars": len(s["p1_spec"]["prompt"]),
                    "llm_only_prompt_chars": len(s["llm_only_spec"]["prompt"]),
                    "p1_prompt": s["p1_spec"]["prompt"],
                    "llm_only_prompt": s["llm_only_spec"]["prompt"],
                    "p1_schema": s["p1_spec"]["json_schema"],
                    "llm_only_schema": s["llm_only_spec"]["json_schema"],
                }
            )
        payload = {
            "mode": "DRY_RUN_ZERO_API",
            "cohort": "DEV",
            "openai_target_model": PRIMARY_OPENAI_MODEL,
            "openai_reasoning_effort": PRIMARY_REASONING_EFFORT,
            "scene_count": len(rows),
            "total_calls_planned_per_provider": len(rows) * 2,
            "scenes": rows,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(
            f"[DRY-RUN OK] scenes={len(rows)} planned_calls={len(rows) * 2} "
            f"node_counts={[r['node_count'] for r in rows]} "
            f"p1_chars={[r['p1_prompt_chars'] for r in rows]} llm_only_chars={[r['llm_only_prompt_chars'] for r in rows]}"
        )
        print(f"Wrote {args.out}")
        return 0

    _load_dotenv_if_live()
    from openai import OpenAI

    if args.provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        client = OpenAI(api_key=api_key, max_retries=0)
        adapter: Any = OpenAIResponsesAdapter(client, model=args.model)
    else:
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY not set")
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key, max_retries=0)
        adapter = OpenAICompatibleAdapter(
            client,
            model=args.model,
            provider_route=args.provider_route,
            zdr=args.zdr,
            data_collection=args.data_collection,
        )

    ckpt_path = args.out.with_suffix(".jsonl")
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    call_rows: list[dict[str, Any]] = []
    spent_usd = 0.0
    with ckpt_path.open("a", encoding="utf-8") as handle:
        for s in specs:
            for method, spec, validator in (
                ("P1", s["p1_spec"], validate_p1_response),
                ("LLM-only", s["llm_only_spec"], validate_llm_only_response),
            ):
                if spent_usd > args.max_spend_usd:
                    raise RuntimeError(f"Live spend guard exceeded: {spent_usd:.4f} > {args.max_spend_usd:.4f}")
                raw_res = adapter(spec)
                val = validator(spec, raw_res["response"])
                cost = (
                    compute_call_cost_usd(
                        raw_res["usage"], input_per_1m_usd=args.input_rate, output_per_1m_usd=args.output_rate
                    )
                    if raw_res["usage"]
                    else 0.0
                )
                spent_usd += cost
                rec = {
                    "scene_id": s["scene_id"],
                    "node_count": s["node_count"],
                    "method": method,
                    "provider": args.provider,
                    "model_requested": args.model,
                    "model_returned": raw_res["model"],
                    "provider_used": raw_res.get("provider_used"),
                    "status": raw_res["status"],
                    "request_id": raw_res["request_id"],
                    "tier1_valid": val["valid"],
                    "tier1_errors": val["errors"],
                    "candidate_count": len(val["candidates"]),
                    "usage": raw_res["usage"],
                    "cost_usd": cost,
                    "raw_text": raw_res["raw_text"],
                }
                handle.write(json.dumps(rec) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
                call_rows.append(rec)
                print(
                    f"  [{s['scene_id']} n={s['node_count']} {method:8s}] valid={val['valid']} "
                    f"status={raw_res['status']} usage={raw_res['usage']} cost=${cost:.5f}"
                )

    summary: dict[str, Any] = {
        "provider": args.provider,
        "model": args.model,
        "provider_route": args.provider_route,
        "zdr": args.zdr if args.provider == "openrouter" else None,
        "data_collection": args.data_collection if args.provider == "openrouter" else None,
        "calls": call_rows,
        "total_cost_usd": spent_usd,
    }
    if args.provider == "openai":
        summary["openai_projection"] = project_openai_budget(
            call_rows, input_per_1m_usd=args.input_rate, output_per_1m_usd=args.output_rate
        )
    else:
        p1_rows = [r for r in call_rows if r["method"] == "P1"]
        lo_rows = [r for r in call_rows if r["method"] == "LLM-only"]
        mean_p1 = sum(r["cost_usd"] for r in p1_rows) / len(p1_rows)
        mean_lo = sum(r["cost_usd"] for r in lo_rows) / len(lo_rows)
        summary["tier2b_budget_ladder"] = evaluate_tier2b_budget_ladder(mean_p1, mean_lo)
    args.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

