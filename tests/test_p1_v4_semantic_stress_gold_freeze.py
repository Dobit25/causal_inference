import importlib.util
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('gold_freeze',ROOT/'scripts/freeze_p1_v4_semantic_stress_gold.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def test_pin_failure_and_success():
    m.check_pin(b'original',m.sha(b'original'))
    with pytest.raises(ValueError):m.check_pin(b'modified',m.sha(b'original'))

def test_integrity_replay_only_no_predictor_or_baseline():
    out,a=m.build();assert out==m.build()[0]
    assert a['inputs']==240 and a['human_adjudication_origin_inputs']==18
    assert a['agreement_origin_inputs']==222 and a['quarantined_inputs']==0
    assert not a['API_authorized'] and not a['baseline_verifier_readiness_pass']
    assert all(a[k]==0 for k in ('API_calls','model_predictions','baseline_training','discovery_fits','Oracle_access','holdout_access'))
    gold=out[m.DEST+'gold_annotations_FINAL.jsonl']
    assert len(gold.splitlines())==240
