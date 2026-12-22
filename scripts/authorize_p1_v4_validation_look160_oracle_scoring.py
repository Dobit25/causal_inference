"""Create the explicit execution authorization for validation look-160 scoring.

The authorization step is Oracle-blind.  It records the user's exact scope and
produces the immutable execution config consumed by the already frozen scorer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_live_authorization.yaml"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def build(config_path: Path = CONFIG) -> tuple[dict[str, Any], dict[Path, bytes]]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    checks: dict[str, bool] = {}
    for name, spec in config["parents"].items():
        path = ROOT / spec["path"]
        checks[f"parent_hash_{name}"] = path.is_file() and sha256(path) == spec["sha256"]

    checkpoint_config = yaml.safe_load(
        (ROOT / config["parents"]["checkpoint_config"]["path"]).read_text(encoding="utf-8")
    )
    checkpoint = json.loads((ROOT / config["parents"]["checkpoint"]["path"]).read_text(encoding="utf-8"))
    checkpoint_audit = json.loads(
        (ROOT / config["parents"]["checkpoint_audit"]["path"]).read_text(encoding="utf-8")
    )
    if "amendment" in config["parents"]:
        amendment = json.loads((ROOT / config["parents"]["amendment"]["path"]).read_text(encoding="utf-8"))
        checks["implementation_amendment_pass"] = amendment.get("status") in {
            "PASS_IMPLEMENTATION_ONLY_AMENDMENT", "PASS_SCORER_CONTRACT_ALIGNMENT"
        }
        checks["amendment_scorer_link"] = (
            amendment.get("corrected_implementation", {}).get("scorer", {}).get("sha256")
            == config["parents"]["scorer"]["sha256"]
        )
    authorization_path = ROOT / config["outputs"]["authorization"]
    if authorization_path.is_file():
        historical = json.loads(authorization_path.read_text(encoding="utf-8"))
        pre_scoring_boundary_clean = (
            historical.get("pre_execution_boundary", {}).get("oracle_access") == 0
            and historical.get("pre_execution_boundary", {}).get("metrics_calculated") == 0
        )
    else:
        prospective_outputs = config.get(
            "execution_outputs_override", checkpoint_config["future_execution_outputs"]
        )
        pre_scoring_boundary_clean = all(
            not (ROOT / path).exists() for path in prospective_outputs.values()
        )

    checks.update(
        {
            "checkpoint_ready": checkpoint.get("status")
            == "PASS_READY_FOR_EXPLICIT_ORACLE_SCORING_AUTHORIZATION",
            "checkpoint_audit_ready": checkpoint_audit.get("status")
            == "PASS_READY_FOR_EXPLICIT_ORACLE_SCORING_AUTHORIZATION",
            "checkpoint_hash_link": checkpoint_audit.get("checkpoint_sha256")
            == config["parents"]["checkpoint"]["sha256"],
            "exact_160_scenes": len(checkpoint.get("exact_scene_ids", [])) == 160
            and len(set(checkpoint.get("exact_scene_ids", []))) == 160,
            "exact_320_parents": len(checkpoint.get("parent_graph_inventory", [])) == 320,
            "registered_counts": checkpoint_audit.get("effective_responses") == 2640
            and checkpoint_audit.get("pair_records") == 18252
            and checkpoint_audit.get("six_vote_groups") == 3042,
            "registered_policy": checkpoint["scope"]["automatic_agreements"] == ["VERY_HIGH", "HIGH"]
            and checkpoint["scope"]["certification_variants"] == ["full", "partial"]
            and checkpoint["scope"]["diagnostic_variant"] == "ambiguous",
            "registered_parents": checkpoint["scope"]["primary_parent"] == "Constrained-BOSS"
            and checkpoint["scope"]["robustness_parent"] == "Constrained-FGES",
            "no_closure": checkpoint["scope"]["closure"] == "forbidden",
            "explicit_user_authorization": config["authorization"]["explicit_user_authorization"] is True,
            "authorized_exact_scope": config["authorization"]["exact_validation_scenes"] == 160,
            "pre_execution_boundary_zero": all(value == 0 for value in config["pre_execution_boundary"].values()),
            "pre_scoring_outputs_absent_at_authorization": pre_scoring_boundary_clean,
            "output_paths_unique": len(set(config["outputs"].values())) == len(config["outputs"]),
        }
    )
    execution_scope = dict(checkpoint_config["scope"])
    execution_scope.update(config.get("execution_scope_addendum", {}))
    if "execution_scope_addendum" in config:
        checks["execution_scope_addendum_registered"] = config["execution_scope_addendum"] == {"high_agreement": "HIGH"}
    execution_outputs = dict(config.get("execution_outputs_override", checkpoint_config["future_execution_outputs"]))
    if "execution_outputs_override" in config:
        checks["execution_outputs_override_complete"] = set(execution_outputs) == set(checkpoint_config["future_execution_outputs"])
        checks["execution_outputs_override_v2"] = all("v2" in path for path in execution_outputs.values())
    passed = all(checks.values())
    status = "AUTHORIZED_VALIDATION_LOOK160_ORACLE_SCORING" if passed else "FAIL"
    authorization = {
        "schema_version": "fourgraph.p1_v4_validation_look160_oracle_scoring_live_authorization.v1",
        "task": config["task"],
        "status": status,
        "explicit_user_authorization": bool(config["authorization"]["explicit_user_authorization"]),
        "exact_scene_ids": checkpoint["exact_scene_ids"],
        "authorized_operation": config["authorization"]["authorized_operation"],
        "oracle_scope": config["authorization"]["oracle_scope"],
        "not_authorized": config["authorization"]["authorization_does_not_extend_to"],
        "checkpoint_sha256": config["parents"]["checkpoint"]["sha256"],
        "scorer_sha256": config["parents"]["scorer"]["sha256"],
        "scope": checkpoint["scope"],
        "sequential_gates": checkpoint["sequential_gates"],
        "decision_rule": checkpoint["decision_rule"],
        "pre_execution_boundary": config["pre_execution_boundary"],
        "automatic_execution": False,
    }
    authorization_bytes = canonical(authorization)
    authorization_sha = hashlib.sha256(authorization_bytes).hexdigest().upper()
    audit = {
        "schema_version": "fourgraph.p1_v4_validation_look160_oracle_scoring_live_authorization_audit.v1",
        "task": config["task"],
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "authorization_sha256": authorization_sha,
        "exact_scenes_authorized": len(checkpoint["exact_scene_ids"]),
        "oracle_access_during_authorization": 0,
        "holdout_access": 0,
        "semantic_api_calls": 0,
        "statistical_reruns": 0,
        "metrics_calculated": 0,
        "meek_closure": 0,
    }
    audit_bytes = canonical(audit)
    audit_sha = hashlib.sha256(audit_bytes).hexdigest().upper()
    execution_config = {
        "schema_version": "fourgraph.p1_v4_validation_look160_oracle_scoring_execution.v1",
        "task": "P1_V4_VALIDATION_LOOK160_ORACLE_SCORING_EXECUTION",
        "status": "FROZEN_AUTHORIZED" if passed else "FAIL",
        "authorization": {
            "path": config["outputs"]["authorization"],
            "sha256": authorization_sha,
            "audit_path": config["outputs"]["audit"],
            "audit_sha256": audit_sha,
            "required_status": "AUTHORIZED_VALIDATION_LOOK160_ORACLE_SCORING",
        },
        "inputs": {
            "checkpoint": {
                "path": config["parents"]["checkpoint"]["path"],
                "sha256": config["parents"]["checkpoint"]["sha256"],
            },
            **checkpoint_config["inputs"],
        },
        "implementation_dependencies": {
            "scorer_self": config["parents"]["scorer"],
            **checkpoint_config["implementation"]["dependencies"],
        },
        "scope": execution_scope,
        "sequential_gates": checkpoint_config["sequential_gates"],
        "decision_rule": checkpoint_config["decision_rule"],
        "outputs": execution_outputs,
        "boundaries": {
            "semantic_api_calls": 0,
            "statistical_reruns": 0,
            "meek_closure": 0,
            "holdout_access": 0,
            "calibration_reselection": 0,
        },
    }
    execution_bytes = yaml.safe_dump(execution_config, sort_keys=False, allow_unicode=True).encode("utf-8")
    report = f"""# P1V4 validation look-160 Oracle-scoring live authorization

Status: **{status}**. Explicit authorization is limited to reconstructing and scoring the exact 160 validation Oracle commitments pinned by checkpoint `{config['parents']['checkpoint']['sha256']}` with scorer `{config['parents']['scorer']['sha256']}`. Authorization creation itself accessed zero Oracle commitments and calculated zero metrics. It does not authorize API calls, discovery reruns, Meek closure, look 200, downstream reasoning, or holdout access.
""".encode("utf-8")
    artifacts = {
        authorization_path: authorization_bytes,
        ROOT / config["outputs"]["audit"]: audit_bytes,
        ROOT / config["outputs"]["execution_config"]: execution_bytes,
        ROOT / config["outputs"]["report"]: report,
    }
    return audit, artifacts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--config", type=Path, default=CONFIG)
    args = parser.parse_args()
    audit, artifacts = build(args.config)
    for path, payload in artifacts.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != payload:
                raise RuntimeError(f"authorization replay drift: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
