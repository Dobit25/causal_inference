import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.successor_cohort_freeze import (  # noqa: E402
    CohortMaterializationForbidden,
    materialize_scene,
    validate_identity_records,
)


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_exact_split_has_the_three_frozen_roles():
    split = load_json("data/manifests/p1_v3_successor_exact_split.json")
    assert split["status"] == "exact_identities_frozen_scenes_unmaterialized"
    assert split["total_identity_records"] == 840
    assert split["roles"]["method_development"]["scene_count"] == 40
    assert split["roles"]["semantic_calibration"]["scene_count"] == 400
    assert split["roles"]["threshold_validation"]["scene_count"] == 400
    assert split["identity_overlap_count"] == 0
    assert split["scene_artifacts_materialized"] == 0
    assert split["existing_final_holdout"] == {"scenes": 80, "status": "sealed", "accessed": False}


def test_identity_manifest_is_exact_disjoint_and_unmaterialized():
    rows = load_jsonl("data/manifests/p1_v3_successor_exact_identities.jsonl")
    assert len(rows) == 840
    validate_identity_records(rows)
    assert rows[0]["study_id"] == "P1V3D000"
    assert rows[39]["study_id"] == "P1V3D039"
    assert rows[40]["study_id"] == "P1V3C000"
    assert rows[439]["study_id"] == "P1V3C399"
    assert rows[440]["study_id"] == "P1V3T000"
    assert rows[-1]["study_id"] == "P1V3T399"
    assert all(row["scene_materialized"] is False for row in rows)
    assert len({row["study_id"] for row in rows}) == 840
    assert len({row["contract_scene_id"] for row in rows}) == 840


def test_role_marginals_are_exact():
    rows = load_jsonl("data/manifests/p1_v3_successor_exact_identities.jsonl")
    targets = {
        "method_development": {
            "node_count": {5: 14, 6: 13, 7: 13},
            "motif": {"chain": 8, "fork": 8, "collider": 8, "mediator": 8, "diamond": 8},
            "noise": {"laplace": 14, "logistic": 13, "student_t_df5": 13},
            "query": {"valid_empty": 10, "one_minimal_nonempty": 10, "multiple_minimal": 10, "no_valid_adjustment_set": 10},
        },
        "semantic_calibration": {
            "node_count": {5: 134, 6: 133, 7: 133},
            "motif": {"chain": 80, "fork": 80, "collider": 80, "mediator": 80, "diamond": 80},
            "noise": {"laplace": 134, "logistic": 133, "student_t_df5": 133},
            "query": {"valid_empty": 100, "one_minimal_nonempty": 100, "multiple_minimal": 100, "no_valid_adjustment_set": 100},
        },
        "threshold_validation": {
            "node_count": {5: 134, 6: 133, 7: 133},
            "motif": {"chain": 80, "fork": 80, "collider": 80, "mediator": 80, "diamond": 80},
            "noise": {"laplace": 134, "logistic": 133, "student_t_df5": 133},
            "query": {"valid_empty": 100, "one_minimal_nonempty": 100, "multiple_minimal": 100, "no_valid_adjustment_set": 100},
        },
    }
    for role, expected in targets.items():
        subset = [row for row in rows if row["role"] == role]
        assert dict(Counter(row["node_count"] for row in subset)) == expected["node_count"]
        assert dict(Counter(row["assigned_primary_motif"] for row in subset)) == expected["motif"]
        assert dict(Counter(row["noise_family"] for row in subset)) == expected["noise"]
        assert dict(Counter(row["query_target_stratum"] for row in subset)) == expected["query"]


def test_seed_and_story_ledgers_are_unique():
    rows = load_jsonl("data/manifests/p1_v3_successor_exact_identities.jsonl")
    seeds = [seed for row in rows for seed in row["component_seeds"].values()]
    templates = [row["story_template_instance_id"] for row in rows]
    assert len(seeds) == len(set(seeds)) == 5040
    assert len(templates) == len(set(templates)) == 840


def test_materialization_remains_fail_closed_and_audit_records_zero_workload():
    with pytest.raises(CohortMaterializationForbidden):
        materialize_scene(study_id="P1V3D000")
    audit = load_json("data/manifests/p1_v3_successor_exact_split_audit.json")
    assert audit["status"] == "PASS_OFFLINE_IDENTITY_FREEZE"
    assert audit["counts"]["real_scene_artifacts_generated"] == 0
    assert audit["counts"]["graphs_generated"] == 0
    assert audit["counts"]["observation_rows_generated"] == 0
    assert audit["counts"]["stories_generated"] == 0
    assert audit["authorization"]["scene_materialization_authorized"] is False
    assert audit["authorization"]["semantic_api_calls_authorized"] is False
    assert audit["authorization"]["final_holdout_access_authorized"] is False


def test_invalid_fixtures_fail_and_artifacts_replay_byte_for_byte():
    invalid = load_jsonl("data/manifests/p1_v3_successor_exact_split_invalid.jsonl")
    assert len(invalid) == 40
    assert all(row["rejected"] is True and row["error"] for row in invalid)
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_successor_exact_split.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
