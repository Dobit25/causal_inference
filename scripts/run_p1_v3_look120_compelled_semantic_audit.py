"""Frozen-cache compelled-direction semantic audit; retrospective only."""
from __future__ import annotations
import hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];C=ROOT/'configs/p1_v3_look120_compelled_semantic_audit.yaml'
def enc(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def render(oracle=False):
 c=yaml.safe_load(C.read_text());I={k:ROOT/v for k,v in c['inputs'].items()};O={k:ROOT/v for k,v in c['outputs'].items()}; graphs=rows(I['constrained_graphs']);gs=rows(I['frozen_groups']); idx={(x['scene_id'],x['story_variant'],tuple(sorted((x['node_a_id'],x['node_b_id'])))):x for x in gs}; protocol={'task':c['task'],'config_sha256':sha(C),'inputs':{k:sha(v) for k,v in I.items() if k!='scene_root'},'policy':c['policy'],'scope':c['scope'],'retrospective_diagnostic_only':True}; cov=[]; replay=[]
 for g in graphs:
  sid,m=g['scene_id'],g['method'];
  for v in c['scope']['variants']:
   for edge in g['graph']['directed']:
    pair=tuple(sorted(edge)); x=idx.get((sid,v,pair)); status='NOT_IN_FROZEN_POOL' if x is None else ('EVALUABLE_COMPLETE' if x['completeness']=='COMPLETE' else 'EVALUABLE_INCOMPLETE')
    cov.append({'scene_id':sid,'method':m,'variant':v,'statistical_direction':edge,'coverage_status':status})
    audit='NOT_EVALUABLE' if x is None else 'SEMANTIC_UNRESOLVED'
    if x and x['completeness']=='COMPLETE':
     if x['agreement'] in c['scope']['agreements'] and x['candidate_direction']:
      d=(x['node_a_id'],x['node_b_id']) if x['candidate_direction']=='A_TO_B' else (x['node_b_id'],x['node_a_id']); audit='SEMANTIC_CONFIRMED' if tuple(edge)==d else 'SEMANTIC_CONFLICT'
     elif x['agreement'] in ('UNCERTAIN','MEDIUM'):audit='SEMANTIC_ABSTAIN'
    replay.append({'scene_id':sid,'method':m,'variant':v,'statistical_direction':edge,'semantic_audit':audit,'agreement':x['agreement'] if x else None,'completeness':x['completeness'] if x else None})
 counts=Counter(x['coverage_status'] for x in cov); auth={'task':c['task'],'status':'AUTHORIZED_ORACLE_LOOK120_REVIEW_ONLY','oracle_scope':'existing_120_calibration_scenes','parents':protocol['inputs'],'no_api':True,'no_rerun':True}
 out={O['protocol']:enc(protocol),O['coverage']:b''.join(enc(x) for x in cov),O['replay']:b''.join(enc(x) for x in replay),O['authorization']:enc(auth)}
 if oracle:
  metric=defaultdict(lambda:Counter())
  for x in replay:
   od={tuple(e) for e in json.loads((I['scene_root']/x['scene_id']/'scm_internal.json').read_text())['oracle_dag']['directed']};a=metric[(x['method'],x['variant'])];a['baseline_total']+=1;a['baseline_correct']+=tuple(x['statistical_direction']) in od
   if x['semantic_audit']=='SEMANTIC_CONFIRMED':a['confirmed']+=1;a['confirmed_correct']+=tuple(x['statistical_direction']) in od
   a[x['semantic_audit']]+=1
  res={'task':c['task'],'retrospective_only':True,'results':{f'{m}/{v}':{**a,'baseline_precision':a['baseline_correct']/a['baseline_total'],'confirmed_precision':a['confirmed_correct']/a['confirmed'] if a['confirmed'] else None,'retention':a['confirmed']/a['baseline_total']} for (m,v),a in metric.items()}};out[O['results']]=enc(res); out[O['report']]=('# compelled semantic audit\n\n'+json.dumps(res,indent=2)+'\n').encode();audit={'status':'PASS_COMPELLED_AUDIT','coverage':dict(counts),'replay_records':len(replay),'oracle_access':True,'api_calls':0,'statistical_reruns':0,'holdout':False,'hashes':{str(k.relative_to(ROOT)):hashlib.sha256(v).hexdigest().upper() for k,v in out.items()}};out[O['audit']]=enc(audit)
 return out
def main():
 p=render(False)
 for k,v in p.items():k.parent.mkdir(parents=True,exist_ok=True);k.write_bytes(v)
 p=render(True)
 for k,v in p.items():k.parent.mkdir(parents=True,exist_ok=True);k.write_bytes(v)
 print((ROOT/yaml.safe_load(C.read_text())['outputs']['audit']).read_text())
if __name__=='__main__':main()
