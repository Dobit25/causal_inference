"""Offline scientific review of frozen look-120 ensemble outputs."""
from __future__ import annotations
import hashlib, json, sys
from collections import defaultdict
from pathlib import Path
from typing import Any
import yaml
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from fourgraph.sequential_evidence import risk_e_value, crosses
CONFIG=ROOT/'configs/p1_v3_nano_medium_calibration_look120_scientific_review.yaml'
def b(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def d(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def rows(p:Path):return [json.loads(x) for x in p.read_text().splitlines() if x]
def main():
 c=yaml.safe_load(CONFIG.read_text()); ins={k:ROOT/v for k,v in c['inputs'].items()}; hashes={k:d(v) for k,v in ins.items() if k!='scene_root'}
 audit=json.loads(ins['ensemble_audit'].read_text()); assert audit['status']=='PASS_LOOK120_ENSEMBLE_COMPLETION'
 groups={(x['scene_id'],x['story_variant'],x['pair_id']):x for x in rows(ins['six_vote_groups'])}
 replay=[x for x in rows(ins['ensemble_replay']) if x['condition']==c['scope']['primary_condition'] and x['variant'] in c['scope']['certification_variants']]
 oracle={};
 for sd in sorted(x for x in ins['scene_root'].iterdir() if x.is_dir()): oracle[sd.name]={tuple(e) for e in json.loads((sd/'scm_internal.json').read_text())['oracle_dag']['directed']}
 by=defaultdict(list)
 for x in replay: by[(x['scene_id'],x['variant'])].append(x)
 result={'schema_version':'fourgraph.p1_v3_nano_medium_calibration_look120_scientific_review.v1','task':c['task'],'tracks':{},'comparators':json.loads(ins['ensemble_metrics'].read_text())['conditions'],'limitations':['development calibration look only','no threshold/candidate selection']}
 gate=c['gates']
 for track in ('semantic_selected_only','hybrid_meek_closure'):
  policies={}
  for variant in c['scope']['certification_variants']:
   published=[]; cover=[]; losses=[]; high_losses=[]; parents_failed=conflicts=0
   for (sid,var),rs in by.items():
    if var!=variant: continue
    r=rs[0]; parents_failed+=r['status']=='FAIL_CLOSED_PARENT'; conflicts+=r['status']=='FAIL_CLOSED_GLOBAL_CONFLICT'
    edges=r['semantic_selected_after_filter'] if track=='semantic_selected_only' else r['semantic_selected_after_filter']+r['closure_propagated']
    cover.append(len(edges)/len(r['candidate_edges']) if r['candidate_edges'] else 0.0)
    if edges:
     wrong=sum(tuple(e) not in oracle[sid] for e in edges); losses.append(wrong/len(edges)); published += [(sid,tuple(e)) for e in edges]
    high=[]
    for e in r['semantic_selected_after_filter']:
     pair=tuple(sorted(e)); g=next((g for g in groups.values() if g['scene_id']==sid and g['story_variant']==variant and tuple(sorted((g['node_a_id'],g['node_b_id'])))==pair),None)
     if g and g['agreement']=='HIGH':high.append(e)
    if high: high_losses.append(sum(tuple(e) not in oracle[sid] for e in high)/len(high))
   correct=sum(e in oracle[s] for s,e in published); n=len(published); ev=float(risk_e_value(sum(losses),len(losses),gate['risk_error_ceiling'],gate['risk_alternatives'])) if losses else 0
   high_ev=float(risk_e_value(sum(high_losses),len(high_losses),.10,[.005,.01,.02,.04,.06,.08])) if high_losses else 0
   policies[variant]={'published':n,'correct':correct,'precision':correct/n if n else None,'scene_mean_coverage':sum(cover)/len(cover),'risk_e_value':ev,'precision_crosses':bool(crosses(ev,gate['alpha_per_policy'])),'coverage_pass':sum(cover)/len(cover)>=gate['coverage_floor'],'contributing_scenes':len(losses),'high_contributing_scenes':len(high_losses),'high_e_value':high_ev,'high_pass':len(high_losses)>=gate['high_minimum_contributing_scenes'] and bool(crosses(high_ev,.025)),'parent_fail_closed_scenes':parents_failed,'global_conflict_scenes':conflicts}
  result['tracks'][track]=policies
 primary=result['tracks'][track]; result['tracks'][track]['decision']='PASS_EARLY' if all(v['precision_crosses'] and v['coverage_pass'] and v['high_pass'] and v['contributing_scenes']>=gate['minimum_contributing_scenes'] for v in primary.values()) else 'CONTINUE_TO_REGISTERED_LOOK_160'
 result['diagnostics']=json.loads(ins['oracle_results'].read_text())['diagnostics']; result['status']='PASS_LOOK120_SCIENTIFIC_REVIEW'
 out={k:ROOT/v for k,v in c['outputs'].items()}; body=b(result); audit2={'status':'PASS_LOOK120_SCIENTIFIC_REVIEW','hashes':hashes,'checks':{'no_api':True,'no_rerun':True,'look160_not_run':True,'holdout':False,'ensemble_audit_pass':True},'result_sha256':hashlib.sha256(body).hexdigest().upper()}; report='# Look 120 scientific review\n\n'+json.dumps(result,indent=2)+'\n'
 for p,v in ((out['results'],body),(out['audit'],b(audit2)),(out['report'],report.encode())):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 print(json.dumps(audit2,indent=2))
if __name__=='__main__':main()
