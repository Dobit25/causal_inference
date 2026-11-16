"""DEV-only plumbing smoke. No live predictor or evaluation-data entry point."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph.semantic_stress_tooling import run_fixture_predictor, score_fixture_predictions, index_unique

def build(mode):
    paths=[ROOT/'tests/fixtures'/f'p1_v4_semantic_stress_dev_{name}.jsonl' for name in ('tasks','expectations')]
    tasks=index_unique([json.loads(x) for x in paths[0].read_text().splitlines() if x],'input_id')
    if len(tasks)!=12 or any(not k.startswith('P1V4STDEV') for k in tasks):raise ValueError('DEV-only scope mismatch')
    result={'status':'PASS_DEV_ONLY_DRY_RUN','planned_fixture_inputs':12,'evaluation_inputs_read':0,'API_calls':0,'Oracle_access':0}
    if mode=='fixture-smoke':
        expected=[json.loads(x) for x in paths[1].read_text().splitlines() if x]
        # Fixed abstaining stub, not a learned baseline; predictor never receives labels.
        def stub(task):return {'pair_id':task['requested_pair']['pair_id'],'status':'NO_DIRECT_DIRECTION_EVIDENCE','cause':None,'effect':None,'evidence_sentence_ids':[]}
        predictions=run_fixture_predictor(tasks,stub)
        summary=score_fixture_predictions(predictions,expected,tasks)
        assert summary['total']==12 and summary['published']==0 and summary['precision'] is None
        result.update(status='PASS_DEV_STUB_PLUMBING_NOT_PERFORMANCE',predictions=12,fixture_assertions='12 rows; zero publication; NA precision',independent_human_gold_used=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['dry-run','fixture-smoke']);a=p.parse_args()
    first=build(a.mode);assert first==build(a.mode)
    print(json.dumps(first,indent=2))
