import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location('cache_audit',Path(__file__).resolve().parents[1]/'scripts/audit_p1_v4_decisive_ablation_cache.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_missing_pair_blocks_not_abstains():
    r = module.coverage({('X000','X001'),('X001','X002')},{('X000','X001')})
    assert r['status']=='BLOCKED' and r['missing']==1
    assert r['missing_pairs']==[('X001','X002')]

def test_pair_order_and_duplicates():
    assert module.pair('X002','X000')==('X000','X002')
    with pytest.raises(ValueError): module.pair('X000','X000')
    with pytest.raises(ValueError): module.unique([{'id':1},{'id':1}],lambda r:r['id'])

def test_cached_invalid_outcome_is_present_not_missing():
    r=module.coverage({('X000','X001')},{('X000','X001'): {'pair_valid':False}})
    assert r['status']=='CACHE_ADMISSIBLE' and r['missing']==0

def test_frozen_cache_replay():
    first,audit=module.build()
    assert first==module.build()[0]
    assert audit['checks']['pair_votes_linked_to_raw']==18252
    assert all(v==0 for v in audit['boundaries'].values())
