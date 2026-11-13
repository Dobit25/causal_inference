import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_review_is_offline_and_selects_intermediate():
 subprocess.run([sys.executable,str(ROOT/'scripts/review_p1_v4_causalarena_tranche12_full250_go_no_go.py')],cwd=ROOT,check=True,capture_output=True)
 a=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche12_result_review_full250_go_no_go_audit.json').read_text());d=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche12_result_review_decision.json').read_text())
 assert a['status']=='PASS_GO_INTERMEDIATE_NOT_FULL250';assert a['new_fits']==a['reference_graph_decodes']==a['semantic_api_calls']==0;assert d['full250_authorized']is False;assert d['incremental_files']==38
def test_projection_counts_are_exact():
 d=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche12_result_review_decision.json').read_text());assert d['resource_projections']['full250']['internal_fits']==51500;assert d['resource_projections']['intermediate50_total']['incremental_internal_fits']==7828
