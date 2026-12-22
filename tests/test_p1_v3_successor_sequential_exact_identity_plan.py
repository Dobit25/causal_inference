import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_rows():
    return [json.loads(line) for line in (ROOT / "data/manifests/p1_v3_successor_sequential_exact_identities.jsonl").read_text(encoding="utf-8").splitlines()]


def test_exact_roles_ids_and_seeds_are_disjoint():
    rows = load_rows()
    assert len(rows) == 950
    assert Counter(row["role"] for row in rows) == {
        "method_development": 30,
        "semantic_calibration": 440,
        "threshold_validation": 480,
    }
    assert len({row["study_id"] for row in rows}) == 950
    assert len({row["contract_scene_id"] for row in rows}) == 950
    seeds = [value for row in rows for value in row["component_seeds"].values()]
    assert len(seeds) == len(set(seeds)) == 5700
    assert all(row["scene_materialized"] is False for row in rows)


def test_registered_looks_are_nested_and_batches_are_exact():
    plan = load_json("data/manifests/p1_v3_successor_sequential_exact_identity_plan.json")
    rows = load_rows()
    expected = {
        "method_development": [30],
        "semantic_calibration": [120, 160, 200, 240, 280, 320, 360, 400, 440],
        "threshold_validation": [160, 200, 240, 280, 320, 360, 400, 440, 480],
    }
    for role, looks in expected.items():
        role_rows = [row for row in rows if row["role"] == role]
        assert plan["roles"][role]["registered_looks"] == looks
        assert [sum(look in row["included_in_registered_looks"] for row in role_rows) for look in looks] == looks
        batch_sizes = list(plan["roles"][role]["batches"].values())
        assert batch_sizes[0] == looks[0]
        assert all(size == 40 for size in batch_sizes[1:])


def test_diagnostic_subsets_are_frozen_nested_and_available_at_first_look():
    plan = load_json("data/manifests/p1_v3_successor_sequential_exact_identity_plan.json")
    subsets = plan["diagnostic_subsets"]
    assert {key: len(value) for key, value in subsets.items()} == {
        "a1_method_development": 30,
        "a1_threshold_validation": 120,
        "ambiguous_semantic_calibration": 120,
        "ambiguous_threshold_validation": 120,
        "nonedge_semantic_calibration": 80,
        "nonedge_threshold_validation": 80,
    }
    assert set(subsets["nonedge_semantic_calibration"]) <= set(subsets["ambiguous_semantic_calibration"])
    assert set(subsets["nonedge_threshold_validation"]) <= set(subsets["ambiguous_threshold_validation"])
    assert subsets["a1_threshold_validation"] == subsets["ambiguous_threshold_validation"]


def test_identity_content_hashes_and_offline_boundary():
    rows = load_rows()
    for row in rows:
        claimed = row["identity_sha256"]
        payload = {key: value for key, value in row.items() if key != "identity_sha256"}
        observed = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest().upper()
        assert claimed == observed
    audit = load_json("data/manifests/p1_v3_successor_sequential_exact_identity_plan_audit.json")
    assert audit["status"] == "PASS_OFFLINE_EXACT_IDENTITY_FREEZE"
    assert all(value == 0 for key, value in audit["evidence_boundary"].items() if key.endswith(("generated", "fits", "calls", "materialized")))
    assert audit["authorization"]["scene_materialization_authorized"] is False
    assert audit["authorization"]["semantic_api_calls_authorized"] is False
    assert audit["authorization"]["final_holdout_access_authorized"] is False


def test_artifacts_replay_byte_for_byte():
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_successor_sequential_exact_identity_plan.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
