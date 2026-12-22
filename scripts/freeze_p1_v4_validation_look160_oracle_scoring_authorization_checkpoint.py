"""Freeze the independent-validation look-160 Oracle-scoring checkpoint.

This script only reads public/frozen validation artifacts and statistical
parents.  It does not reconstruct SCM commitments, read Oracle directions,
calculate metrics, call a provider, or touch the holdout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.yaml"
NORMALIZED_ROOT = ROOT / "results/raw/p1_v4_independent_validation/look160/statistical/normalized"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build() -> tuple[dict[str, Any], dict[Path, bytes]]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    checks: dict[str, bool] = {}
    for name, spec in config["inputs"].items():
        path = ROOT / spec["path"]
        checks[f"input_hash_{name}"] = path.is_file() and sha256(path) == spec["sha256"]
    scorer_spec = config["implementation"]["scorer"]
    scorer_path = ROOT / scorer_spec["path"]
    checks["scorer_hash"] = scorer_path.is_file() and sha256(scorer_path) == scorer_spec["sha256"]
    for name, spec in config["implementation"]["dependencies"].items():
        path = ROOT / spec["path"]
        checks[f"implementation_hash_{name}"] = path.is_file() and sha256(path) == spec["sha256"]

    policy = json.loads((ROOT / config["inputs"]["frozen_policy"]["path"]).read_text(encoding="utf-8"))
    policy_audit = json.loads((ROOT / config["inputs"]["frozen_policy_audit"]["path"]).read_text(encoding="utf-8"))
    identity_plan = json.loads((ROOT / config["inputs"]["exact_identity_plan"]["path"]).read_text(encoding="utf-8"))
    identities = jsonl(ROOT / config["inputs"]["exact_identities"]["path"])
    materialization = json.loads((ROOT / config["inputs"]["materialization"]["path"]).read_text(encoding="utf-8"))
    statistical_plan = json.loads((ROOT / config["inputs"]["statistical_plan"]["path"]).read_text(encoding="utf-8"))
    statistical_audit = json.loads((ROOT / config["inputs"]["statistical_audit"]["path"]).read_text(encoding="utf-8"))
    semantic_plan = json.loads((ROOT / config["inputs"]["semantic_plan"]["path"]).read_text(encoding="utf-8"))
    response_audit = json.loads((ROOT / config["inputs"]["response_freeze_audit"]["path"]).read_text(encoding="utf-8"))
    effective_responses = jsonl(ROOT / config["inputs"]["effective_responses"]["path"])
    pair_records = jsonl(ROOT / config["inputs"]["pair_records"]["path"])
    groups = jsonl(ROOT / config["inputs"]["six_vote_groups"]["path"])
    formula_source = yaml.safe_load((ROOT / config["inputs"]["calibration_formula_source"]["path"]).read_text(encoding="utf-8"))

    scene_ids = list(identity_plan["scene_ids_in_execution_order"])
    ambiguous_ids = list(identity_plan["ambiguous_scene_ids"])
    identity_ids = [row["study_id"] for row in identities]
    materialized_ids = [row["study_id"] for row in materialization["records"]]
    statistical_ids = list(statistical_plan["scene_ids"])
    pair_pool_ids = list(semantic_plan["pair_pools"])
    group_scene_ids = {row["scene_id"] for row in groups}
    group_variants = Counter(row["variant"] for row in groups)
    agreement_counts = Counter(row["agreement"] for row in groups)

    checkpoint_output = ROOT / config["outputs"]["checkpoint"]
    if checkpoint_output.is_file():
        # Preserve the historical boundary recorded by the original freeze.
        # Later authorized metric outputs must not make byte-replay of this
        # pre-scoring checkpoint fail.
        historical = json.loads(checkpoint_output.read_text(encoding="utf-8"))
        future_outputs_absent_at_freeze = (
            historical.get("boundary", {}).get("metrics_calculated") == 0
            and historical.get("explicit_oracle_execution_authorization") is False
        )
    else:
        future_outputs_absent_at_freeze = all(
            not (ROOT / path).exists() for path in config["future_execution_outputs"].values()
        )

    parent_inventory: list[dict[str, Any]] = []
    parent_counts: Counter[str] = Counter()
    parent_jobs = [
        job for job in statistical_plan["jobs"]
        if job["algorithm"] in config["scope"]["parent_conditions"]
    ]
    parent_records_valid = True
    for job in parent_jobs:
        path = NORMALIZED_ROOT / f"{job['execution_id']}.json"
        if not path.is_file():
            parent_records_valid = False
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        graph = record.get("graph", {})
        valid = (
            record.get("status") == "VALID"
            and record.get("job") == job
            and graph.get("graph_type") == "cpdag"
            and set(graph) >= {"nodes", "directed", "undirected"}
        )
        parent_records_valid = parent_records_valid and valid
        parent_counts[job["algorithm"]] += 1
        parent_inventory.append(
            {
                "scene_id": job["scene_id"],
                "condition": job["algorithm"],
                "execution_id": job["execution_id"],
                "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(path),
            }
        )

    frozen = config["sequential_gates"]
    inherited = formula_source["sequential_gates"]
    formulas_match = (
        frozen["risk"]["error_ceiling"] == inherited["risk"]["error_ceiling"]
        and frozen["risk"]["alpha_per_policy"] == inherited["risk"]["alpha_per_policy"]
        and frozen["risk"]["alternatives"] == inherited["risk"]["alternatives"]
        and frozen["risk"]["minimum_contributing_scenes"] == inherited["risk"]["minimum_contributing_scenes"]
        and frozen["coverage"]["floor"] == inherited["coverage"]["floor"]
        and frozen["coverage"]["alpha_per_policy"] == inherited["coverage"]["alpha_per_policy"]
        and frozen["coverage"]["alternatives"] == inherited["coverage"]["alternatives"]
        and frozen["high_guardrail"]["error_ceiling"] == inherited["high_guardrail"]["error_ceiling"]
        and frozen["high_guardrail"]["alpha"] == inherited["high_guardrail"]["alpha"]
        and frozen["high_guardrail"]["alternatives"] == inherited["high_guardrail"]["alternatives"]
        and frozen["high_guardrail"]["minimum_contributing_scenes"] == inherited["high_guardrail"]["minimum_contributing_scenes"]
        and frozen["ambiguous"]["error_ceiling"] == inherited["ambiguous"]["error_ceiling"]
        and frozen["ambiguous"]["alpha"] == inherited["ambiguous"]["alpha"]
        and frozen["ambiguous"]["alternatives"] == inherited["ambiguous"]["alternatives"]
    )

    checks.update(
        {
            "policy_freeze_pass": policy.get("status") == "PASS_OFFLINE_POLICY_FREEZE",
            "policy_audit_pass": policy_audit.get("status") == "PASS_OFFLINE_FREEZE_LIVE_PENDING",
            "registered_validation_look": policy["validation"]["first_look"] == 160
            and 160 in policy["validation"]["registered_looks"],
            "exact_160_scene_ids": len(scene_ids) == 160 and len(set(scene_ids)) == 160,
            "scene_identity_alignment": scene_ids == identity_ids == materialized_ids == statistical_ids,
            "semantic_pool_alignment": set(pair_pool_ids) == set(scene_ids),
            "group_scene_alignment": group_scene_ids == set(scene_ids),
            "ambiguous_subset_120": len(ambiguous_ids) == 120
            and len(set(ambiguous_ids)) == 120
            and set(ambiguous_ids).issubset(scene_ids),
            "statistical_execution_pass": statistical_audit.get("status") == "PASS_STATISTICAL_EXECUTION"
            and statistical_audit.get("complete_terminal_records") == 32960,
            "parent_inventory_320": len(parent_inventory) == 320
            and parent_counts == Counter({"Constrained-BOSS": 160, "Constrained-FGES": 160}),
            "parent_records_valid": parent_records_valid,
            "response_freeze_pass": response_audit.get("status") == "PASS",
            "effective_responses_2640": len(effective_responses) == 2640
            and response_audit.get("effective_logical_responses") == 2640,
            "pair_records_18252": len(pair_records) == 18252
            and response_audit.get("pair_records") == 18252,
            "six_vote_groups_3042": len(groups) == 3042
            and response_audit.get("six_vote_groups") == 3042,
            "six_prompt_votes": all(row.get("prompt_ids") == ["P1", "P2", "P3", "P4", "P5", "P6"] for row in groups),
            "registered_variant_counts": group_variants == Counter({"full": 1104, "partial": 1104, "ambiguous": 834}),
            "registered_agreement_counts": agreement_counts
            == Counter({"VERY_HIGH": 1477, "HIGH": 168, "MEDIUM": 7, "UNCERTAIN": 1390}),
            "automatic_policy": policy["policy"]["automatic"] == ["VERY_HIGH", "HIGH"]
            and config["scope"]["automatic_agreements"] == ["VERY_HIGH", "HIGH"],
            "certification_and_diagnostic_roles": config["scope"]["certification_variants"] == ["full", "partial"]
            and config["scope"]["diagnostic_variant"] == "ambiguous"
            and policy["validation"]["ambiguous_role"] == "abstention_only",
            "primary_and_robustness_parents": config["scope"]["primary_parent"] == "Constrained-BOSS"
            and config["scope"]["robustness_parent"] == "Constrained-FGES",
            "no_meek_closure": config["scope"]["closure"] == "forbidden"
            and policy["policy"]["closure"] == "forbidden",
            "scene_level_formula_inherited": frozen["independent_unit"] == "scene" and formulas_match,
            "precision_and_coverage_gates": frozen["risk"]["precision_floor"] == 0.95
            and frozen["coverage"]["floor"] == 0.20,
            "high_guardrail_frozen": frozen["high_guardrail"]["precision_floor"] == 0.90
            and frozen["high_guardrail"]["minimum_contributing_scenes"] == 60,
            "future_output_paths_unique": len(set(config["future_execution_outputs"].values()))
            == len(config["future_execution_outputs"]),
            "future_outputs_absent": future_outputs_absent_at_freeze,
            "evidence_boundary_zero": all(value in (0, False) for value in config["boundaries"].values()),
        }
    )
    passed = all(checks.values())
    status = "PASS_READY_FOR_EXPLICIT_ORACLE_SCORING_AUTHORIZATION" if passed else "FAIL"
    checkpoint = {
        "schema_version": "fourgraph.p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.v1",
        "task": config["task"],
        "status": status,
        "config_sha256": sha256(CONFIG),
        "exact_scene_ids": scene_ids,
        "ambiguous_scene_ids": ambiguous_ids,
        "parent_graph_inventory": parent_inventory,
        "frozen_inputs": config["inputs"],
        "frozen_implementation": config["implementation"],
        "scope": config["scope"],
        "sequential_gates": config["sequential_gates"],
        "decision_rule": config["decision_rule"],
        "future_execution_outputs": config["future_execution_outputs"],
        "boundary": config["boundaries"],
        "explicit_oracle_execution_authorization": False,
        "automatic_execution": False,
        "next_action": "require_separate_explicit_authorization_before_validation_oracle_scoring",
    }
    checkpoint_bytes = canonical(checkpoint)
    audit = {
        "schema_version": "fourgraph.p1_v4_validation_look160_oracle_scoring_authorization_checkpoint_audit.v1",
        "task": config["task"],
        "status": status,
        "checks": checks,
        "checkpoint_sha256": hashlib.sha256(checkpoint_bytes).hexdigest().upper(),
        "exact_scenes": len(scene_ids),
        "parent_graphs": len(parent_inventory),
        "effective_responses": len(effective_responses),
        "pair_records": len(pair_records),
        "six_vote_groups": len(groups),
        "groups_by_variant": dict(sorted(group_variants.items())),
        "agreement_counts": dict(sorted(agreement_counts.items())),
        "oracle_access_during_authorization": 0,
        "holdout_access": 0,
        "semantic_api_calls": 0,
        "statistical_reruns": 0,
        "metrics_calculated": 0,
        "meek_closure": 0,
    }
    report = f"""# P1V4 validation look-160 Oracle-scoring authorization checkpoint

Status: **{status}**.

This offline checkpoint hash-pins exactly 160 independent-validation scenes, 2,640 effective Mini-medium responses, 18,252 pair records, 3,042 six-vote groups and 320 constrained parent CPDAGs. Constrained-BOSS is primary; Constrained-FGES is a robustness comparator. `VERY_HIGH + HIGH` is automatic, Full/Partial are certification variants, Ambiguous is abstention-only, and Meek closure remains forbidden.

The scene-level precision e-process (95% floor), coverage e-process (20% floor), High guardrail (90% floor with at least 60 contributing scenes), graph-validity gate and registered look-160 decision rule are frozen from the calibration policy. No Oracle commitment, holdout, provider, statistical rerun or metric output was accessed or created. A separate explicit authorization is required before executing the scorer.
""".encode("utf-8")
    artifacts = {
        ROOT / config["outputs"]["checkpoint"]: checkpoint_bytes,
        ROOT / config["outputs"]["audit"]: canonical(audit),
        ROOT / config["outputs"]["report"]: report,
    }
    return audit, artifacts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    audit, artifacts = build()
    for path, payload in artifacts.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != payload:
                raise RuntimeError(f"checkpoint replay drift: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
