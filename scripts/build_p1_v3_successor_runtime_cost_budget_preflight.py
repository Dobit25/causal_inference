"""Build the offline runtime/cost/budget preflight for the sequential successor."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_successor_runtime_cost_budget_preflight.yaml"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def file_hash(path: Path) -> str:
    return digest(path.read_bytes())


def semantic_baseline(audit: dict, rates: dict) -> dict:
    calls = audit["execution"]["total_logical_calls"]
    usage = audit["usage"]
    values = {
        "observed_calls": calls,
        "input_tokens_per_call": usage["input_tokens"] / calls,
        "output_including_reasoning_tokens_per_call": usage["output_tokens_including_reasoning"] / calls,
        "reasoning_tokens_per_call": usage["reasoning_tokens"] / calls,
        "accounted_cost_usd_per_call": usage["accounted_cost_usd"] / calls,
        "latency_ms_median": audit["latency_ms"]["median"],
        "latency_ms_p95": audit["latency_ms"]["p95"],
    }
    recomputed = (values["input_tokens_per_call"] * rates["uncached_input"] + values["output_including_reasoning_tokens_per_call"] * rates["output_including_reasoning"]) / 1_000_000
    if not math.isclose(recomputed, values["accounted_cost_usd_per_call"], rel_tol=0, abs_tol=1e-12):
        raise RuntimeError("observed semantic cost does not match frozen rate card")
    return values


def calls_for(config: dict, calibration: float, validation: float) -> dict:
    w = config["workload"]
    development = w["method_development_scenes"] * w["development_B_C_calls_per_scene"] + w["A1_development_scenes"] * w["A1_calls_per_scene"]
    calibration_calls = round(calibration * w["primary_full_partial_calls_per_scene"]) + w["ambiguous_scenes_per_phase"] * w["diagnostic_calls_per_scene"] + w["nonedge_scenes_per_phase"] * w["diagnostic_calls_per_scene"]
    validation_calls = round(validation * w["primary_full_partial_calls_per_scene"]) + w["ambiguous_scenes_per_phase"] * w["diagnostic_calls_per_scene"] + w["nonedge_scenes_per_phase"] * w["diagnostic_calls_per_scene"] + w["A1_validation_scenes"] * w["A1_calls_per_scene"]
    return {"method_development": development, "semantic_calibration": calibration_calls, "threshold_validation": validation_calls, "total": development + calibration_calls + validation_calls}


def scenario(config: dict, baseline: dict, calibration: float, validation: float, label: str) -> dict:
    w, assumptions = config["workload"], config["execution_assumptions"]
    calibration_scene_count, validation_scene_count = round(calibration), round(validation)
    scenes = w["method_development_scenes"] + calibration_scene_count + validation_scene_count
    calls = calls_for(config, calibration, validation)
    bootstrap = scenes * w["bootstrap_boss_fits_per_scene"]
    single = scenes * w["single_boss_fits_per_scene"]
    input_tokens = calls["total"] * baseline["input_tokens_per_call"]
    output_tokens = calls["total"] * baseline["output_including_reasoning_tokens_per_call"]
    point_cost = calls["total"] * baseline["accounted_cost_usd_per_call"]
    return {
        "label": label,
        "scenes": {"method_development": w["method_development_scenes"], "semantic_calibration": calibration_scene_count, "threshold_validation": validation_scene_count, "total": scenes},
        "semantic_calls": calls,
        "token_projection": {"input": round(input_tokens), "output_including_reasoning": round(output_tokens), "total": round(input_tokens + output_tokens)},
        "cost_projection_usd": {"point": point_cost, "with_25_percent_reserve": point_cost * assumptions["semantic_cost_reserve_multiplier"]},
        "provider_attempt_ceiling_with_10_percent_transport_reserve": math.ceil(calls["total"] * assumptions["semantic_transport_retry_reserve"]),
        "api_rate_limit_lower_bound_hours_at_15_rpm": calls["total"] / assumptions["safe_requests_per_minute"] / 60,
        "statistical_workload": {"single_boss_fits": single, "bootstrap_boss_fits": bootstrap, "bootstrap_pure_fit_hours_median": bootstrap * assumptions["bootstrap_fit_seconds_median"] / 3600, "bootstrap_pure_fit_hours_p95": bootstrap * assumptions["bootstrap_fit_seconds_p95"] / 3600, "single_boss_pure_fit_hours_median": single * assumptions["single_boss_fit_seconds_median"] / 3600, "single_boss_pure_fit_hours_p95": single * assumptions["single_boss_fit_seconds_p95"] / 3600},
    }


def build() -> tuple[bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for dep in config["parents"].values():
        path = ROOT / dep["path"]
        if file_hash(path) != dep["sha256"]:
            raise RuntimeError(f"dependency drift: {dep['path']}")
    conformance = json.loads((ROOT / config["parents"]["conformance"]["path"]).read_text(encoding="utf-8"))
    if conformance["status"] != config["parents"]["conformance"]["required_status"] or conformance["authorization"]["next_action"] != config["parents"]["conformance"]["required_next_action"]:
        raise RuntimeError("conformance did not authorize this preflight")
    semantic = json.loads((ROOT / config["parents"]["semantic_measurement"]["path"]).read_text(encoding="utf-8"))
    statistical = json.loads((ROOT / config["parents"]["statistical_measurement"]["path"]).read_text(encoding="utf-8"))
    rates = json.loads((ROOT / config["parents"]["rate_card"]["path"]).read_text(encoding="utf-8"))["rates"]
    baseline = semantic_baseline(semantic, rates)
    expected_cal = config["workload"]["expected_calibration_scenes"]
    expected_val = config["workload"]["expected_validation_scenes"]
    expected = scenario(config, baseline, expected_cal, expected_val, "observed_like_expected_stopping")
    worst = scenario(config, baseline, config["workload"]["maximum_calibration_scenes"], config["workload"]["maximum_validation_scenes"], "registered_maxima")
    development = scenario(config, baseline, 0, 0, "method_development_only")
    # The generic scenario includes fixed calibration/validation diagnostics; remove them for dev-only.
    dev_calls = calls_for(config, 0, 0)["method_development"]
    development["semantic_calls"] = {"method_development": dev_calls, "semantic_calibration": 0, "threshold_validation": 0, "total": dev_calls}
    development["scenes"] = {"method_development": 30, "semantic_calibration": 0, "threshold_validation": 0, "total": 30}
    development["token_projection"] = {"input": round(dev_calls * baseline["input_tokens_per_call"]), "output_including_reasoning": round(dev_calls * baseline["output_including_reasoning_tokens_per_call"]), "total": round(dev_calls * (baseline["input_tokens_per_call"] + baseline["output_including_reasoning_tokens_per_call"]))}
    dev_cost = dev_calls * baseline["accounted_cost_usd_per_call"]
    development["cost_projection_usd"] = {"point": dev_cost, "with_25_percent_reserve": dev_cost * config["execution_assumptions"]["semantic_cost_reserve_multiplier"]}
    development["provider_attempt_ceiling_with_10_percent_transport_reserve"] = math.ceil(dev_calls * 1.10)
    development["api_rate_limit_lower_bound_hours_at_15_rpm"] = dev_calls / 15 / 60
    development["statistical_workload"] = {key: value for key, value in scenario(config, baseline, 0, 0, "x")["statistical_workload"].items()}
    preflight = {
        "schema_version": "fourgraph.p1_v3_successor_runtime_cost_budget_preflight.v1", "task": config["task"], "status": "PASS_OFFLINE_PLANNING_PREFLIGHT",
        "measurement_basis": {"semantic": baseline, "statistical": {"bootstrap_fit_seconds_median": statistical["runtime"]["bootstrap_boss_fit_seconds_median"], "bootstrap_fit_seconds_p95": statistical["runtime"]["bootstrap_boss_fit_seconds_p95"], "single_boss_fit_seconds_median": statistical["runtime"]["single_boss_fit_seconds_median"], "single_boss_fit_seconds_p95": statistical["runtime"]["single_boss_fit_seconds_p95"]}, "rate_card_retrieved_on": json.loads((ROOT / config["parents"]["rate_card"]["path"]).read_text(encoding="utf-8"))["retrieved_on"]},
        "scenarios": {"method_development_only": development, "expected_sequential": expected, "worst_case_registered_maxima": worst},
        "limitations": config["execution_assumptions"]["excludes_from_runtime_projection"],
        "budget_policy": config["budget_policy"], "decision": {"planning_preflight_passed": True, "whole_study_live_authorized": False, "reason": "cost_and_runtime_are_estimable_but_fresh_phase_scoped_budget_attestation_and_execution_freeze_are_required"},
        "evidence_boundary": config["evidence_boundary"], "authorization_after_preflight": config["authorization_after_pass"],
    }
    preflight_bytes = canonical(preflight) + b"\n"
    report = f"""# P1-v3 successor runtime/cost and budget preflight\n\nThis offline preflight uses the frozen Mini-medium measurement ({baseline['observed_calls']} calls) and frozen Standard rate card. Mean observed usage was {baseline['input_tokens_per_call']:.1f} input and {baseline['output_including_reasoning_tokens_per_call']:.1f} output-including-reasoning tokens per call, costing USD {baseline['accounted_cost_usd_per_call']:.6f}/call.\n\nMethod development alone projects {development['semantic_calls']['total']:,} calls, {development['statistical_workload']['bootstrap_boss_fits']:,} Bootstrap fits and USD {development['cost_projection_usd']['point']:.2f} point cost (USD {development['cost_projection_usd']['with_25_percent_reserve']:.2f} with reserve). Observed-like sequential stopping projects {expected['scenes']['total']:,} scenes, {expected['semantic_calls']['total']:,} calls, {expected['statistical_workload']['bootstrap_boss_fits']:,} Bootstrap fits and USD {expected['cost_projection_usd']['point']:.2f} (USD {expected['cost_projection_usd']['with_25_percent_reserve']:.2f} reserved). Registered maxima project {worst['scenes']['total']:,} scenes, {worst['semantic_calls']['total']:,} calls, {worst['statistical_workload']['bootstrap_boss_fits']:,} fits and USD {worst['cost_projection_usd']['point']:.2f} (USD {worst['cost_projection_usd']['with_25_percent_reserve']:.2f} reserved).\n\nThe API lower bounds at 15 RPM are {development['api_rate_limit_lower_bound_hours_at_15_rpm']:.2f}, {expected['api_rate_limit_lower_bound_hours_at_15_rpm']:.2f} and {worst['api_rate_limit_lower_bound_hours_at_15_rpm']:.2f} hours respectively. Statistical pure-fit estimates exclude JVM startup, generation, serialization and validation overhead. No prior spend attestation is treated as permission. Every live phase and registered look requires a fresh spend/limit attestation, explicit cost stop and separate execution authorization.\n\nThis checkpoint generated no study scene or API result. The only next action is an offline freeze for the 30-scene method-development preflight.\n""".encode("utf-8")
    outputs = config["outputs"]
    audit = {"schema_version": "fourgraph.p1_v3_successor_runtime_cost_budget_preflight_audit.v1", "task": config["task"], "status": "PASS_OFFLINE_PREFLIGHT", "checks": {"parent_authorized": True, "semantic_cost_recomputed_from_rate_card": True, "development_calls": dev_calls, "expected_calls": expected["semantic_calls"]["total"], "worst_case_calls": worst["semantic_calls"]["total"], "expected_bootstrap_fits": expected["statistical_workload"]["bootstrap_boss_fits"], "worst_case_bootstrap_fits": worst["statistical_workload"]["bootstrap_boss_fits"], "live_side_effects": 0}, "dependencies": [{"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": file_hash(CONFIG)}, {"path": "scripts/build_p1_v3_successor_runtime_cost_budget_preflight.py", "sha256": file_hash(Path(__file__))}, *[{"path": dep["path"], "sha256": file_hash(ROOT / dep["path"])} for dep in config["parents"].values()]], "outputs": [{"path": outputs["preflight"], "sha256": digest(preflight_bytes), "bytes": len(preflight_bytes)}, {"path": outputs["report"], "sha256": digest(report), "bytes": len(report)}], "evidence_boundary": config["evidence_boundary"], "authorization": config["authorization_after_pass"], "verdict": {"runtime_cost_preflight_passed": True, "whole_study_budget_authorized": False, "method_development_execution_authorized": False, "scene_materialization_authorized": False, "semantic_api_calls_authorized": False}}
    return preflight_bytes, canonical(audit) + b"\n", report


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); built = build(); paths = [ROOT / config["outputs"][key] for key in ("preflight", "audit", "report")]
    for path, content in zip(paths, built, strict=True):
        if args.check:
            if not path.exists() or path.read_bytes() != content: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        else: path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(content)
    print(json.dumps({"status": "PASS", "live_calls": 0, "study_scenes_materialized": 0, "check": args.check}))
    return 0


if __name__ == "__main__": raise SystemExit(main())
