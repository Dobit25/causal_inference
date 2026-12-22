"""Register the comparison-specific runtime/cost pilot without executing it."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_checkpoint.yaml"
REGISTRY = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_checkpoint.json"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_checkpoint_audit.json"
REPORT = ROOT / "reports/p1_v3_comparison_runtime_cost_pilot_checkpoint.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def deterministic_seed(master_seed: int, pilot_id: str, component: str) -> int:
    value = f"{master_seed}|{pilot_id}|{component}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(value).digest()[:8], "big") & 0x7FFFFFFF


def require_hash(path: str, expected: str) -> dict[str, Any]:
    target = ROOT / path
    observed = sha256(target)
    if observed != expected:
        raise RuntimeError(f"dependency hash mismatch for {path}: {observed} != {expected}")
    return {"path": path, "sha256": observed, "bytes": target.stat().st_size}


def validate_config(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    deps: list[dict[str, Any]] = []
    for prefix, path_key, hash_key in (
        ("parents", "exact_split_audit", "exact_split_audit_sha256"),
        ("parents", "comparison_conformance_audit", "comparison_conformance_audit_sha256"),
        ("parents", "comparison_protocol_audit", "comparison_protocol_audit_sha256"),
        ("parents", "historical_runtime_audit", "historical_runtime_audit_sha256"),
        ("parents", "historical_semantic_usage_audit", "historical_semantic_usage_audit_sha256"),
        ("dependencies_to_pin", "checkpoint_schema", "checkpoint_schema_sha256"),
        ("dependencies_to_pin", "A1_prompt", "A1_prompt_sha256"),
        ("dependencies_to_pin", "B_C_prompt", "B_C_prompt_sha256"),
        ("dependencies_to_pin", "B_C_schema", "B_C_schema_sha256"),
        ("dependencies_to_pin", "comparison_library", "comparison_library_sha256"),
        ("dependencies_to_pin", "official_rate_card", "official_rate_card_sha256"),
        ("balance_state", "prior_attestation", "prior_attestation_sha256"),
    ):
        row = cfg[prefix]
        deps.append(require_hash(row[path_key], row[hash_key]))

    parent = json.loads((ROOT / cfg["parents"]["exact_split_audit"]).read_text(encoding="utf-8"))
    if parent["authorization"]["next_action"] != cfg["task"]:
        raise RuntimeError("exact split does not authorize this checkpoint")

    blueprints = cfg["pilot_panel"]["exact_blueprints"]
    if len(blueprints) != cfg["pilot_panel"]["exact_scene_count"]:
        raise RuntimeError("pilot scene count mismatch")
    pilot_ids = [row["pilot_id"] for row in blueprints]
    scene_ids = [row["scene_id"] for row in blueprints]
    if len(set(pilot_ids)) != len(pilot_ids) or len(set(scene_ids)) != len(scene_ids):
        raise RuntimeError("pilot identities are not unique")

    scientific_split = json.loads(
        (ROOT / "data/manifests/p1_v3_successor_exact_split.json").read_text(encoding="utf-8")
    )
    scientific_rows = [
        json.loads(line)
        for line in (ROOT / "data/manifests/p1_v3_successor_exact_identities.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(scientific_rows) != scientific_split["total_identity_records"]:
        raise RuntimeError("scientific identity manifest count drifted")
    scientific_ids = {
        value
        for row in scientific_rows
        for value in (row["study_id"], row["contract_scene_id"])
    }
    if scientific_ids.intersection(pilot_ids + scene_ids):
        raise RuntimeError("pilot identity overlaps a scientific cohort")

    primary = cfg["pilot_panel"]["primary_semantic_scene_ids"]
    diagnostics = cfg["pilot_panel"]["nonedge_diagnostic_scene_ids"]
    if len(primary) != 6 or len(diagnostics) != 3 or set(primary).intersection(diagnostics):
        raise RuntimeError("pilot semantic panels are invalid")
    if set(primary + diagnostics) != set(pilot_ids):
        raise RuntimeError("pilot semantic panels do not partition the exact pilot IDs")

    statistical = cfg["statistical_workload"]
    if statistical["single_boss"]["measured_fits"] != 9:
        raise RuntimeError("Single-BOSS workload mismatch")
    bootstrap = statistical["bootstrap_boss"]
    if bootstrap["pilot_repetitions_per_scene"] * len(blueprints) != bootstrap["measured_fits"]:
        raise RuntimeError("Bootstrap-BOSS workload mismatch")
    if bootstrap["scientific_repetitions_executed_here"] != 0:
        raise RuntimeError("scientific Bootstrap-BOSS execution is forbidden")

    semantic = cfg["semantic_workload"]
    logical = sum(
        semantic[key]["logical_calls"]
        for key in ("A1_historical_pipeline", "B_C_shared_pipeline", "nonedge_diagnostic")
    )
    if logical != semantic["total_logical_calls"] or logical != 180:
        raise RuntimeError("semantic logical-call arithmetic mismatch")
    if semantic["provider_attempt_ceiling"] < logical:
        raise RuntimeError("provider attempt ceiling is below logical calls")

    rate = json.loads((ROOT / cfg["dependencies_to_pin"]["official_rate_card"]).read_text(encoding="utf-8"))
    if rate["model_snapshot_required"] != semantic["model_snapshot"]:
        raise RuntimeError("rate-card model mismatch")
    if rate["request_service_tier"] != semantic["service_tier"]:
        raise RuntimeError("rate-card service-tier mismatch")

    prior = json.loads((ROOT / cfg["balance_state"]["prior_attestation"]).read_text(encoding="utf-8"))
    attested_text = prior["attestation"]["attested_at_utc"]
    attested = datetime.strptime(attested_text[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    checkpoint = datetime.fromisoformat(cfg["balance_state"]["checkpoint_date"] + "T00:00:00+00:00")
    age_hours = (checkpoint - attested.astimezone(timezone.utc)).total_seconds() / 3600
    if age_hours <= cfg["cost_accounting"]["attestation_freshness_hours"]:
        raise RuntimeError("expected the inherited balance attestation to be stale")
    if cfg["balance_state"]["prior_attestation_fresh"]:
        raise RuntimeError("stale balance attestation marked fresh")

    forbidden = [name for name, allowed in cfg["guards"].items() if allowed is not False]
    if forbidden:
        raise RuntimeError(f"execution guard unexpectedly enabled: {forbidden}")
    if cfg["authorization"]["pilot_execution_eligible"]:
        raise RuntimeError("checkpoint must not authorize pilot execution")

    records = []
    for blueprint in blueprints:
        record = {
            "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_identity.v1",
            **blueprint,
            "role": cfg["pilot_panel"]["role"],
            "component_seeds": {
                component: deterministic_seed(cfg["pilot_panel"]["master_seed"], blueprint["pilot_id"], component)
                for component in ("graph", "observations", "story", "single_boss", "bootstrap_boss", "nonedge_sampling")
            },
            "primary_semantic_panel": blueprint["pilot_id"] in primary,
            "nonedge_diagnostic_panel": blueprint["pilot_id"] in diagnostics,
            "scene_materialized": False,
            "observations_materialized": False,
            "stories_materialized": False,
        }
        records.append(record)
    return deps, records


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    deps, records = validate_config(cfg)
    historical = cfg["cost_accounting"]["historical_semantic_reference"]
    rate = json.loads((ROOT / cfg["dependencies_to_pin"]["official_rate_card"]).read_text(encoding="utf-8"))
    rates = rate["standard_rates"]
    projected_logical_cost = historical["accounted_cost_usd"] * cfg["semantic_workload"]["total_logical_calls"] / historical["logical_calls"]
    projected_attempt_cost = historical["accounted_cost_usd"] * cfg["semantic_workload"]["provider_attempt_ceiling"] / historical["provider_attempts"]
    if abs(projected_logical_cost - cfg["cost_accounting"]["projected_180_logical_calls_usd"]) > 1e-9:
        raise RuntimeError("180-call cost projection drifted")
    if abs(projected_attempt_cost - cfg["cost_accounting"]["projected_200_attempt_ceiling_usd"]) > 1e-9:
        raise RuntimeError("attempt-ceiling cost projection drifted")

    registry = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_checkpoint.v1",
        "task": cfg["task"],
        "status": "REGISTERED_EXECUTION_FORBIDDEN",
        "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
        "pilot_panel": {
            "namespace": cfg["pilot_panel"]["namespace"],
            "scene_count": len(records),
            "scene_ids": [record["scene_id"] for record in records],
            "pilot_ids": [record["pilot_id"] for record in records],
            "primary_semantic_scene_ids": cfg["pilot_panel"]["primary_semantic_scene_ids"],
            "nonedge_diagnostic_scene_ids": cfg["pilot_panel"]["nonedge_diagnostic_scene_ids"],
            "excluded_from_scientific_cohorts": True,
            "identity_records": records,
        },
        "workload": {
            "single_boss_fits": cfg["statistical_workload"]["single_boss"]["measured_fits"],
            "bootstrap_warmups": cfg["statistical_workload"]["bootstrap_boss"]["warmup_fits_excluded"],
            "bootstrap_repetitions_per_scene": cfg["statistical_workload"]["bootstrap_boss"]["pilot_repetitions_per_scene"],
            "bootstrap_measured_fits": cfg["statistical_workload"]["bootstrap_boss"]["measured_fits"],
            "bootstrap_candidate_parent_builds": cfg["statistical_workload"]["threshold_aggregation"]["candidate_parent_builds"],
            "semantic_A1_calls": cfg["semantic_workload"]["A1_historical_pipeline"]["logical_calls"],
            "semantic_B_C_shared_calls": cfg["semantic_workload"]["B_C_shared_pipeline"]["logical_calls"],
            "semantic_nonedge_calls": cfg["semantic_workload"]["nonedge_diagnostic"]["logical_calls"],
            "semantic_logical_calls": cfg["semantic_workload"]["total_logical_calls"],
            "provider_attempt_ceiling": cfg["semantic_workload"]["provider_attempt_ceiling"],
        },
        "rate_card": {
            "path": cfg["dependencies_to_pin"]["official_rate_card"],
            "sha256": cfg["dependencies_to_pin"]["official_rate_card_sha256"],
            "retrieved_on": rate["retrieved_on"],
            "source": rate["source"],
            "rates_usd_per_million_tokens": rates,
        },
        "cost_projection": {
            "basis": "historical_v4_observed_usage_scaled_without_claiming_a_hard_cap",
            "projected_180_logical_calls_usd": projected_logical_cost,
            "projected_200_attempt_ceiling_usd": projected_attempt_cost,
            "conservative_two_x_reserve_usd": cfg["cost_accounting"]["conservative_two_x_reserve_usd"],
            "custom_hard_cap_usd": None,
            "fresh_spend_recheck_required_before_live_work": True,
        },
        "balance_gate": {
            "prior_attestation_path": cfg["balance_state"]["prior_attestation"],
            "prior_attested_at_utc": cfg["balance_state"]["prior_attested_at_utc"],
            "prior_attestation_fresh": False,
            "fresh_current_spend_verified": False,
            "fresh_project_limit_verified": False,
            "passed": False,
        },
        "guards": cfg["guards"],
        "authorization": {
            "checkpoint_registered": True,
            "decision": cfg["authorization"]["decision"],
            "pilot_execution_eligible": False,
            "next_action": cfg["authorization"]["next_action"],
            "separate_execution_order_required": True,
        },
        "dependencies": deps,
    }
    registry_bytes = canonical_json(registry)

    report = f"""# P1-v3 comparison-specific runtime/cost pilot checkpoint

## Kết luận

Checkpoint đã được đăng ký nhưng **chưa cấp quyền chạy**. Quyết định fail-closed là
`{cfg['authorization']['decision']}` vì xác nhận spend/limit ngày 19/09 đã quá cửa sổ 24 giờ và live preflight riêng chưa tồn tại.

## Phạm vi pilot đã khóa

- 9 synthetic pilot identities riêng (`CMPILOT000`–`CMPILOT008`), không thuộc 840 scientific scenes.
- 9 Single-BOSS fits.
- 3 warmups và 270 Bootstrap-BOSS measured fits (30/scene); **không phải** 200 repetitions khoa học.
- 135 stability-parent constructions cho 15 threshold candidates.
- 180 semantic logical calls: 18 A1, 108 B/C dùng chung cache, 54 non-edge diagnostic.
- Tối đa 200 provider attempts; semantic-error retry bị cấm.

## Rate và cost planning

- Official Standard/default rate ngày 24/09/2026: input ${rates['input']}/M, cached input ${rates['cached_input']}/M, output ${rates['output_including_reasoning']}/M.
- Ngoại suy từ pilot v4: khoảng ${projected_logical_cost:.6f} cho 180 logical calls; khoảng ${projected_attempt_cost:.6f} nếu dùng đủ 200 attempts.
- Reserve 2× để planning: ${cfg['cost_accounting']['conservative_two_x_reserve_usd']:.6f}. Đây không phải hard cap và không phải cam kết hóa đơn.

## Evidence boundary

Checkpoint này chỉ tạo identity plan và workload registry. Nó không sinh graph, observations hoặc story; không chạy Single-BOSS/Bootstrap-BOSS; không gọi API; không truy cập 80 holdout scenes; không materialize 840 scenes.

## Điều kiện trước bước live tiếp theo

1. Xây và hash-pin comparison pilot runner/live adapter.
2. Chạy offline preflight cho dependencies, environment, disk/RAM/JVM và cache policy.
3. Người dùng cung cấp lại current project spend/limit trong cửa sổ 24 giờ, không gửi API key.
4. Tạo một authorization riêng; checkpoint này tự nó không cấp GO.
"""
    report_bytes = report.encode("utf-8")

    audit = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_checkpoint_audit.v1",
        "task": cfg["task"],
        "verdict": {
            "checkpoint_registered": True,
            "exact_scope_frozen": True,
            "official_rate_verified": True,
            "balance_attestation_fresh": False,
            "live_preflight_frozen": False,
            "pilot_execution_authorized": False,
            "decision": cfg["authorization"]["decision"],
        },
        "counts": {
            "identity_plan_records": len(records),
            "scientific_scenes_materialized": 0,
            "pilot_scenes_materialized": 0,
            "single_boss_fits": 0,
            "bootstrap_boss_fits": 0,
            "semantic_api_calls": 0,
            "registered_semantic_logical_call_ceiling": cfg["semantic_workload"]["total_logical_calls"],
            "registered_provider_attempt_ceiling": cfg["semantic_workload"]["provider_attempt_ceiling"],
        },
        "outputs": [
            {"path": REGISTRY.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(registry_bytes).hexdigest().upper(), "bytes": len(registry_bytes)},
            {"path": REPORT.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(report_bytes).hexdigest().upper(), "bytes": len(report_bytes)},
        ],
        "implementation": {
            "path": Path(__file__).resolve().relative_to(ROOT).as_posix(),
            "sha256": sha256(Path(__file__).resolve()),
        },
        "evidence_boundary": cfg["guards"],
        "next_action": cfg["authorization"]["next_action"],
    }
    return registry_bytes, canonical_json(audit), report_bytes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    registry, audit, report = build()
    expected = ((REGISTRY, registry), (AUDIT, audit), (REPORT, report))
    if args.check:
        for path, body in expected:
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("comparison runtime/cost pilot checkpoint reproduces byte-for-byte")
        return 0
    for path, body in expected:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print("comparison runtime/cost pilot registered; execution remains forbidden")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
