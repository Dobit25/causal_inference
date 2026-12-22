"""Freeze the HIGH-group execution-scope wiring addendum."""
import argparse, hashlib, json
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]; CFG=ROOT/'configs/p1_v4_validation_look160_oracle_execution_scope_wiring_addendum.yaml'
def cb(x): return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sh(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def build():
 c=yaml.safe_load(CFG.read_text(encoding='utf-8')); checks={}
 for n,s in c['parents'].items(): checks['parent_'+n]=(ROOT/s['path']).is_file() and sh(ROOT/s['path'])==s['sha256']
 sc=c['corrected_implementation']['scorer']; checks['scorer_hash']=(ROOT/sc['path']).is_file() and sh(ROOT/sc['path'])==sc['sha256']
 future=['data/manifests/p1_v4_validation_look160_overlay_oracle_metric_results.json','data/manifests/p1_v4_validation_look160_overlay_oracle_metric_audit.json']
 out=ROOT/c['outputs']['amendment']; clean=(json.loads(out.read_text()).get('incident',{}).get('metric_outputs_created')==0) if out.is_file() else all(not(ROOT/p).exists() for p in future)
 checks.update({'pre_metric_incident':clean and c['incident']['metric_outputs_created']==0,'high_key_matches_frozen_policy':c['corrected_implementation']['execution_scope_addendum']=={'high_agreement':'HIGH'} and c['scientific_invariants']['high_guardrail_group']=='HIGH','scientific_invariants':all(v is False for k,v in c['scientific_invariants'].items() if k.endswith('changed'))})
 status='PASS_IMPLEMENTATION_ONLY_AMENDMENT' if all(checks.values()) else 'FAIL'; amendment={'schema_version':c['schema_version'],'task':c['task'],'status':status,'config_sha256':sh(CFG),'incident':c['incident'],'parents':c['parents'],'corrected_implementation':c['corrected_implementation'],'scientific_invariants':c['scientific_invariants']}; payload=cb(amendment); audit={'schema_version':'fourgraph.p1_v4_validation_look160_oracle_execution_scope_wiring_addendum_audit.v1','task':c['task'],'status':status,'checks':checks,'amendment_sha256':hashlib.sha256(payload).hexdigest().upper(),'metric_outputs':0,'holdout_access':0,'semantic_api_calls':0,'statistical_reruns':0}; report=f"# P1V4 validation look-160 execution-scope wiring addendum\n\nStatus: **{status}**. The execution config now names `HIGH` explicitly as the already-frozen High-guardrail agreement class. No scientific policy, threshold, formula, scene, parent, response, closure, or decision rule changed.\n".encode(); return audit,{out:payload,ROOT/c['outputs']['audit']:cb(audit),ROOT/c['outputs']['report']:report}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();audit,arts=build()
 for p,b in arts.items():
  if a.check:
   if not p.is_file() or p.read_bytes()!=b: raise RuntimeError(f'addendum replay drift: {p}')
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 print(json.dumps(audit,indent=2));return 0 if audit['status'].startswith('PASS') else 2
if __name__=='__main__':raise SystemExit(main())
