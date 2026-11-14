import hashlib,json,math,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import run_p1_v4_causalarena_tranche50_external_baselines as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_foundcause_cleanup_hang_resume.yaml';PCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('drift'))if p.read_bytes()!=b else None)
def main():
 c=yaml.safe_load(CFG.read_text());pc=yaml.safe_load(PCFG.read_text());parent=json.loads((ROOT/pc['outputs']['plan']).read_text());root=ROOT/pc['inputs']['predictions_root'];ident=c['quarantined_identity'];qp=root/'FoundCause'/f'{ident}.json';q=json.loads(qp.read_text());job=[j for j in parent['jobs']if j['method']=='FoundCause'and j['source_identity']==ident][0]
 d=len(q['node_ids']);checks={'hash':sha(qp)==c['quarantined_sha256'],'identity':q['source_identity']==ident,'method':q['method']=='FoundCause','input_hash':q['input_sha256']==job['input_sha256'],'square_matrices':len(q['adjacency'])==d and all(len(x)==d for x in q['adjacency'])and len(q['raw_matrix'])==d and all(len(x)==d for x in q['raw_matrix']),'finite':all(math.isfinite(float(v))for m in ('adjacency','raw_matrix')for row in q[m]for v in row),'edge_count':q['edge_count']==sum(sum(int(v)for v in row)for row in q['adjacency']),'reference_zero':q['reference_graph_access']==0}
 if not all(checks.values()):raise RuntimeError(checks)
 cached={}
 for p in root.glob('*/*.json'):
  r=json.loads(p.read_text());cached[f"{r['method']}|{r['source_identity']}"]=sha(p)
 expected={f"{j['method']}|{j['source_identity']}":j for j in parent['jobs']};missing=[expected[k]for k in expected if k not in cached];order={'FoundCause':0,'External-PC-alpha-0.05':1,'DAGMA':2,'TabCausal':3};missing.sort(key=lambda j:(order[j['method']],j['source_identity']));assert len(cached)==95 and len(missing)==57
 disp={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_foundcause_cleanup_hang_disposition.v1','status':'PASS_COMPLETE_OUTPUT_ACCEPTED_CLEANUP_HANG_DISPOSITIONED','identity':ident,'output_sha256':sha(qp),'checks':checks,'cached_records':95,'missing_records':57,'reference_graph_reads':0};dp=ROOT/c['outputs']['disposition'];once(dp,canon(disp))
 plan={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_post_cleanup_resume_plan.v1','status':'FROZEN_MISSING_ONLY_57_CONCURRENCY2','parent_plan_sha256':sha(ROOT/pc['outputs']['plan']),'disposition_sha256':sha(dp),'cached_hashes':cached,'jobs':missing,'limits':c['execution'],'direct_environment_executables':{'External-PC-alpha-0.05':'D:/Coding/Anaconda/envs/causalarena_classical_baselines/python.exe','DAGMA':'D:/Coding/Anaconda/envs/causalarena_classical_baselines/python.exe','FoundCause':'D:/Coding/Anaconda/envs/causalarena_foundcause/python.exe','TabCausal':'D:/Coding/Anaconda/envs/causalarena_tabcausal/python.exe'}};pp=ROOT/c['outputs']['resume_plan'];once(pp,canon(plan));auth={'status':'AUTHORIZED_POST_CLEANUP_HANG_MISSING57_RESUME','explicit_user_authorization':True,'resume_plan_sha256':sha(pp),'authorized_job_ids':[f"{j['method']}|{j['source_identity']}"for j in missing],'concurrency':2,'automatic_retry':False};once(ROOT/c['outputs']['authorization'],canon(auth));print(json.dumps({'status':disp['status'],'cached':95,'missing':57,'foundcause_missing':sum(j['method']=='FoundCause'for j in missing)},indent=2))
if __name__=='__main__':main()
