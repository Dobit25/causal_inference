"""Retrospective engineering diagnostic; never selects a scientific policy."""
from __future__ import annotations
import json,os,sys,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from adapters.tetrad_adapter import TetradAdapter
from fourgraph.causalds_scd import SceneData
from fourgraph.p1_generation import standardize
from fourgraph.partial_graph import PartialGraph,validate_cpdag
JAR=ROOT/'data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar'; H='5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051'; PAR=ROOT/'data/manifests/p1_v3_nano_medium_calibration_look120_ensemble_completion_parents.jsonl'; OUT=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_diagnostic.jsonl'; AUD=ROOT/'data/manifests/p1_v3_ensemble_constrained_look120_diagnostic_audit.json'
def main():
 os.environ['JAVA_HOME']=str(Path(sys.prefix)/'Library/lib/jvm');os.environ['PATH']=str(Path(sys.prefix)/'Library/bin')+os.pathsep+os.environ['PATH']; a=TetradAdapter(JAR,H); parents=[json.loads(x) for x in PAR.read_text().splitlines() if x]; ens={x['scene_id']:x['parent_graph'] for x in parents if x['condition']=='primary_ensemble'}; rows=[]
 for sid,p in sorted(ens.items()):
  d=ROOT/'data/generated/p1_v3_nano_medium_calibration_look120'/sid;m=json.loads((d/'metadata.json').read_text());v=np.load(d/'observations.npy');nodes=m['nodes'];allowed={tuple(x) for x in p['directed']+p['undirected']};scene=SceneData(sid,tuple(nodes),(False,)*len(nodes),standardize(v)); oracle={tuple(sorted(x)) for x in json.loads((d/'scm_internal.json').read_text())['oracle_dag']['directed']}
  for method,param in [('BOSS',{'penalty_discount':1.0,'truncation_limit':3}),('FGES',{'penalty_discount':1.0,'max_degree':-1,'symmetric_first_step':False,'faithfulness_assumed':False})]:
   g,t=a.run_constrained(scene,method,param,allowed);pg=PartialGraph.build(g['nodes'],g['directed'],g['undirected']);validate_cpdag(pg);e=pg.skeleton;tp=len(e&oracle); rows.append({'scene_id':sid,'method':method,'graph':g,'valid_cpdag':True,'runtime_seconds':t,'candidate_edges':len(allowed),'edges':len(e),'tp':tp,'fp':len(e-oracle),'fn':len(oracle-e),'precision':tp/len(e) if e else 1.0,'recall':tp/len(oracle) if oracle else 1.0})
 OUT.write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows)); summaries={}
 for method in ('BOSS','FGES'):
  q=[x for x in rows if x['method']==method];tp=sum(x['tp'] for x in q);fp=sum(x['fp'] for x in q);fn=sum(x['fn'] for x in q);summaries[method]={'scenes':len(q),'valid_cpdag':sum(x['valid_cpdag'] for x in q),'precision':tp/(tp+fp) if tp+fp else 1,'recall':tp/(tp+fn) if tp+fn else 1,'mean_edges':sum(x['edges'] for x in q)/len(q)}
 audit={'status':'PASS_RETROSPECTIVE_DIAGNOSTIC','fits':len(rows),'summaries':summaries,'api_calls':0,'new_cohort':0,'selection':False,'holdout':False,'output_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest().upper()};AUD.write_text(json.dumps(audit,sort_keys=True)+'\n');print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
