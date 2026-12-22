import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_v4_is_paired_and_does_not_touch_holdout():
    a=json.loads((ROOT/"data/manifests/p1_v3_pilot_v4_paired_comparison_audit.json").read_text(encoding="utf-8"))
    assert a["execution"]["logical_calls"]==108
    assert a["pair_level"]["total_judgments"]==1656
    assert a["boundaries"]["model_story_six_prompts_whole_graph_fixed"] is True
    assert a["boundaries"]["only_output_contract_changed"] is True
    assert a["boundaries"]["final_holdout_accessed"] is False
def test_v4_agreement_universe_is_exactly_paired():
    lines=(ROOT/"data/manifests/p1_v3_pilot_v4_agreement_oracle_scores.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines)==276
    assert len({(json.loads(x)["pilot_id"],json.loads(x)["story_variant"],json.loads(x)["pair_id"]) for x in lines})==276
