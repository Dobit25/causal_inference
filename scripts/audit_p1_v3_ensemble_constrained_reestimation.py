"""Synthetic-only conformance for constrained BOSS/FGES adapter."""
from __future__ import annotations
import hashlib,json,os,sys
from pathlib import Path
import numpy as np,yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from adapters.tetrad_adapter import TetradAdapter,TetradAdapterError
from fourgraph.causalds_scd import SceneData
from fourgraph.partial_graph import PartialGraph,validate_cpdag,consistent_extension
C=ROOT/'configs/p1_v3_ensemble_constrained_reestimation_conformance.yaml'
def enc(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main():
 c=yaml.safe_load(C.read_text()); os.environ['JAVA_HOME']=str(Path(sys.prefix)/'Library/lib/jvm');os.environ['PATH']=str(Path(sys.prefix)/'Library/bin')+os.pathsep+os.environ['PATH']
 f=c['fixture'];nodes=tuple(f['nodes']); allowed={tuple(x) for x in f['allowed_edges']}; rng=np.random.default_rng(f['seed']);x=rng.normal(size=(f['rows'],len(nodes))); x[:,1]+=.7*x[:,0];x[:,2]+=.5*x[:,1];s=SceneData('SYN_CONSTRAINED',nodes,(False,)*len(nodes),x)
 a=TetradAdapter(ROOT/c['environment']['tetrad_jar'],c['environment']['tetrad_sha256']); records=[]; checks={}
 for method in ('BOSS','FGES'):
  g1,_=a.run_constrained(s,method,c['methods'][method],allowed);g2,_=a.run_constrained(s,method,c['methods'][method],allowed)
  graph=PartialGraph.build(g1['nodes'],g1['directed'],g1['undirected']);validate_cpdag(graph);consistent_extension(graph)
  edges={tuple(sorted(e)) for e in g1['directed']+g1['undirected']};checks[method]={'forbidden_edges_absent':edges.issubset(allowed),'deterministic':g1==g2,'valid_cpdag':True};records.append({'method':method,'graph':g1,'edges':sorted(edges)})
 try:a.run_constrained(s,'BOSS',c['methods']['BOSS'],{('X000','BAD')});checks['malformed_mask_fail_closed']=False
 except TetradAdapterError:checks['malformed_mask_fail_closed']=True
 manifest={'task':c['task'],'adapter_sha256':sha(ROOT/c['adapter']),'config_sha256':sha(C),'fixture':f,'records':records,'checks':checks,'boundaries':c['boundaries']}
 audit={'task':c['task'],'status':'PASS' if all(v if isinstance(v,bool) else all(v.values()) for v in checks.values()) else 'FAIL','checks':checks,'manifest_sha256':hashlib.sha256(enc(manifest)).hexdigest().upper(),'adapter_sha256':manifest['adapter_sha256'],'api_calls':0,'study_scene_access':False,'oracle_access':False,'holdout_access':False}
 for k,v in c['outputs'].items():
  p=ROOT/v;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(enc(manifest if k=='manifest' else audit if k=='audit' else {'audit':audit,'manifest':manifest}))
 print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
