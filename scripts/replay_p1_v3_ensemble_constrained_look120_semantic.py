"""Offline semantic replay for constrained-BOSS/FGES look-120 diagnostic."""
from __future__ import annotations
import json,sys,hashlib
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from fourgraph.partial_graph import PartialGraph,consistent_extension,validate_cpdag
from fourgraph.edge_selective import _orient,_r1,_r2,_r3,_r4
G=ROOT/'data/manifests/p1_v3_nano_medium_calibration_look120_six_vote_groups_alias_mapping_amendment.jsonl'; D=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_diagnostic.jsonl'; OUT=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_semantic_replay.jsonl'; AUD=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_semantic_replay_audit.json'; MET=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_semantic_replay_metrics.json'
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def closure_after_validated_parent(parent, selected):
 g=parent; trace=[]
 for s,t in sorted(set(selected)):
  g=_orient(g,s,t);trace.append({'step':len(trace),'source':s,'target':t,'rule':'semantic_selected'})
 while True:
  changed=False
  for name,rule in (('R1',_r1),('R2',_r2),('R3',_r3),('R4',_r4)):
   for l,r in sorted(g.undirected):
    d=rule(g,l,r)
    if d is not None:
     g=_orient(g,*d);trace.append({'step':len(trace),'source':d[0],'target':d[1],'rule':name});changed=True;break
   if changed:break
  if not changed:return g,trace
def main():
 groups=rows(G); graphs={(r['scene_id'],r['method']):r['graph'] for r in rows(D)}; by=defaultdict(list)
 for g in groups:
  if g['story_variant'] in ('full','partial') and g['automatic_candidate'] and g['candidate_direction']:
   e=(g['node_a_id'],g['node_b_id']) if g['candidate_direction']=='A_TO_B' else (g['node_b_id'],g['node_a_id']);by[(g['scene_id'],g['story_variant'])].append(e)
 replay=[]; agg=defaultdict(lambda:defaultdict(lambda:defaultdict(lambda:defaultdict(int))))
 for (sid,method),gr in sorted(graphs.items()):
  p=PartialGraph.build(gr['nodes'],gr['directed'],gr['undirected']); valid=True
  try:validate_cpdag(p);consistent_extension(p)
  except Exception:valid=False
  oracle={tuple(x) for x in json.loads((ROOT/'data/generated/p1_v3_nano_medium_calibration_look120'/sid/'scm_internal.json').read_text())['oracle_dag']['directed']}; sk={tuple(sorted(x)) for x in oracle}
  for var in ('full','partial'):
   raw=by[(sid,var)]; kept=[e for e in raw if tuple(sorted(e)) in p.undirected] if valid else []; dropped=[e for e in raw if e not in kept]
   status='PASS'; closure=[]; output=p
   if not valid:status='FAIL_CLOSED_PARENT'
   else:
    try: output,closure=closure_after_validated_parent(p,kept);consistent_extension(output)
    except Exception:status='FAIL_CLOSED_GLOBAL_CONFLICT';kept=[];closure=[];output=p
   for track,edges in [('semantic_selected_only',kept),('semantic_plus_meek',kept+[(x['source'],x['target']) for x in closure if x['rule']!='semantic_selected'])]:
    a=agg[method][var][track];a['candidate_edges']+=len(p.undirected);a['published']+=len(edges);a['correct']+=sum(e in oracle for e in edges);a['fp_oriented']+=sum(tuple(sorted(e)) not in sk for e in edges);a['parent_fail']+=status=='FAIL_CLOSED_PARENT';a['conflict']+=status=='FAIL_CLOSED_GLOBAL_CONFLICT'
   replay.append({'scene_id':sid,'method':method,'variant':var,'status':status,'candidate_edges':[list(x) for x in sorted(p.undirected)],'semantic_selected':[list(x) for x in kept],'closure_propagated':[list((x['source'],x['target'])) for x in closure if x['rule']!='semantic_selected'],'dropped_outside_parent':[list(x) for x in dropped],'output_graph':output.to_dict()})
 metrics={}
 for m,vs in agg.items():
  metrics[m]={}
  for v,ts in vs.items():
   metrics[m][v]={}
   for t,a in ts.items(): metrics[m][v][t]={**a,'precision':a['correct']/a['published'] if a['published'] else None,'coverage':a['published']/a['candidate_edges'] if a['candidate_edges'] else None,'abstention':1-a['published']/a['candidate_edges'] if a['candidate_edges'] else None}
 OUT.write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in replay)); MET.write_text(json.dumps({'status':'PASS_RETROSPECTIVE_SEMANTIC_REPLAY','metrics':metrics},sort_keys=True)+'\n');audit={'status':'PASS_RETROSPECTIVE_SEMANTIC_REPLAY','records':len(replay),'methods':['BOSS','FGES'],'raw_semantic_responses_reused':2640,'api_calls':0,'statistical_reruns':0,'holdout':False,'replay_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest().upper(),'metrics_sha256':hashlib.sha256(MET.read_bytes()).hexdigest().upper()};AUD.write_text(json.dumps(audit,sort_keys=True)+'\n');print(json.dumps({'audit':audit,'metrics':metrics},indent=2))
if __name__=='__main__':main()
