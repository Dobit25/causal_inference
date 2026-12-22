import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_execution_scope_never_authorizes_study_or_holdout():
    cfg = yaml.safe_load((ROOT / "configs/p1_v3_runtime_cost_pilot_execution.yaml").read_text(encoding="utf-8"))
    auth = cfg["live_authorization"]
    assert auth["pilot_execution"] is True
    assert auth["successor_cohort_generation"] is False
    assert auth["study_scene_bootstrap_execution"] is False
    assert auth["final_holdout_access"] is False
    assert cfg["scope"]["boss_measured_fits"] == 270
    assert cfg["scope"]["semantic_logical_calls"] == 108
    assert cfg["scope"]["maximum_api_attempts"] == 120


def test_execution_audit_records_fail_closed_verdict():
    audit = json.loads((ROOT / "data/manifests/p1_v3_runtime_cost_pilot_execution_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "REDESIGN_REQUIRED"
    assert audit["all_gates_pass"] is False
    assert audit["counts"]["generator_scenes"] == 9
    assert audit["counts"]["recorded_boss_measured_fits"] == 270
    assert audit["counts"]["recorded_boss_successful_fits"] == 270
    assert audit["counts"]["semantic_completed_logical_calls"] == 3
    assert audit["terminal_failures"] == ["SYNPILOT003:full:P4"]
    assert audit["verdict"]["continue_to_840_scene_study"] is False
    assert audit["evidence_boundary"]["final_holdout_accessed"] is False


def test_semantic_attempt_ledger_and_cost_are_complete():
    rows = [json.loads(line) for line in (ROOT / "data/manifests/p1_v3_runtime_cost_pilot_semantic_metrics.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 9
    assert sum(row["call_id"] == "SYNPILOT003:full:P4" for row in rows) == 3
    assert not any(row["schema_and_quote_valid"] for row in rows if row["call_id"].endswith(":P4"))
    assert abs(sum(row["accounted_cost_usd"] for row in rows) - 0.00699565) < 1e-12


def test_generator_and_boss_metric_cardinality():
    generator = (ROOT / "data/manifests/p1_v3_runtime_cost_pilot_generator_metrics.jsonl").read_text(encoding="utf-8").splitlines()
    boss = [json.loads(line) for line in (ROOT / "data/manifests/p1_v3_runtime_cost_pilot_boss_metrics.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(generator) == 9
    assert sum(row["kind"] == "warmup" for row in boss) == 3
    assert sum(row["kind"] == "measured" for row in boss) == 270
    assert all(row["success"] for row in boss)
