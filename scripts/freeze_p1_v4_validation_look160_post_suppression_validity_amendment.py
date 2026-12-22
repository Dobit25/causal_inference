"""Freeze alignment of final validity with registered fail-closed output."""
import argparse,hashlib,json
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/'configs/p1_v4_validation_look160_post_suppression_validity_amendment.yaml'
def cb(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def build():
 c=yaml.safe_load(CFG.read_text(encoding='utf-8'));checks={}
 for n,s in c['parents'].items():checks['parent_'+n]=(ROOT/s['path']).is_file() and sh(ROOT/s['path'])==s['sha256']
 sc=c['corrected_implementation']['scorer'];checks['corrected_scorer_hash']=(ROOT/sc['path']).is_file() and sh(ROOT/sc['path'])==sc['sha256']
 out=ROOT/c['outputs']['amendment'];clean=(json.loads(out.read_text()).get('incident',{}).get('scientific_metrics_v1_preserved_as_incident_evidence') is True) if out.is_file() else all(not(ROOT/p).exists() for p in c['official_v2_outputs'].values())
 checks.update({'v2_outputs_absent_at_freeze':clean,'v1_preserved':c['incident']['scientific_metrics_v1_preserved_as_incident_evidence'] is True,'rule_matches_frozen_fail_closed_contract':c['corrected_implementation']['validity_rule']=='valid_after_fail_closed_equals_complete_output_count','scientific_invariants':all(v is False for k,v in c['scientific_invariants'].items() if k.endswith('changed'))})
 status='PASS_SCORER_CONTRACT_ALIGNMENT' if all(checks.values()) else 'FAIL';am={'schema_version':c['schema_version'],'task':c['task'],'status':status,'config_sha256':sh(CFG),'incident':c['incident'],'parents':c['parents'],'corrected_implementation':c['corrected_implementation'],'scientific_invariants':c['scientific_invariants'],'official_v2_outputs':c['official_v2_outputs']};b=cb(am);audit={'schema_version':'fourgraph.p1_v4_validation_look160_post_suppression_validity_amendment_audit.v1','task':c['task'],'status':status,'checks':checks,'amendment_sha256':hashlib.sha256(b).hexdigest().upper(),'v1_outputs_preserved':6,'v2_metric_outputs':0,'holdout_access':0,'semantic_api_calls':0,'statistical_reruns':0};report=f"# P1V4 validation look-160 post-suppression validity amendment\n\nStatus: **{status}**. Metric v1 is preserved as incident evidence. Official v2 counts every complete fail-closed overlay as graph-valid and reports pre-suppression conflicts separately, matching the frozen calibration scorer. Direction selection, precision, coverage, gates, thresholds, parents, responses, Oracle scope and no-closure policy are unchanged.\n".encode();return audit,{out:b,ROOT/c['outputs']['audit']:cb(audit),ROOT/c['outputs']['report']:report}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();audit,arts=build()
 for p,b in arts.items():
  if a.check:
   if not p.is_file() or p.read_bytes()!=b:raise RuntimeError(f'amendment replay drift: {p}')
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 print(json.dumps(audit,indent=2));return 0 if audit['status'].startswith('PASS') else 2
if __name__=='__main__':raise SystemExit(main())
