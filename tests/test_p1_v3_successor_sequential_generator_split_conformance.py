import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from fourgraph.successor_generation import SuccessorGenerationError, allocate_role


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_synthetic_generator_and_solver_conformance_counts():
    rows = load_jsonl("data/manifests/p1_v3_successor_sequential_generator_synthetic.jsonl")
    assert len(rows) == 24
    assert Counter(row["role"] for row in rows) == {"SYNSEQDEV": 8, "SYNSEQCAL": 8, "SYNSEQVAL": 8}
    assert sum(row["task_solver_agreements"] for row in rows) == 120
    assert all(row["observation_rows_generated"] == 0 for row in rows)
    assert all(row["real_successor_identity_used"] is False for row in rows)


def test_synthetic_registered_looks_are_nested():
    rows = load_jsonl("data/manifests/p1_v3_successor_sequential_generator_synthetic.jsonl")
    expected = {"SYNSEQDEV": [8], "SYNSEQCAL": [4, 8], "SYNSEQVAL": [4, 8]}
    for role, looks in expected.items():
        role_rows = [row for row in rows if row["role"] == role]
        for look in looks:
            assert sum(look in row["sequential_membership"]["included_in_registered_looks"] for row in role_rows) == look


def test_successor_namespaces_cannot_enter_synthetic_generator():
    margins = {
        "node_count": {5: 1, 6: 0, 7: 0},
        "primary_motif": {"chain": 1, "fork": 0, "collider": 0, "mediator": 0, "diamond": 0},
        "noise_family": {"laplace": 1, "logistic": 0, "student_t_df5": 0},
        "query_stratum": {"valid_empty": 1, "one_minimal_nonempty": 0, "multiple_minimal": 0, "no_valid_adjustment_set": 0},
    }
    for namespace in ("P1V3SD", "P1V3SC", "P1V3SV"):
        with pytest.raises(SuccessorGenerationError):
            allocate_role(role="SYN", namespace=namespace, scene_count=1, scene_number_start=1, master_seed=1, marginals=margins)


def test_audit_is_fail_closed_and_invalid_fixtures_rejected():
    invalid = load_jsonl("data/manifests/p1_v3_successor_sequential_generator_invalid.jsonl")
    assert len(invalid) == 36 and all(row["rejected"] for row in invalid)
    assert len({row["fixture_type"] for row in invalid}) == 12
    audit = load_json("data/manifests/p1_v3_successor_sequential_generator_split_conformance_audit.json")
    assert audit["status"] == "PASS_SYNTHETIC_OFFLINE_CONFORMANCE"
    assert audit["counts"]["real_successor_scenes_materialized"] == 0
    assert audit["evidence_boundary"]["single_boss_fits"] == 0
    assert audit["evidence_boundary"]["bootstrap_boss_fits"] == 0
    assert audit["evidence_boundary"]["semantic_api_calls"] == 0
    assert audit["authorization"]["scene_materialization_authorized"] is False


def test_conformance_replays_byte_for_byte():
    result = subprocess.run(
        [sys.executable, "scripts/build_p1_v3_successor_sequential_generator_split_conformance.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
