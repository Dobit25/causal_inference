from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_checkpoint.json"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_checkpoint_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_checkpoint_replays_byte_exact() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_comparison_runtime_cost_pilot_checkpoint.py", "--check"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "reproduces byte-for-byte" in result.stdout


def test_exact_pilot_identity_scope_is_outside_scientific_cohorts() -> None:
    registry = load(REGISTRY)
    panel = registry["pilot_panel"]
    assert panel["scene_count"] == 9
    assert len(set(panel["pilot_ids"])) == 9
    assert len(set(panel["scene_ids"])) == 9
    assert set(panel["primary_semantic_scene_ids"]).isdisjoint(panel["nonedge_diagnostic_scene_ids"])
    scientific = {
        value
        for line in (ROOT / "data/manifests/p1_v3_successor_exact_identities.jsonl").read_text(encoding="utf-8").splitlines()
        if line
        for row in [json.loads(line)]
        for value in (row["study_id"], row["contract_scene_id"])
    }
    assert scientific.isdisjoint(panel["pilot_ids"])
    assert scientific.isdisjoint(panel["scene_ids"])
    assert all(not row["scene_materialized"] for row in panel["identity_records"])


def test_registered_workload_arithmetic() -> None:
    workload = load(REGISTRY)["workload"]
    assert workload["single_boss_fits"] == 9
    assert workload["bootstrap_repetitions_per_scene"] == 30
    assert workload["bootstrap_measured_fits"] == 9 * 30 == 270
    assert workload["semantic_A1_calls"] == 6 * 3 == 18
    assert workload["semantic_B_C_shared_calls"] == 6 * 3 * 6 == 108
    assert workload["semantic_nonedge_calls"] == 3 * 3 * 6 == 54
    assert workload["semantic_logical_calls"] == 180
    assert workload["provider_attempt_ceiling"] == 200


def test_fail_closed_authorization_and_evidence_boundary() -> None:
    registry = load(REGISTRY)
    audit = load(AUDIT)
    assert registry["status"] == "REGISTERED_EXECUTION_FORBIDDEN"
    assert registry["balance_gate"]["passed"] is False
    assert registry["authorization"]["pilot_execution_eligible"] is False
    assert registry["authorization"]["decision"] == "DENY_PENDING_FRESH_BALANCE_AND_LIVE_PREFLIGHT"
    assert registry["guards"] and all(value is False for value in registry["guards"].values())
    assert audit["counts"]["scientific_scenes_materialized"] == 0
    assert audit["counts"]["pilot_scenes_materialized"] == 0
    assert audit["counts"]["single_boss_fits"] == 0
    assert audit["counts"]["bootstrap_boss_fits"] == 0
    assert audit["counts"]["semantic_api_calls"] == 0
    assert audit["verdict"]["pilot_execution_authorized"] is False


def test_official_rate_and_cost_projection_are_frozen() -> None:
    registry = load(REGISTRY)
    rate = registry["rate_card"]
    cost = registry["cost_projection"]
    assert rate["retrieved_on"] == "2026-09-24"
    assert rate["rates_usd_per_million_tokens"] == {
        "cached_input": 0.02,
        "input": 0.2,
        "output_including_reasoning": 1.25,
    }
    assert abs(cost["projected_180_logical_calls_usd"] - 0.1558175) < 1e-10
    assert abs(cost["projected_200_attempt_ceiling_usd"] - 0.16998272727272729) < 1e-10
    assert cost["custom_hard_cap_usd"] is None
