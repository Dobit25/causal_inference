from __future__ import annotations

import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_execution_audit.json"


def load() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def test_exact_execution_scope_completed() -> None:
    audit = load()
    assert audit["status"] == "COMPLETE_ENGINEERING_MEASUREMENT"
    assert audit["counts"]["pilot_scenes"] == 9
    assert audit["counts"]["single_boss_fits"] == 9
    assert audit["counts"]["bootstrap_boss_fits"] == 270
    assert audit["counts"]["semantic_logical_calls"] == 180
    assert audit["counts"]["provider_attempts"] == 180
    assert audit["counts"]["provider_errors"] == 0
    assert audit["counts"]["transport_retries"] == 0
    assert all(audit["execution_checks"].values())


def test_response_and_pair_denominators_are_complete() -> None:
    audit = load()
    counts = audit["counts"]
    assert counts["response_valid"] + counts["response_invalid"] == 180
    assert counts["pair_valid"] + counts["pair_invalid"] == counts["pair_total"] == 957
    assert audit["rates"]["response_validity"] == pytest.approx(80 / 180)
    assert audit["rates"]["pair_validity"] == pytest.approx(684 / 957)


def test_usage_cost_and_evidence_boundary() -> None:
    audit = load()
    assert audit["tokens"] == {
        "input": 122927,
        "cached_input": 0,
        "output_including_reasoning": 42920,
        "reasoning": 0,
    }
    assert audit["cost"]["accounted_usd"] == pytest.approx(0.0782354)
    assert audit["cost"]["reserve_respected"] is True
    assert audit["evidence_boundary"] == {
        "scientific_claims_authorized": False,
        "materialized_840_scenes": 0,
        "final_holdout_accessed": False,
        "scientific_bootstrap_repetitions_per_scene": 0,
    }
    assert audit["verdict"]["automatic_scientific_scaleup_authorized"] is False


def test_raw_cache_exact_counts() -> None:
    raw = ROOT / "results/raw/p1_v3_comparison_runtime_cost_pilot"
    stats = [line for line in (raw / "statistical_fits.jsonl").read_text(encoding="utf-8").splitlines() if line]
    calls = [line for line in (raw / "openai_calls.jsonl").read_text(encoding="utf-8").splitlines() if line]
    assert len(stats) == 279
    assert len(calls) == 180
