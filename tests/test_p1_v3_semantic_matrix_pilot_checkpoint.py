import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "data/manifests/p1_v3_semantic_matrix_pilot_checkpoint.json"
AUDIT = ROOT / "data/manifests/p1_v3_semantic_matrix_pilot_checkpoint_audit.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_exact_two_by_two_matrix_and_roles_are_frozen():
    freeze = load(FREEZE)
    assert freeze["status"] == "FROZEN_COMPLETE"
    rows = {row["cell"]: row for row in freeze["matrix"]}
    assert set(rows) == {"nano_none", "mini_none", "nano_medium", "mini_medium"}
    assert all(row["logical_calls"] == 108 for row in rows.values())
    assert all(row["pair_records"] == 702 for row in rows.values())
    assert freeze["frozen_roles"]["primary_semantic_candidate"] == "mini_medium"
    assert freeze["frozen_roles"]["cost_sensitive_comparator"] == "nano_medium"
    assert freeze["checks"]["no_further_prompt_tuning_on_six_pilot_scenes"] is True


def test_usage_incidents_and_offline_boundary_are_preserved():
    freeze = load(FREEZE)
    assert freeze["totals"]["logical_calls"] == 432
    assert freeze["totals"]["input_tokens"] == 293952
    assert freeze["totals"]["reasoning_tokens"] == 112821
    assert len(freeze["incidents"]) == 2
    assert all((ROOT / row["path"]).is_file() for row in freeze["incidents"])
    assert freeze["evidence_boundary"]["api_calls"] == 0
    assert freeze["evidence_boundary"]["holdout_access"] is False
    assert load(AUDIT)["status"] == "PASS_BYTE_EXACT_FREEZE"
