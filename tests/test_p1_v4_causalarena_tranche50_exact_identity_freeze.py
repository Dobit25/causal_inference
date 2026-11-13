import json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def loadlines(name): return [json.loads(x) for x in (ROOT/name).read_text().splitlines() if x]
def test_exact_scenarios_and_replicates():
    rows=loadlines('data/manifests/p1_v4_causalarena_tranche50_exact_inputs.jsonl')
    assert len(rows)==50 and len({r['scm_id'] for r in rows})==50
    assert Counter(r['selection_origin'] for r in rows)=={'retained_tranche12':12,'deterministic_incremental38':38}
def test_execution_identity_counts():
    full=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_execution_plan.json').read_text())
    inc=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_execution_plan.json').read_text())
    assert full['planned_jobs']==10300 and inc['planned_jobs']==7828
    assert len({j['run_id'] for j in full['jobs']})==10300
def test_offline_boundary():
    audit=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_exact_identity_freeze_audit.json').read_text())
    assert audit['status'].startswith('PASS_')
    for key in ('reference_graph_reads','statistical_fits','baseline_predictions','semantic_api_calls'):
        assert audit['checks'][key]==0
    assert audit['checks']['full250_authorized'] is False
