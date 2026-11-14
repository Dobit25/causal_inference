import hashlib,json,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import score_p1_v4_causalarena_tranche12_reference_authorized as s
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_reference_scoring.yaml';SCORER=ROOT/'scripts/score_p1_v4_causalarena_tranche50_reference.py'
def main():
 c=yaml.safe_load(CFG.read_text());exact=[json.loads(x)for x in(ROOT/c['parents']['exact50']).read_text().splitlines()if x];old={r['source_identity']:r for r in[json.loads(x)for x in(ROOT/c['parents']['old12_refs']).read_text().splitlines()if x]};refs=[]
 for r in exact:
  if r['source_identity']in old:refs.append({**old[r['source_identity']],'cohort':'tranche12'})
  else:refs.append({'source_identity':r['source_identity'],'container_path':r['local_source_path'],'container_sha256':r['source_sha256'],'cohort':'incremental38'})
 assert len(refs)==50 and len({r['source_identity']for r in refs})==50;rp=ROOT/c['outputs']['reference_manifest'];s.write_once(rp,b''.join(s.canon(r)for r in refs))
 pins={k:s.sha(ROOT/v)for k,v in c['parents'].items()};auth={'status':'AUTHORIZED_EXACT_50_REFERENCE_SCORING','explicit_user_authorization':True,'reference_manifest_sha256':s.sha(rp),'scorer_sha256':s.sha(SCORER),'parent_hashes':pins,'authorized_reference_decodes':50,'authorized_metric_rows':600,'no_tuning_after_reference':True};ap=ROOT/c['outputs']['authorization'];s.write_once(ap,s.canon(auth));audit={'status':'PASS_REFERENCE_SCORING_AUTHORIZATION_FROZEN','authorization_sha256':s.sha(ap),'references':50,'metric_rows':600,'reference_decodes_before_execution':0};s.write_once(ROOT/c['outputs']['authorization_audit'],s.canon(audit));print(json.dumps(audit))
if __name__=='__main__':main()
