"""Tier 1 Resumable TEST Runner for P1V5 v5.6: Primary (320 calls), Skeleton Oracle (160 calls), Parser/rule, and LLM-as-prior."""
from __future__ import annotations

import argparse
from collections import defaultdict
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
    OpenAIResponsesAdapter,
    compute_call_cost_usd,
    validate_llm_only_response,
    validate_p1_response,
)
from fourgraph.p1_v5_scm_generator import sample_p1v5_observations  # noqa: E402
from fourgraph.p1_v5_statistical_pipeline import (  # noqa: E402
    PRIOR_THRESHOLD_LABELS,
    TetradP1V5Runner,
    build_llm_prior_thresholds,
    deduplicate_prior_thresholds,
)
from fourgraph.p1_v5_test_runner_lib import (  # noqa: E402
    append_jsonl_record,
    load_dotenv_file,
    load_resumable_jsonl_cache,
    load_test_cohort_inputs,
    run_rule_baseline_on_test,
    sha256_file,
)

STAT_PATH_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_test_statistical_parents" / "test_stat_parents.jsonl"
CELL_A_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_a_blocks.jsonl"
CELL_B_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_b_blocks.jsonl"
OUT_DIR_DEFAULT = ROOT / "data" / "manifests" / "p1_v5_tier1_test"


def _canon_pair(u: str, v: str) -> tuple[str, str]:
    return (u, v) if u < v else (v, u)


def _execute_openai_queue(
    *,
    planned: list[tuple[str, str, str, int]],
    cache_path: Path,
    specs: dict[tuple[str, str], dict[str, Any]],
    model: str,
    input_rate: float,
    output_rate: float,
    max_spend_usd: float,
    label: str,
) -> tuple[int, float]:
    cached = load_resumable_jsonl_cache(cache_path)
    pending = [k for k in planned if k not in cached]
    spent_usd = sum(float(row.get("cost_usd", 0.0)) for row in cached.values())
    print(f"[TIER1 {label}] total={len(planned)} completed={len(cached)} pending={len(pending)} model={model}")

    if pending:
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        from openai import OpenAI

        client = OpenAI(api_key=api_key, max_retries=0)
        adapter = OpenAIResponsesAdapter(client, model=model)

        with cache_path.open("a", encoding="utf-8") as handle:
            for sid, cell, method, sample_idx in pending:
                if spent_usd > max_spend_usd:
                    raise RuntimeError(f"Tier 1 spend guard exceeded: ${spent_usd:.4f} > ${max_spend_usd:.4f}")
                bundle = specs[(sid, cell)]
                if method == "P1":
                    spec = bundle["p1_spec"]
                    validator = validate_p1_response
                elif method == "LLM-only":
                    spec = bundle["llm_only_spec"]
                    validator = validate_llm_only_response
                elif method == "Skeleton_Oracle":
                    spec = bundle["oracle_spec"]
                    validator = validate_p1_response
                else:
                    raise ValueError(f"Unsupported method={method}")

                raw_res = adapter(spec)
                if raw_res["status"] != "completed":
                    raise RuntimeError(f"Non-completed status for {(sid, cell, method, sample_idx)}: {raw_res['status']}")
                val = validator(spec, raw_res["response"])
                if not val["valid"]:
                    raise RuntimeError(f"Tier-1 invalid response for {(sid, cell, method, sample_idx)}: {val['errors']}")

                cost = (
                    compute_call_cost_usd(
                        raw_res["usage"], input_per_1m_usd=input_rate, output_per_1m_usd=output_rate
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
                    "model_requested": model,
                    "model_returned": raw_res["model"],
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
                    print(f"  [{label} {len(cached):3d}/{len(planned)}] last={(sid, cell, method, sample_idx)} spent=${spent_usd:.4f}")

    return len(cached), spent_usd


def _run_llm_as_prior_fits(
    *,
    cohort: dict[str, Any],
    primary_cache_path: Path,
    out_jsonl_path: Path,
    m_star: int,
) -> dict[str, Any]:
    if not primary_cache_path.is_file():
        raise FileNotFoundError(f"Missing frozen primary cache for LLM-as-prior: {primary_cache_path}")
    cached = load_resumable_jsonl_cache(primary_cache_path)
    stats = cohort["scene_stats"]
    scenes_obj = cohort["scenes_obj"]

    cohort_priors: dict[str, dict[str, list[tuple[str, str]]]] = {}
    for st in stats:
        sid = str(st["scene_id"])
        nodes = list(st["nodes"])
        edge_samples: dict[tuple[str, str], list[tuple[list[str], int]]] = defaultdict(list)
        per_sample_maps: list[dict[tuple[str, str], tuple[list[str], int]]] = []
        for s_idx in range(1, m_star + 1):
            key = (sid, "A", "LLM-only", s_idx)
            if key not in cached:
                raise RuntimeError(f"Incomplete LLM-only cache for LLM-as-prior: missing {key}")
            mp: dict[tuple[str, str], tuple[list[str], int]] = {}
            for e_raw, tier in cached[key]["candidates"]:
                pair = _canon_pair(str(e_raw[0]), str(e_raw[1]))
                mp[pair] = ([str(e_raw[0]), str(e_raw[1])], int(tier))
            per_sample_maps.append(mp)
        all_pairs = sorted({p for mp in per_sample_maps for p in mp})
        for pair in all_pairs:
            edge_samples[pair] = [
                mp[pair] if pair in mp else (None, 1)  # type: ignore[misc]
                for mp in per_sample_maps
            ]
        cohort_priors[sid] = build_llm_prior_thresholds(nodes, m_star, edge_samples)

    unique_labels = deduplicate_prior_thresholds(cohort_priors)
    existing = load_resumable_jsonl_cache(out_jsonl_path, key_fields=("scene_id", "threshold"))

    runner = TetradP1V5Runner()
    fit_cache: dict[tuple[str, tuple[tuple[str, str], ...]], dict[str, Any]] = {}
    total_boss_runs = 0
    with out_jsonl_path.open("a", encoding="utf-8") as handle:
        for st in stats:
            sid = str(st["scene_id"])
            sc = scenes_obj[sid]
            obs = None
            for lbl in PRIOR_THRESHOLD_LABELS:
                if (sid, lbl) in existing:
                    continue
                req_edges = tuple(sorted((str(u), str(v)) for u, v in cohort_priors[sid][lbl]))
                dedup_key = (sid, req_edges)
                if dedup_key not in fit_cache:
                    if obs is None:
                        obs = sample_p1v5_observations(sc)
                    cpdag, elapsed = runner.run_boss_with_prior(sc, obs, req_edges)
                    total_boss_runs += 1
                    fit_cache[dedup_key] = {
                        "directed": sorted([list(e) for e in cpdag.directed]),
                        "undirected": sorted([list(p) for p in cpdag.undirected]),
                        "omitted_required_edges": sorted([list(e) for e in req_edges if e not in cpdag.directed]),
                        "elapsed_s": elapsed,
                    }
                rec = {
                    "scene_id": sid,
                    "threshold": lbl,
                    "m_star": m_star,
                    "required_edges": [list(e) for e in req_edges],
                    **fit_cache[dedup_key],
                }
                append_jsonl_record(handle, rec)
                existing[(sid, lbl)] = rec

    return {
        "m_star": m_star,
        "scenes": len(stats),
        "total_rows": len(existing),
        "unique_cohort_thresholds": list(unique_labels),
        "new_boss_fits_executed": total_boss_runs,
        "total_omitted_required_edges": {
            "unique_fits": sum(len(v["omitted_required_edges"]) for v in fit_cache.values()),
            "all_rows": sum(len(r.get("omitted_required_edges", [])) for r in existing.values()),
        },
        "out_jsonl": str(out_jsonl_path),
        "out_sha256": sha256_file(out_jsonl_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P1V5 v5.6 Tier 1 TEST pipeline (strictly gated post-OSF).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Verify planned TEST payloads offline (0 API, 0 .env reads)")
    mode.add_argument("--live", action="store_true", help="Execute gated live Tier 1 TEST API calls")
    mode.add_argument("--run-rule-baseline", action="store_true", help="Run frozen P1V4 rule_baseline() on TEST Cells A & B (0 API)")
    mode.add_argument("--run-llm-as-prior", action="store_true", help="Run Tetrad Knowledge BOSS on frozen LLM-only TEST Cell A cache (0 API)")
    parser.add_argument(
        "--confirm-osf-post-dev-amended",
        action="store_true",
        help="Required confirmation gate proving OSF Post-DEV Amendment was registered before any TEST API call",
    )
    parser.add_argument("--phase", choices=("primary", "oracle", "all"), default="all")
    parser.add_argument("--model", default=PRIMARY_OPENAI_MODEL)
    parser.add_argument("--samples", type=int, default=1, help="DEV-locked m* (default: 1)")
    parser.add_argument("--input-rate", type=float, default=0.75)
    parser.add_argument("--output-rate", type=float, default=4.50)
    parser.add_argument("--max-spend-usd", type=float, default=5.00)
    parser.add_argument("--stat-path", type=Path, default=STAT_PATH_DEFAULT)
    parser.add_argument("--cell-a-path", type=Path, default=CELL_A_DEFAULT)
    parser.add_argument("--cell-b-path", type=Path, default=CELL_B_DEFAULT)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR_DEFAULT)
    args = parser.parse_args()

    if args.live and not args.confirm_osf_post_dev_amended:
        raise RuntimeError(
            "BLOCKED: --live requires --confirm-osf-post-dev-amended proving OSF Post-DEV Amendment is registered."
        )

    cohort = load_test_cohort_inputs(
        stat_path=args.stat_path, cell_a_path=args.cell_a_path, cell_b_path=args.cell_b_path
    )
    stats = cohort["scene_stats"]
    specs = cohort["specs"]

    planned_primary = [
        (str(st["scene_id"]), cell, method, s_idx)
        for s_idx in range(1, args.samples + 1)
        for cell in ("A", "B")
        for st in stats
        for method in ("P1", "LLM-only")
    ]
    planned_oracle = [
        (str(st["scene_id"]), cell, "Skeleton_Oracle", s_idx)
        for s_idx in range(1, args.samples + 1)
        for cell in ("A", "B")
        for st in stats
    ]

    if args.dry_run:
        p1_lens = [len(specs[(str(st["scene_id"]), "A")]["p1_spec"]["prompt"]) for st in stats]
        lo_lens = [len(specs[(str(st["scene_id"]), "A")]["llm_only_spec"]["prompt"]) for st in stats]
        or_lens = [len(specs[(str(st["scene_id"]), "A")]["oracle_spec"]["prompt"]) for st in stats]
        print(
            f"[TIER 1 DRY-RUN OK] test_scenes={len(stats)} samples={args.samples} "
            f"primary_calls={len(planned_primary)} oracle_calls={len(planned_oracle)} model={args.model} "
            f"p1_chars=({min(p1_lens)},{max(p1_lens)}) lo_chars=({min(lo_lens)},{max(lo_lens)}) "
            f"oracle_chars=({min(or_lens)},{max(or_lens)})"
        )
        return 0

    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.run_rule_baseline:
        rb = run_rule_baseline_on_test(stats, cohort["scenes_obj"], cohort["blocks_by_cell"])
        out_rb = args.out_dir / "tier1_rule_baseline.json"
        out_rb.write_text(json.dumps(rb, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(
            f"[TIER1 RULE BASELINE OK] cellA_pub={rb['cell_A']['total_published']} err={rb['cell_A']['total_errors']} "
            f"cellB_pub={rb['cell_B']['total_published']} err={rb['cell_B']['total_errors']}"
        )
        return 0

    primary_cache = args.out_dir / "tier1_primary_openai_calls.jsonl"
    oracle_cache = args.out_dir / "tier1_skeleton_oracle_openai_calls.jsonl"

    if args.run_llm_as_prior:
        res = _run_llm_as_prior_fits(
            cohort=cohort,
            primary_cache_path=primary_cache,
            out_jsonl_path=args.out_dir / "tier1_llm_as_prior_boss.jsonl",
            m_star=args.samples,
        )
        summary_prior = args.out_dir / "tier1_llm_as_prior_summary.json"
        summary_prior.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(
            f"[TIER1 LLM-AS-PRIOR OK] new_boss_fits={res['new_boss_fits_executed']} "
            f"unique_thresholds={res['unique_cohort_thresholds']}"
        )
        return 0

    # Live OpenAI execution (gated)
    load_dotenv_file(ROOT / ".env")
    summary: dict[str, Any] = {"model": args.model, "samples": args.samples, "phases": {}}
    if args.phase in ("primary", "all"):
        cnt, usd = _execute_openai_queue(
            planned=planned_primary,
            cache_path=primary_cache,
            specs=specs,
            model=args.model,
            input_rate=args.input_rate,
            output_rate=args.output_rate,
            max_spend_usd=args.max_spend_usd,
            label="PRIMARY",
        )
        summary["phases"]["primary"] = {"calls": cnt, "cost_usd": usd, "sha256": sha256_file(primary_cache)}
    if args.phase in ("oracle", "all"):
        remaining_guard = max(0.0, args.max_spend_usd - summary["phases"].get("primary", {}).get("cost_usd", 0.0))
        cnt, usd = _execute_openai_queue(
            planned=planned_oracle,
            cache_path=oracle_cache,
            specs=specs,
            model=args.model,
            input_rate=args.input_rate,
            output_rate=args.output_rate,
            max_spend_usd=remaining_guard,
            label="ORACLE",
        )
        summary["phases"]["oracle"] = {"calls": cnt, "cost_usd": usd, "sha256": sha256_file(oracle_cache)}

    summary_path = args.out_dir / "tier1_execution_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[TIER1 LIVE DONE] summary={summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

