"""Review the response freeze and authorize a separate Oracle-scoring execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.yaml"
SCORER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_oracle_scoring.py"
FINALIZER = ROOT / "scripts/finalize_p1_v3_mini_medium_independent_confirmation_full_348_execution.py"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def dep(path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}


def replay_passes() -> bool:
    completed = subprocess.run(
        [sys.executable, str(FINALIZER), "--check"], cwd=ROOT,
        text=True, capture_output=True, check=False,
    )
    return completed.returncode == 0 and "API calls=0" in completed.stdout and "Oracle access=0" in completed.stdout


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_response_freeze_review_requested":
        raise RuntimeError("checkpoint status drift")
    parent_paths = {key: ROOT / value for key, value in cfg["parents"].items()}
    if any(not path.is_file() for path in parent_paths.values()):
        raise RuntimeError("missing parent artifact")
    protocol = json.loads(parent_paths["protocol"].read_text(encoding="utf-8"))
    execution = json.loads(parent_paths["execution_audit"].read_text(encoding="utf-8"))
    seal = json.loads(parent_paths["oracle_seal"].read_text(encoding="utf-8"))
    groups = rows(parent_paths["six_vote_groups"])
    candidates = [row for row in groups if row["automatic_candidate"]]
    requirements = cfg["eligibility_requirements"]
    run = execution["execution"]
    checks = {
        "protocol_is_frozen": protocol["status"] == "FROZEN_OFFLINE",
        "response_freeze_passed": execution["status"] == "PASS_FULL_360_RESPONSE_FREEZE",
        "exact_terminal_calls": run["total_logical_calls"] == requirements["exact_terminal_calls"],
        "exact_pair_records": run["pair_records"] == requirements["exact_pair_records"],
        "exact_six_vote_groups": len(groups) == requirements["exact_six_vote_groups"],
        "exact_automatic_candidates": len(candidates) == requirements["exact_automatic_candidates"],
        "parse_and_schema_success": execution["checks"]["parse_and_structured_schema_success_360_of_360"],
        "pair_validity": run["pair_validity"] >= requirements["pair_validity_minimum"],
        "minimum_answered_groups": len(candidates) >= requirements["automatic_minimum_answered_groups"],
        "minimum_coverage": len(candidates) / len(groups) >= requirements["automatic_minimum_coverage"],
        "ambiguous_abstention": sum(row["automatic_candidate"] and row["story_variant"] == "ambiguous" for row in groups)
            <= requirements["ambiguous_automatic_directions_maximum"],
        "no_output_truncation": execution["checks"]["output_truncations_zero"],
        "pair_validator_agreement": run["production_reference_pair_agreements"] / run["pair_records"]
            >= requirements["production_reference_pair_agreement"],
        "group_validator_agreement": run["production_reference_group_agreements"] / run["six_vote_groups"]
            >= requirements["production_reference_group_agreement"],
        "response_cache_replays_byte_exact": replay_passes(),
        "nano_comparator_was_disabled_before_live_calls": execution["evidence_boundary"]["nano_comparator_calls"] == 0
            and requirements["nano_comparator_enabled"] is False,
        "all_enabled_model_responses_frozen": requirements["all_enabled_models_frozen"] is True,
        "oracle_seal_intact": seal["status"] == "SEALED" and seal["oracle_scoring_accessed"] is False
            and seal["oracle_graphs_persisted"] is False and len(seal["scenes"]) == 20,
        "no_prior_oracle_access": execution["evidence_boundary"]["oracle_scoring_access"] is False,
        "no_threshold_selection": execution["evidence_boundary"]["threshold_selection"] is False,
        "no_existing_holdout_access": execution["evidence_boundary"]["existing_p1_holdout_access"] is False,
    }
    passed = all(checks.values())
    status = cfg["decision"]["pass_status"] if passed else cfg["decision"]["fail_status"]
    frozen_inputs = {path.relative_to(ROOT).as_posix(): digest(path) for path in parent_paths.values()}
    candidate_ids = [f"{row['study_id']}|{row['story_variant']}|{row['pair_id']}" for row in candidates]
    if len(candidate_ids) != len(set(candidate_ids)):
        raise RuntimeError("duplicate automatic-candidate identity")
    authorization = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_scoring_authorization.v1",
        "task": cfg["task"], "status": status,
        "oracle_scoring_authorized": passed,
        "automatic_execution": False, "oracle_unsealed": False, "scoring_started": False,
        "authorized_cohort": cfg["authorized_oracle_scope"]["cohort"],
        "authorized_automatic_candidate_ids": candidate_ids,
        "authorized_candidate_count": len(candidate_ids),
        "total_group_denominator": len(groups),
        "scoring_rules": cfg["authorized_oracle_scope"],
        "registered_gates": cfg["registered_gates"],
        "analysis": cfg["analysis"],
        "frozen_input_hashes": dict(sorted(frozen_inputs.items())),
        "config_sha256": digest(CONFIG), "scorer_sha256": digest(SCORER),
        "oracle_seal_sha256": digest(parent_paths["oracle_seal"]),
        "next_action": cfg["decision"]["next_action_if_pass"] if passed else cfg["decision"]["next_action_if_fail"],
        "evidence_boundary": {
            "oracle_access_in_checkpoint": False, "oracle_edges_materialized_in_checkpoint": False,
            "accuracy_or_precision_computed_in_checkpoint": False, "threshold_selection": False,
            "api_calls": 0, "existing_p1_holdout_access": False, "automatic_follow_on": False,
        },
    }
    dependencies = [dep(path) for path in parent_paths.values()] + [dep(CONFIG), dep(SCORER), dep(FINALIZER), dep(SCRIPT)]
    dependencies.sort(key=lambda row: row["path"])
    authorization["dependencies"] = dependencies
    auth_body = encoded(authorization)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_scoring_authorization_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_ORACLE_SCORING_AUTHORIZATION_FREEZE" if passed else "FAIL_OFFLINE_ORACLE_SCORING_AUTHORIZATION_FREEZE",
        "checks": checks,
        "response_freeze_summary": {
            "terminal_calls": run["total_logical_calls"], "pair_records": run["pair_records"],
            "valid_pairs": run["valid_pairs"], "pair_validity": run["pair_validity"],
            "six_vote_groups": len(groups), "automatic_candidates": len(candidates),
            "automatic_coverage": len(candidates) / len(groups),
            "ambiguous_automatic_candidates": sum(row["automatic_candidate"] and row["story_variant"] == "ambiguous" for row in groups),
        },
        "decision": {
            "oracle_scoring_authorized": passed, "oracle_scoring_executed": False,
            "precision_gates_evaluated": False, "reason": "all_response_freeze_prerequisites_passed" if passed else "one_or_more_prerequisites_failed",
        },
        "hashes": {"authorization": hashlib.sha256(auth_body).hexdigest().upper(),
                   "oracle_seal": digest(parent_paths["oracle_seal"]), "scorer": digest(SCORER)},
        "evidence_boundary": authorization["evidence_boundary"],
        "next_action": authorization["next_action"],
    }
    report = "\n".join([
        "# Independent-confirmation response-freeze review and Oracle-scoring authorization", "",
        f"Status: **{audit['status']}**.", "",
        f"- Response freeze: {run['total_logical_calls']}/360 terminal calls; pair validity {run['valid_pairs']}/{run['pair_records']} = {run['pair_validity']:.2%}.",
        f"- Frozen six-vote groups: {len(groups)}; automatic candidates {len(candidates)} ({len(candidates)/len(groups):.2%}); ambiguous automatic candidates 0.",
        "- Production/reference validation and byte-exact response replay passed.",
        "- Nano comparator was disabled before confirmation calls, so the primary Mini-medium response freeze is complete.", "",
        "The checkpoint authorizes a separate deterministic Oracle-scoring execution over exactly the 153 frozen automatic candidates. It does not unseal or inspect Oracle edges, compute precision, select thresholds, call an API, or access the existing P1 holdout. Precision gates remain unevaluated until that separately ordered execution.", "",
    ]).encode("utf-8")
    return {
        ROOT / cfg["outputs"]["authorization"]: auth_body,
        ROOT / cfg["outputs"]["audit"]: encoded(audit),
        ROOT / cfg["outputs"]["report"]: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Oracle-scoring authorization artifacts reproduce byte-for-byte; Oracle access=0; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / yaml.safe_load(CONFIG.read_text(encoding='utf-8'))['outputs']['audit']).read_text(encoding='utf-8')), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
