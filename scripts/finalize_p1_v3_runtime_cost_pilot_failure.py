from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import run_p1_v3_runtime_cost_pilot_execution as runner
from fourgraph.p1_generation import scene_scm_record
from fourgraph.p1_stories import build_story_bundle, public_builder_view
from fourgraph.semantic_reliability import validate_whole_graph_response


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    cfg = yaml.safe_load(runner.CONFIG.read_text(encoding="utf-8")); runner._validate_config(cfg)
    output_paths = [ROOT / cfg["outputs"][key] for key in
                    ("generator_metrics", "boss_metrics", "semantic_metrics", "execution_audit", "report")]
    before = {path: path.read_bytes() for path in output_paths} if args.check else {}
    raw = ROOT / cfg["runtime"]["raw_root"]
    generator = runner._jsonl(raw / "generator_metrics.jsonl")
    boss = runner._jsonl(raw / "boss_metrics.jsonl")
    calls = runner._jsonl(raw / "semantic_calls.jsonl")
    incidents = runner._jsonl(raw / "execution_incidents.jsonl")
    built = runner._blueprints(cfg)
    story_cfg = yaml.safe_load((ROOT / cfg["runtime"]["story_config"]).read_text(encoding="utf-8"))
    contexts = {}
    for plan, blueprint in built:
        bundle = build_story_bundle(scene_scm_record(blueprint), story_cfg)
        pairs = runner._pairs(bundle)
        for record in bundle.public_records:
            contexts[(plan.synthetic_id, record["evidence_variant"])] = (public_builder_view(record)["story"], pairs)
    attempt_rows = []
    groups = defaultdict(list)
    for call in calls:
        _, pilot_id, variant, prompt = ("", *call["call_id"].split(":")) if call["call_id"].count(":") == 2 else (None, None, None, None)
        # call_id has exactly pilot_id:variant:prompt.
        pilot_id, variant, prompt = call["call_id"].split(":")
        story, pairs = contexts[(pilot_id, variant)]
        valid, error = True, None
        try:
            validate_whole_graph_response(json.loads(call["raw_text"]), pairs, story)
        except Exception as exc:
            valid, error = False, f"{type(exc).__name__}: {exc}"
        row = {"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_semantic_attempt_metric.v1",
               "call_id": call["call_id"], "attempt": call["attempt"], "pilot_id": pilot_id,
               "story_variant": variant, "prompt_variant": prompt, "schema_and_quote_valid": valid,
               "validation_error": error, "model_snapshot": call["model_snapshot"], "request_id": call["request_id"],
               "input_tokens": call["input_tokens"], "cached_input_tokens": call["cached_input_tokens"],
               "output_tokens": call["output_tokens"], "reasoning_tokens": call["reasoning_tokens"],
               "latency_ms": call["latency_ms"], "response_bytes": len(call["raw_text"].encode("utf-8")),
               "accounted_cost_usd": call["accounted_cost_usd"]}
        attempt_rows.append(row); groups[call["call_id"]].append(row)
    completed = sum(any(r["schema_and_quote_valid"] for r in rows) for rows in groups.values())
    terminal = sorted(call_id for call_id, rows in groups.items() if len(rows) >= 3 and not any(r["schema_and_quote_valid"] for r in rows))
    measured = [r for r in boss if r["kind"] == "measured"]
    success = [r for r in measured if r["success"]]
    fit = sorted(float(r["fit_wall_seconds"]) for r in success)
    boss_projection = statistics.median(fit) * 168000 / 3600 * 1.25
    total_cost = sum(float(r["accounted_cost_usd"]) for r in attempt_rows)
    gates = {
        "generator_successful_scenes": len(generator) == 9,
        "generator_replay_hash_matches": sum(bool(r["replay_hash_match"]) for r in generator) == 9,
        "boss_minimum_successful_measured_fits": len(success) >= 268,
        "boss_maximum_failure_rate": (len(measured)-len(success))/len(measured) <= .01,
        "boss_projected_runtime_with_reserve_lte_168_hours": boss_projection <= 168,
        "semantic_completed_logical_calls": completed == 108,
        "semantic_final_schema_success_rate": completed == 108 and not terminal,
        "semantic_first_attempt_schema_success_rate": False,
        "semantic_retry_rate": False,
        "semantic_exact_snapshot_rate": all(r["model_snapshot"] == cfg["official_rate"]["model_snapshot"] for r in attempt_rows),
        "pilot_cost_lte_hard_cap": total_cost <= cfg["scope"]["pilot_cost_cap_usd"],
        "no_unclassified_terminal_failure": True,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_execution_audit.v1",
        "task": cfg["task"], "status": "REDESIGN_REQUIRED", "pilot_completed": False,
        "counts": {"generator_scenes": len(generator), "generator_replays": 9,
                   "observation_rows": sum(r["observation_rows"] for r in generator),
                   "stories": sum(r["story_variants"] for r in generator),
                   "recorded_boss_warmups": sum(r["kind"] == "warmup" for r in boss),
                   "recorded_boss_measured_fits": len(measured), "recorded_boss_successful_fits": len(success),
                   "incident_uncheckpointed_boss_warmups": 3, "incident_uncheckpointed_boss_measured_runs": 270,
                   "semantic_planned_logical_calls": 108, "semantic_completed_logical_calls": completed,
                   "semantic_logical_calls_started": len(groups), "semantic_provider_attempts_with_responses": len(attempt_rows),
                   "semantic_provider_rejected_attempts": 1, "terminal_semantic_failures": len(terminal)},
        "runtime": {"boss_fit_median_seconds": statistics.median(fit),
                    "boss_fit_p95_seconds": fit[min(len(fit)-1, int(len(fit)*.95))],
                    "projected_bootstrap_single_worker_hours_with_reserve": boss_projection},
        "tokens": {"input": sum(r["input_tokens"] for r in attempt_rows),
                   "cached_input": sum(r["cached_input_tokens"] for r in attempt_rows),
                   "output_including_reasoning": sum(r["output_tokens"] for r in attempt_rows),
                   "reasoning": sum(r["reasoning_tokens"] or 0 for r in attempt_rows)},
        "cost": {"pilot_spend_observed_usd": total_cost, "hard_cap_usd": cfg["scope"]["pilot_cost_cap_usd"],
                 "full_study_projection_usd": None, "projection_reason": "not_estimated_after_terminal_semantic_failure"},
        "terminal_failures": terminal,
        "incident_log": incidents,
        "gates": gates, "all_gates_pass": False,
        "verdict": {"engineering_pilot_feasible": False, "action": "register_a_new_pilot_version_for_whole_graph_pair_identity_and_quote_consistency_redesign",
                    "continue_to_840_scene_study": False},
        "evidence_boundary": {"pilot_only": True, "successor_scenes_generated": 0,
                              "historical_cohorts_accessed": False, "final_holdout_accessed": False,
                              "scientific_thresholds_changed": False},
    }
    report = f"""# P1-v3 runtime/cost pilot execution

## Verdict

**REDESIGN_REQUIRED**. The engineering pilot stopped fail-closed; it did not authorize or start the 840-scene study.

## Completed measurements

- Generator: {len(generator)}/9 scenes, all 9 deterministic observation replays matched; 18,000 observation rows and 27 story variants were materialized.
- Recorded BOSS recovery run: {len(success)}/{len(measured)} measured fits succeeded after 3 warm-ups. Median fit time was {statistics.median(fit):.4f} seconds; the preregistered 168,000-fit single-worker projection with 1.25 reserve is {boss_projection:.2f} hours.
- An earlier adapter failure occurred after another 3 warm-ups and 270 measured BOSS runs but before phase metrics were checkpointed. These extra runs are disclosed as an orchestration incident and excluded from the recorded runtime distribution.

## Semantic stop

- Planned: 108 logical calls. Completed valid logical calls before the stop: {completed}; provider responses recorded: {len(attempt_rows)}.
- Terminal item: `{terminal[0] if terminal else 'none'}`. Across three registered attempts, cause/effect conflicted with the model's own exact evidence quote, so the strict validator rejected every response.
- One earlier HTTP 400 provider-schema rejection created no model response. The provider-only schema normalization fixed that compatibility issue without changing the frozen output contract or scientific validator.
- Observed token spend: {sum(r['input_tokens'] for r in attempt_rows)} input, {sum(r['output_tokens'] for r in attempt_rows)} output (including reasoning), cost ${total_cost:.6f}; below the $1.50 cap.

Because final schema success was not 100%, the protocol required stopping. No full-study cost projection is reported from this incomplete and failure-selected semantic sample.

## Boundary

No successor development/calibration/validation scene was generated, no historical cohort was accessed, and final holdout remained sealed. Prompt/model/gates were not tuned after observing this result.
""".encode("utf-8")
    outputs = cfg["outputs"]
    runner._write_jsonl(ROOT / outputs["generator_metrics"], generator)
    runner._write_jsonl(ROOT / outputs["boss_metrics"], boss)
    runner._write_jsonl(ROOT / outputs["semantic_metrics"], attempt_rows)
    (ROOT / outputs["execution_audit"]).write_bytes(runner._line(audit))
    (ROOT / outputs["report"]).write_bytes(report)
    if args.check and any(path.read_bytes() != before[path] for path in output_paths):
        raise SystemExit("pilot failure artifacts did not reproduce byte-for-byte")
    print(json.dumps({"status": audit["status"], "completed_semantic_calls": completed,
                      "terminal_failures": terminal, "observed_cost_usd": total_cost,
                      "boss_projection_hours": boss_projection,
                      "byte_replay": args.check}, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
