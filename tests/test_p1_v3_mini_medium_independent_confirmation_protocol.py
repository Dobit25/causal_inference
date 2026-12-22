import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_scenes.jsonl"
STORIES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_stories.jsonl"
SEAL = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_seal.json"
FREEZE = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_protocol_freeze.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_protocol_audit.json"


def rows(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_exact_fresh_scene_ids_seeds_and_story_variants_are_frozen():
    scenes = rows(SCENES)
    stories = rows(STORIES)
    assert [row["study_id"] for row in scenes] == [f"P1IC{i:03d}" for i in range(20)]
    assert [row["scene_id"] for row in scenes] == [f"scene_{130000 + i:06d}" for i in range(20)]
    assert len({seed for row in scenes for seed in row["component_seeds"].values()}) == 180
    assert len(stories) == 60
    for study_id in [f"P1IC{i:03d}" for i in range(20)]:
        assert {row["story_variant"] for row in stories if row["study_id"] == study_id} == {
            "full", "partial", "ambiguous"
        }
    assert all(not re.search(r"\bX[0-9]{3}\b", row["story"]) for row in stories)


def test_oracle_is_committed_but_not_persisted_or_available_to_scoring():
    scenes = rows(SCENES)
    seal = load(SEAL)
    forbidden = {"oracle_dag", "oracle_cpdag", "directed", "undirected", "edges"}
    assert seal["status"] == "SEALED"
    assert seal["oracle_graphs_persisted"] is False
    assert seal["oracle_scoring_accessed"] is False
    assert all(not (forbidden & set(row)) for row in scenes)
    assert all(not (forbidden & set(row)) for row in seal["scenes"])
    assert all(row["unseal_state"] == "SEALED_UNTIL_ALL_AUTHORIZED_RESPONSES_FROZEN" for row in seal["scenes"])


def test_primary_model_gates_and_execution_boundary_are_preregistered():
    freeze = load(FREEZE)
    audit = load(AUDIT)
    assert freeze["frozen_roles"] == {
        "primary_semantic_candidate": "mini_medium",
        "cost_sensitive_comparator": "nano_medium",
    }
    gates = freeze["confirmation_gates"]
    assert gates["pair_validity_minimum"] == 0.90
    assert gates["automatic_precision_one_sided_95_wilson_lower_minimum"] == 0.90
    assert gates["automatic_minimum_coverage"] == 0.20
    assert gates["automatic_minimum_answered_groups"] == 20
    assert gates["no_threshold_selection_on_confirmation_scenes"] is True
    assert freeze["statistical_analysis"]["independent_unit"] == "scene"
    assert freeze["evidence_boundary"]["live_execution_authorized"] is False
    assert audit["api_calls"] == 0
    assert audit["single_boss_fits"] == 0
    assert audit["bootstrap_boss_fits"] == 0
    assert audit["status"] == "PASS_OFFLINE_PROTOCOL_FREEZE"
