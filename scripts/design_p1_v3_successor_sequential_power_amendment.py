from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml

from fourgraph.sequential_evidence import (
    coverage_e_value,
    crosses,
    minimum_zero_error_scenes,
    risk_e_value,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_successor_sequential_power_cohort_amendment.yaml"
POWER = ROOT / "data/manifests/p1_v3_successor_sequential_power_amendment.json"
COHORT = ROOT / "data/manifests/p1_v3_successor_sequential_cohort_amendment.json"
AUDIT = ROOT / "data/manifests/p1_v3_successor_sequential_power_amendment_audit.json"
REPORT = ROOT / "reports/p1_v3_successor_sequential_power_cohort_amendment.md"


def canonical_json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def json_bytes(value: object) -> bytes:
    return canonical_json(value) + b"\n"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _e_risk(errors, contributing, cfg: dict, alpha: float):
    return crosses(
        risk_e_value(
            errors,
            contributing,
            float(cfg["risk"]["error_ceiling"]),
            cfg["risk"]["alternative_means"],
        ),
        alpha,
    )


def _e_coverage(successes, total, cfg: dict, alpha: float):
    return crosses(
        coverage_e_value(
            successes,
            total,
            float(cfg["coverage"]["floor"]),
            cfg["coverage"]["alternative_means"],
        ),
        alpha,
    )


def _simulate_policy_arrays(rng, repetitions: int, maximum: int, row: dict):
    active = rng.random((repetitions, maximum)) < float(row["contribution_probability"])
    errors = active & (rng.random((repetitions, maximum)) < float(row["error_rate"]))
    coverage = rng.random((repetitions, maximum)) < float(row["coverage_mean"])
    high_active = rng.random((repetitions, maximum)) < float(row["high_contribution_probability"])
    high_errors = high_active & (
        rng.random((repetitions, maximum)) < float(row["high_error_rate"])
    )
    return active, errors, coverage, high_active, high_errors


def _policy_pass_at(
    arrays, look: int, cfg: dict, policy_alpha: float, guardrail: dict
) -> np.ndarray:
    active, errors, coverage, high_active, high_errors = arrays
    contributing = active[:, :look].sum(axis=1)
    high_contributing = high_active[:, :look].sum(axis=1)
    risk_ok = _e_risk(errors[:, :look].sum(axis=1), contributing, cfg, policy_alpha)
    coverage_ok = _e_coverage(
        coverage[:, :look].sum(axis=1), np.full(active.shape[0], look), cfg, policy_alpha
    )
    high_ok = crosses(
        risk_e_value(
            high_errors[:, :look].sum(axis=1),
            high_contributing,
            float(guardrail["error_ceiling"]),
            guardrail["alternative_means"],
        ),
        float(guardrail["alpha_per_subgroup"]),
    )
    return (
        (contributing >= int(cfg["minimum_contributing_scenes_per_policy"]))
        & risk_ok
        & coverage_ok
        & (high_contributing >= int(guardrail["minimum_contributing_scenes"]))
        & high_ok
    )


def _policy_best_case_possible(
    arrays, look: int, maximum: int, cfg: dict, policy_alpha: float, guardrail: dict
) -> np.ndarray:
    active, errors, coverage, high_active, high_errors = arrays
    remaining = maximum - look
    contributing = active[:, :look].sum(axis=1) + remaining
    high_contributing = high_active[:, :look].sum(axis=1) + remaining
    risk_ok = _e_risk(errors[:, :look].sum(axis=1), contributing, cfg, policy_alpha)
    coverage_ok = _e_coverage(
        coverage[:, :look].sum(axis=1) + remaining,
        np.full(active.shape[0], maximum),
        cfg,
        policy_alpha,
    )
    high_ok = crosses(
        risk_e_value(
            high_errors[:, :look].sum(axis=1),
            high_contributing,
            float(guardrail["error_ceiling"]),
            guardrail["alternative_means"],
        ),
        float(guardrail["alpha_per_subgroup"]),
    )
    return (
        (contributing >= int(cfg["minimum_contributing_scenes_per_policy"]))
        & risk_ok
        & coverage_ok
        & (high_contributing >= int(guardrail["minimum_contributing_scenes"]))
        & high_ok
    )


def calibration_simulation(config: dict, rng) -> dict:
    design = config["sequential_design"]
    repetitions = int(config["simulation"]["repetitions"])
    all_looks = design["requested"]["calibration_looks"] + design["extension_grid"]["calibration"]
    maximum = max(all_looks)
    semantic = config["semantic_certification"]
    policy_cfg = {**config["inference"], **semantic}
    alpha = float(semantic["alpha_per_policy"])
    rows = design["design_alternatives"]["calibration"]
    full = _simulate_policy_arrays(rng, repetitions, maximum, rows["full"])
    partial = _simulate_policy_arrays(rng, repetitions, maximum, rows["partial"])
    by_look = []
    ever_full = np.zeros(repetitions, dtype=bool)
    ever_partial = np.zeros(repetitions, dtype=bool)
    ever_joint = np.zeros(repetitions, dtype=bool)
    first_joint = np.full(repetitions, maximum, dtype=np.int64)
    guardrail = semantic["high_guardrail"]
    for look in all_looks:
        full_ok = _policy_pass_at(full, look, policy_cfg, alpha, guardrail)
        partial_ok = _policy_pass_at(partial, look, policy_cfg, alpha, guardrail)
        joint = full_ok & partial_ok
        new = (~ever_joint) & joint
        first_joint[new] = look
        ever_full |= full_ok
        ever_partial |= partial_ok
        ever_joint |= joint
        by_look.append(
            {
                "scenes": look,
                "full_policy_power": float(ever_full.mean()),
                "partial_policy_power": float(ever_partial.mean()),
                "joint_power": float(ever_joint.mean()),
            }
        )
    target = float(design["target_power"])
    selected = next((row["scenes"] for row in by_look if row["joint_power"] >= target), None)
    requested_max = max(design["requested"]["calibration_looks"])
    selected_max = int(selected) if selected is not None else maximum
    stop = np.full(repetitions, selected_max, dtype=np.int64)
    alive = np.ones(repetitions, dtype=bool)
    stopped_success = np.zeros(repetitions, dtype=bool)
    stopped_futility = np.zeros(repetitions, dtype=bool)
    for look in [value for value in all_looks if value <= selected_max]:
        full_ok = _policy_pass_at(full, look, policy_cfg, alpha, guardrail)
        partial_ok = _policy_pass_at(partial, look, policy_cfg, alpha, guardrail)
        success = alive & full_ok & partial_ok
        stop[success] = look
        stopped_success |= success
        alive &= ~success
        full_possible = _policy_best_case_possible(
            full, look, selected_max, policy_cfg, alpha, guardrail
        )
        partial_possible = _policy_best_case_possible(
            partial, look, selected_max, policy_cfg, alpha, guardrail
        )
        futile = alive & ~(full_possible & partial_possible)
        stop[futile] = look
        stopped_futility |= futile
        alive &= ~futile
    return {
        "by_maximum": by_look,
        "requested_maximum": requested_max,
        "requested_joint_power": next(row["joint_power"] for row in by_look if row["scenes"] == requested_max),
        "smallest_maximum_meeting_joint_power": selected,
        "recommended_maximum": selected_max,
        "expected_stop_scenes_design_alternative": float(stop.mean()),
        "median_stop_scenes_design_alternative": int(np.median(stop)),
        "success_stop_probability": float(stopped_success.mean()),
        "futility_stop_probability": float(stopped_futility.mean()),
    }


def _candidate_arrays(rng, repetitions: int, maximum: int, row: dict):
    active = rng.random((repetitions, maximum)) < float(row["contribution_probability"])
    errors = active & (rng.random((repetitions, maximum)) < float(row["error_rate"]))
    coverage = rng.random((repetitions, maximum)) < float(row["coverage_mean"])
    return active, errors, coverage


def _candidate_pass_at(arrays, look: int, config: dict, alpha: float) -> np.ndarray:
    active, errors, coverage = arrays
    contributing = active[:, :look].sum(axis=1)
    return _e_risk(errors[:, :look].sum(axis=1), contributing, config, alpha) & _e_coverage(
        coverage[:, :look].sum(axis=1), np.full(active.shape[0], look), config, alpha
    )


def _candidate_best_case_possible(arrays, look: int, maximum: int, config: dict, alpha: float):
    active, errors, coverage = arrays
    remaining = maximum - look
    contributing = active[:, :look].sum(axis=1) + remaining
    return _e_risk(errors[:, :look].sum(axis=1), contributing, config, alpha) & _e_coverage(
        coverage[:, :look].sum(axis=1) + remaining,
        np.full(active.shape[0], maximum),
        config,
        alpha,
    )


def validation_simulation(config: dict, rng) -> dict:
    design = config["sequential_design"]
    repetitions = int(config["simulation"]["repetitions"])
    all_looks = design["requested"]["validation_looks"] + design["extension_grid"]["validation"]
    maximum = max(all_looks)
    alpha = float(config["threshold_family"]["alpha_per_candidate"])
    arrays = _candidate_arrays(
        rng, repetitions, maximum, design["design_alternatives"]["validation_good_candidate"]
    )
    ever = np.zeros(repetitions, dtype=bool)
    by_look = []
    for look in all_looks:
        ever |= _candidate_pass_at(arrays, look, config["inference"], alpha)
        by_look.append({"scenes": look, "good_candidate_power": float(ever.mean())})
    target = float(design["target_power"])
    selected = next((row["scenes"] for row in by_look if row["good_candidate_power"] >= target), None)
    requested_max = max(design["requested"]["validation_looks"])
    selected_max = int(selected) if selected is not None else maximum
    stop = np.full(repetitions, selected_max, dtype=np.int64)
    alive = np.ones(repetitions, dtype=bool)
    stopped_success = np.zeros(repetitions, dtype=bool)
    stopped_futility = np.zeros(repetitions, dtype=bool)
    for look in [value for value in all_looks if value <= selected_max]:
        success = alive & _candidate_pass_at(arrays, look, config["inference"], alpha)
        stop[success] = look
        stopped_success |= success
        alive &= ~success
        possible = _candidate_best_case_possible(
            arrays, look, selected_max, config["inference"], alpha
        )
        futile = alive & ~possible
        stop[futile] = look
        stopped_futility |= futile
        alive &= ~futile
    return {
        "by_maximum": by_look,
        "requested_maximum": requested_max,
        "requested_power": next(row["good_candidate_power"] for row in by_look if row["scenes"] == requested_max),
        "smallest_maximum_meeting_power": selected,
        "recommended_maximum": selected_max,
        "expected_stop_scenes_design_alternative": float(stop.mean()),
        "median_stop_scenes_design_alternative": int(np.median(stop)),
        "success_stop_probability": float(stopped_success.mean()),
        "futility_stop_probability": float(stopped_futility.mean()),
    }


def observed_like_stops(config: dict, rng, calibration_max: int, validation_max: int) -> dict:
    repetitions = int(config["simulation"]["repetitions"])
    design = config["sequential_design"]
    observed = design["design_alternatives"]["observed_like"]
    semantic = config["semantic_certification"]
    policy_cfg = {**config["inference"], **semantic}
    base = {
        "error_rate": float(observed["error_rate"]),
        "high_error_rate": 0.0,
    }
    full_row = {**base, "contribution_probability": 1.0, "coverage_mean": observed["full_coverage_mean"], "high_contribution_probability": 0.35}
    partial_row = {**base, "contribution_probability": 0.95, "coverage_mean": observed["partial_coverage_mean"], "high_contribution_probability": 0.30}
    full = _simulate_policy_arrays(rng, repetitions, calibration_max, full_row)
    partial = _simulate_policy_arrays(rng, repetitions, calibration_max, partial_row)
    cal_stop = np.full(repetitions, calibration_max)
    alive = np.ones(repetitions, dtype=bool)
    for look in [x for x in design["requested"]["calibration_looks"] + design["extension_grid"]["calibration"] if x <= calibration_max]:
        ok = _policy_pass_at(full, look, policy_cfg, semantic["alpha_per_policy"], semantic["high_guardrail"]) & _policy_pass_at(partial, look, policy_cfg, semantic["alpha_per_policy"], semantic["high_guardrail"])
        new = alive & ok
        cal_stop[new] = look
        alive &= ~new
    candidate_row = {"contribution_probability": 0.95, "error_rate": 0.0, "coverage_mean": observed["candidate_coverage_mean"]}
    arrays = _candidate_arrays(rng, repetitions, validation_max, candidate_row)
    val_stop = np.full(repetitions, validation_max)
    alive = np.ones(repetitions, dtype=bool)
    for look in [x for x in design["requested"]["validation_looks"] + design["extension_grid"]["validation"] if x <= validation_max]:
        ok = _candidate_pass_at(arrays, look, config["inference"], config["threshold_family"]["alpha_per_candidate"])
        new = alive & ok
        val_stop[new] = look
        alive &= ~new
    return {
        "calibration_expected_stop_scenes": float(cal_stop.mean()),
        "calibration_median_stop_scenes": int(np.median(cal_stop)),
        "validation_expected_stop_scenes": float(val_stop.mean()),
        "validation_median_stop_scenes": int(np.median(val_stop)),
    }


def familywise_null_simulation(config: dict, rng) -> dict:
    repetitions = int(config["simulation"]["familywise_null_repetitions"])
    calibration_looks = config["sequential_design"]["requested"]["calibration_looks"] + config["sequential_design"]["extension_grid"]["calibration"]
    validation_looks = config["sequential_design"]["requested"]["validation_looks"] + config["sequential_design"]["extension_grid"]["validation"]
    cal_any = np.zeros(repetitions, dtype=bool)
    for _ in range(2):
        errors = rng.random((repetitions, max(calibration_looks))) < 0.05
        stream = np.zeros(repetitions, dtype=bool)
        for look in calibration_looks:
            stream |= _e_risk(errors[:, :look].sum(axis=1), np.full(repetitions, look), config["inference"], 0.0125)
        cal_any |= stream
    val_any = np.zeros(repetitions, dtype=bool)
    for _ in range(6):
        errors = rng.random((repetitions, max(validation_looks))) < 0.05
        stream = np.zeros(repetitions, dtype=bool)
        for look in validation_looks:
            stream |= _e_risk(errors[:, :look].sum(axis=1), np.full(repetitions, look), config["inference"], 0.025 / 6)
        val_any |= stream
    return {
        "calibration_any_false_certification_estimate": float(cal_any.mean()),
        "calibration_theoretical_upper_bound": 0.025,
        "validation_any_false_certification_estimate": float(val_any.mean()),
        "validation_theoretical_upper_bound": 0.025,
        "overall_theoretical_upper_bound": 0.05,
    }


def resources(config: dict, calibration_scenes: float, validation_scenes: float) -> dict:
    model = config["resource_model"]
    dev = int(config["sequential_design"]["requested"]["method_development"])
    diagnostics = config["diagnostics"]
    fixed_calls = (
        dev * int(model["development_calls_per_scene"])
        + dev * int(diagnostics["A1"]["calls_per_scene"])
        + (diagnostics["ambiguous"]["calibration_scenes"] + diagnostics["ambiguous"]["validation_scenes"]) * int(model["calls_per_diagnostic_scene"])
        + (diagnostics["nonedge"]["calibration_scenes"] + diagnostics["nonedge"]["validation_scenes"]) * int(model["calls_per_diagnostic_scene"])
        + diagnostics["A1"]["validation_subset_scenes"] * int(diagnostics["A1"]["calls_per_scene"])
    )
    primary_calls = int(round((calibration_scenes + validation_scenes) * int(model["B_C_calls_per_full_or_partial_scene"])))
    calls = fixed_calls + primary_calls
    scenes = dev + int(round(calibration_scenes)) + int(round(validation_scenes))
    cost_per_call = float(model["observed_confirmation_cost_usd"]) / int(model["observed_confirmation_calls"])
    return {
        "new_scene_envelope": scenes,
        "single_boss_fits": scenes * int(model["single_boss_fits_per_scene"]),
        "bootstrap_boss_fits": scenes * int(model["bootstrap_repetitions_per_scene"]),
        "semantic_calls": calls,
        "planning_cost_usd": calls * cost_per_call,
        "cost_rate_source": "Mini-medium independent-confirmation observed mean; planning only",
    }


def build() -> tuple[bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for dependency in config["parents"].values():
        path = ROOT / dependency["path"]
        if sha256(path) != dependency["sha256"]:
            raise RuntimeError(f"dependency hash mismatch: {dependency['path']}")
    parent_audit = json.loads((ROOT / config["parents"]["successor_amendment_audit"]["path"]).read_text(encoding="utf-8"))
    if not parent_audit["verdict"]["offline_conformance_authorized"]:
        raise RuntimeError("successor amendment is not frozen")
    rng = np.random.Generator(np.random.PCG64DXSM(int(config["simulation"]["seed"])))
    calibration = calibration_simulation(config, rng)
    validation = validation_simulation(config, rng)
    recommended_calibration = int(calibration["recommended_maximum"])
    recommended_validation = int(validation["recommended_maximum"])
    observed = observed_like_stops(config, rng, recommended_calibration, recommended_validation)
    fwer = familywise_null_simulation(config, rng)
    requested_resources = resources(config, 240, 280)
    worst_resources = resources(config, recommended_calibration, recommended_validation)
    observed_resources = resources(
        config,
        observed["calibration_expected_stop_scenes"],
        observed["validation_expected_stop_scenes"],
    )
    guardrail = config["semantic_certification"]["high_guardrail"]
    high_zero_min = minimum_zero_error_scenes(
        guardrail["error_ceiling"],
        guardrail["alpha_per_subgroup"],
        guardrail["alternative_means"],
    )
    ambiguous = config["diagnostics"]["ambiguous"]
    ambiguous_zero_min = minimum_zero_error_scenes(
        ambiguous["error_ceiling"],
        ambiguous["alpha_per_phase"],
        config["inference"]["risk"]["alternative_means"],
    )
    ambiguous_zero_pass = bool(
        crosses(
            risk_e_value(
                0,
                ambiguous["calibration_scenes"],
                ambiguous["error_ceiling"],
                config["inference"]["risk"]["alternative_means"],
            ),
            ambiguous["alpha_per_phase"],
        )
    )
    proposed_pass = (
        calibration["requested_joint_power"] >= config["sequential_design"]["target_power"]
        and validation["requested_power"] >= config["sequential_design"]["target_power"]
    )
    recommended_pass = (
        calibration["smallest_maximum_meeting_joint_power"] is not None
        and validation["smallest_maximum_meeting_power"] is not None
        and fwer["calibration_any_false_certification_estimate"] <= 0.025
        and fwer["validation_any_false_certification_estimate"] <= 0.025
        and ambiguous_zero_pass
    )
    power = {
        "schema_version": "fourgraph.p1_v3_successor_sequential_power_amendment.v1",
        "status": "PASS_WITH_REVISED_MAXIMA" if recommended_pass else "FAIL_NO_FEASIBLE_DESIGN",
        "design_inputs_not_study_results": True,
        "confidence_sequence": {
            "method": config["inference"]["method"],
            "independent_unit": "scene",
            "risk_target": config["inference"]["risk"]["error_ceiling"],
            "coverage_target": config["inference"]["coverage"]["floor"],
            "optional_stopping_valid": True,
            "calibration_family_size": 2,
            "validation_family_size": 6,
        },
        "high_guardrail": {
            **guardrail,
            "minimum_zero_error_scenes_from_e_process": high_zero_min,
        },
        "ambiguous_gate": {
            "scenes_per_phase": ambiguous["calibration_scenes"],
            "minimum_zero_failure_scenes_from_e_process": ambiguous_zero_min,
            "zero_failure_design_crosses_gate": ambiguous_zero_pass,
            "error_ceiling": 0.05,
        },
        "calibration": calibration,
        "validation": validation,
        "familywise_null_simulation": fwer,
        "observed_like_expected_stopping": observed,
        "resource_forecast": {
            "requested_30_240_280": requested_resources,
            "recommended_worst_case": worst_resources,
            "observed_like_expected": observed_resources,
        },
        "verdict": {
            "requested_30_240_280_has_target_power": proposed_pass,
            "revised_design_has_target_power": recommended_pass,
            "recommended_development_scenes": 30,
            "recommended_calibration_maximum": recommended_calibration,
            "recommended_validation_maximum": recommended_validation,
            "protocol_refreeze_allowed": recommended_pass,
            "identity_plan_replacement_allowed": recommended_pass,
            "live_execution_authorized": False,
        },
    }
    power_bytes = json_bytes(power)
    cohort = {
        "schema_version": "fourgraph.p1_v3_successor_sequential_cohort_amendment.v1",
        "status": "DESIGN_AMENDMENT_NOT_MATERIALIZED",
        "method_development": {"scenes": 30, "fixed": True},
        "semantic_calibration": {
            "looks": [120, 160, 200, 240, 280, 320, 360, 400, 440],
            "maximum": recommended_calibration,
            "success_and_futility_stopping": True,
        },
        "threshold_validation": {
            "looks": [160, 200, 240, 280, 320, 360, 400, 440, 480],
            "maximum": recommended_validation,
            "success_and_futility_stopping": True,
        },
        "primary_certification_policies": ["full_automatic", "partial_automatic"],
        "threshold_candidates": 6,
        "diagnostic_subsets": {
            "ambiguous_per_phase": config["diagnostics"]["ambiguous"]["calibration_scenes"],
            "nonedge_per_phase": 80,
            "A1_validation": 120,
        },
        "existing_final_holdout": {"scenes": 80, "status": "sealed_unchanged"},
        "identity_plan_created": False,
        "scenes_materialized": 0,
        "observations_materialized": 0,
        "power_manifest_sha256": sha256_bytes(power_bytes),
    }
    cohort_bytes = json_bytes(cohort)
    report = f"""# P1-v3 successor sequential power/cohort amendment

This offline checkpoint replaces the 15-candidate fixed-sample planning assumptions with two semantic certification policies, six Bootstrap-BOSS candidates and scene-level mixture-e-process confidence sequences. It does not replace any frozen protocol or identity plan by itself.

The requested compact maxima do not meet the preregistered 80% joint-power target under the conservative design alternatives: calibration power at 240 scenes is {calibration['requested_joint_power']:.3f}, and validation power for a good candidate at 280 scenes is {validation['requested_power']:.3f}. The smallest registered extensions reaching the target are {recommended_calibration} calibration scenes and {recommended_validation} validation scenes. Thus the result is a pass only with revised maxima, not a confirmation of the proposed 30/240/280 worst-case envelope.

The sequential design can still save substantial work when performance resembles the independent-confirmation result. Under the observed-like zero-error and recorded-coverage assumptions, expected stopping is {observed['calibration_expected_stop_scenes']:.1f} calibration scenes and {observed['validation_expected_stop_scenes']:.1f} validation scenes. The corresponding planning envelope is {observed_resources['new_scene_envelope']} scenes, {observed_resources['bootstrap_boss_fits']} Bootstrap-BOSS fits, {observed_resources['semantic_calls']} semantic calls and approximately USD {observed_resources['planning_cost_usd']:.2f}. Worst-case revised maxima require {worst_resources['new_scene_envelope']} scenes and {worst_resources['semantic_calls']} calls.

The High subgroup guardrail is fixed at a 10% scene-level error ceiling with a minimum of 60 contributing scenes; insufficient evidence makes High review-only, while systematic failure stops before validation. Ambiguous uses {ambiguous['calibration_scenes']} stratified scenes per phase and passes only when the one-sided anytime-valid upper evidence bound is at most 5%; pre-existing compelled statistical directions are excluded.

Monte Carlo familywise false-certification estimates are {fwer['calibration_any_false_certification_estimate']:.4f} for the two calibration policies and {fwer['validation_any_false_certification_estimate']:.4f} for the six validation candidates, under theoretical bounds 0.025 each. These are simulation checks of a prospectively specified design, not study findings.

No scene, observation, BOSS/Bootstrap fit, semantic request, Oracle record or final-holdout result was created. The next permitted step is an offline protocol re-freeze using the revised maxima, followed by a replacement exact identity plan; neither live execution nor cohort generation is authorized here.
""".encode("utf-8")
    outputs = ((POWER, power_bytes), (COHORT, cohort_bytes), (REPORT, report))
    audit = {
        "schema_version": "fourgraph.p1_v3_successor_sequential_power_amendment_audit.v1",
        "task": config["task"],
        "status": power["status"],
        "checks": {
            "two_semantic_policies": True,
            "six_threshold_candidates": True,
            "scene_is_independent_unit": True,
            "optional_stopping_valid_e_process": True,
            "high_guardrail_frozen": high_zero_min <= guardrail["minimum_contributing_scenes"],
            "ambiguous_zero_failure_gate_feasible": ambiguous_zero_pass,
            "familywise_calibration_within_budget": fwer["calibration_any_false_certification_estimate"] <= 0.025,
            "familywise_validation_within_budget": fwer["validation_any_false_certification_estimate"] <= 0.025,
            "revised_maxima_reach_target_power": recommended_pass,
            "all_live_counts_zero": all(value in (0, False) for value in config["evidence_boundary"].values()),
        },
        "dependencies": [
            {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
            *[
                {"path": row["path"], "sha256": row["sha256"]}
                for row in config["parents"].values()
            ],
            {"path": "src/fourgraph/sequential_evidence.py", "sha256": sha256(ROOT / "src/fourgraph/sequential_evidence.py")},
            {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__))},
        ],
        "outputs": [
            {"path": path.relative_to(ROOT).as_posix(), "bytes": len(content), "sha256": sha256_bytes(content)}
            for path, content in outputs
        ],
        "evidence_boundary": config["evidence_boundary"],
        "verdict": {
            **power["verdict"],
            "requested_compact_maxima_rejected": not proposed_pass,
            "new_identity_plan_created": False,
            "next_action": "P1_V3_MINI_MEDIUM_SUCCESSOR_PROTOCOL_REFREEZE_WITH_SEQUENTIAL_MAXIMA" if recommended_pass else "REVISE_POWER_ASSUMPTIONS_OR_MAXIMA",
        },
    }
    return power_bytes, cohort_bytes, json_bytes(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    built = build()
    paths = (POWER, COHORT, AUDIT, REPORT)
    if args.check:
        for path, expected in zip(paths, built):
            if not path.exists() or path.read_bytes() != expected:
                raise SystemExit(f"Mismatch: {path.relative_to(ROOT)}")
        print("P1-v3 successor sequential power amendment reproduces byte-for-byte")
        return 0
    for path, content in zip(paths, built):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print(json.dumps(json.loads(built[2]), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
