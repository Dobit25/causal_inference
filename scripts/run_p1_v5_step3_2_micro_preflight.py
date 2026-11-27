"""Stage 3 Step 3.2 Micro-Preflight on a small DEV sample using local Ollama (0 external API)."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import (  # noqa: E402
    NODE_STRATA,
    allocate_cell_a_strata,
    generate_cohort_scenes,
)
from fourgraph.p1_v5_text_and_audit import (  # noqa: E402
    OllamaParaphraser,
    build_scene_text_blocks,
    compute_corpus_diversity,
    sample_human_audit_blocks,
)
from fourgraph.semantic_stress_dev_contract import rule_baseline  # noqa: E402

FULL_DEV_BLOCK_ESTIMATE = 816
PILOT20_QUOTAS: dict[str, int] = {
    "negation_retraction": 4,
    "hypothesis": 4,
    "association_indirect": 4,
    "multisentence": 3,
    "internal_conflict": 3,
    "direct_paraphrase_passive": 2,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P1V5 Step 3.2 DEV micro-preflight via local Ollama.")
    parser.add_argument("--per-stratum", type=int, default=1, help="DEV scenes sampled per node stratum (default: 1)")
    parser.add_argument("--model", default="qwen2.5:7b-instruct-q4_K_M", help="Local Ollama model tag")
    parser.add_argument("--temperature", type=float, default=0.45, help="Generation temperature (default: 0.45)")
    parser.add_argument("--num-ctx", type=int, default=2048, help="Ollama context window (default: 2048)")
    parser.add_argument(
        "--reject-verbatim",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Reject exact normalized copies of base_text during paraphrasing (default: True)",
    )
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-request timeout seconds")
    parser.add_argument("--seed", type=int, default=20261126, help="Deterministic generation seed")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_step3_2_micro_preflight.json",
        help="Output JSON report path",
    )
    parser.add_argument(
        "--blind-out",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_step3_2_blind_audit_20.json",
        help="Output JSON path for 20-block blind human audit timing pilot",
    )
    parser.add_argument(
        "--key-out",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_step3_2_grading_key_20.json",
        help="Output JSON path for 20-block audit grading key",
    )
    args = parser.parse_args()

    all_dev_scenes = generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=20)
    cell_a_alloc, _ = allocate_cell_a_strata(all_dev_scenes)

    picked = []
    for stratum_id, _ in NODE_STRATA:
        matches = [sc for sc in all_dev_scenes if sc.stratum_id == stratum_id]
        picked.extend(matches[: args.per_stratum])

    raw_blocks = []
    for sc in picked:
        raw_blocks.extend(build_scene_text_blocks(sc, cell_a_alloc[sc.scene_id], cell="A"))

    stratum_counts = dict(sorted(Counter(b["stratum"] for b in raw_blocks).items()))
    base_diversity = compute_corpus_diversity([b["base_text"] for b in raw_blocks])

    paraphraser = OllamaParaphraser(
        model=args.model,
        temperature=args.temperature,
        timeout_s=args.timeout,
        num_ctx=args.num_ctx,
        reject_verbatim_copy=args.reject_verbatim,
    )
    t0 = time.perf_counter()
    res = paraphraser.paraphrase_corpus(raw_blocks, seed=args.seed)
    elapsed_s = time.perf_counter() - t0

    blocks_out = res["blocks"]
    block_count = len(blocks_out)
    sec_per_block = elapsed_s / block_count if block_count else 0.0
    projected_full_dev_min = (FULL_DEV_BLOCK_ESTIMATE * sec_per_block) / 60.0
    first_attempt_pass = sum(
        1 for b in blocks_out if not b["used_base_fallback"] and b["paraphrase_attempts"] == 1
    )
    accepted_count = sum(1 for b in blocks_out if not b["used_base_fallback"])

    rb_stats: dict[str, dict[str, int]] = {}
    for st in sorted(stratum_counts):
        rb_stats[st] = {"n": 0, "directed": 0, "correct_dir": 0, "uncertain": 0, "no_ev": 0}
    for b in blocks_out:
        st = b["stratum"]
        row = rb_stats[st]
        row["n"] += 1
        rb = rule_baseline(
            {
                "requested_pair": {"pair_id": b["pair_id"], "A": b["alias_a"], "B": b["alias_b"]},
                "sentences": [{"sentence_id": "S1", "text": b["text"]}],
            }
        )
        if rb["status"] == "DIRECTED":
            row["directed"] += 1
            true_src = b["alias_a"] if b["true_directed_edge"][0] == b["canonical_pair"][0] else b["alias_b"]
            if rb["cause"] == true_src:
                row["correct_dir"] += 1
        elif rb["status"] == "PROCESSING_UNCERTAIN":
            row["uncertain"] += 1
        else:
            row["no_ev"] += 1

    payload = {
        "cohort": "DEV",
        "sampled_scene_ids": [sc.scene_id for sc in picked],
        "sampled_scene_count": len(picked),
        "block_count": block_count,
        "stratum_counts": stratum_counts,
        "timing": {
            "elapsed_s": elapsed_s,
            "sec_per_block": sec_per_block,
            "projected_full_dev_blocks": FULL_DEV_BLOCK_ESTIMATE,
            "projected_full_dev_minutes": projected_full_dev_min,
        },
        "telemetry": {
            **res["telemetry"],
            "accepted_count": accepted_count,
            "accepted_rate": accepted_count / block_count if block_count else 0.0,
            "first_attempt_pass_count": first_attempt_pass,
            "first_attempt_pass_rate": first_attempt_pass / block_count if block_count else 0.0,
            "num_ctx": args.num_ctx,
        },
        "base_diversity": base_diversity,
        "paraphrase_diversity": res["diversity"],
        "rule_baseline_by_stratum": rb_stats,
        "blocks": blocks_out,
    }

    pilot_20 = sample_human_audit_blocks(
        blocks_out,
        [],
        seed="P1V5_STEP3_2_PILOT20_SEED_20261126",
        quotas_cell_a=PILOT20_QUOTAS,
        quota_cell_b=0,
    )
    args.blind_out.parent.mkdir(parents=True, exist_ok=True)
    args.blind_out.write_text(json.dumps(pilot_20["blind_items"], indent=2) + "\n", encoding="utf-8")
    args.key_out.parent.mkdir(parents=True, exist_ok=True)
    args.key_out.write_text(json.dumps(pilot_20["grading_key"], indent=2) + "\n", encoding="utf-8")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    tel = payload["telemetry"]
    p_div = payload["paraphrase_diversity"]
    print(
        f"[MICRO-PREFLIGHT] scenes={len(picked)} blocks={block_count} "
        f"elapsed={elapsed_s:.2f}s ({sec_per_block:.2f}s/block, eta_816={projected_full_dev_min:.1f}m)"
    )
    print(
        f"  first_pass={first_attempt_pass}/{block_count} ({100*tel['first_attempt_pass_rate']:.1f}%) "
        f"accepted={accepted_count}/{block_count} fallback={tel['fallback_to_base_count']} "
        f"verbatim={tel['verbatim_copy_count']} attempts={tel['total_attempts']} "
        f"rejections={tel['mechanical_rejections']} reasons={tel['rejection_reasons']}"
    )
    print(
        f"  base_d1={base_diversity['distinct_1']:.3f} -> para_d1={p_div['distinct_1']:.3f} | "
        f"base_sb4={base_diversity['self_bleu_4']:.3f} -> para_sb4={p_div['self_bleu_4']:.3f}"
    )
    for st, row in sorted(rb_stats.items()):
        print(
            f"  [rule_baseline] {st:26s} n={row['n']:2d} directed={row['directed']:2d} "
            f"correct={row['correct_dir']:2d} unc={row['uncertain']:2d} no_ev={row['no_ev']:2d}"
        )
    print(f"Wrote {args.out}")
    print(f"Wrote blind pilot ({len(pilot_20['blind_items'])} items): {args.blind_out}")
    print(f"Wrote grading key: {args.key_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

