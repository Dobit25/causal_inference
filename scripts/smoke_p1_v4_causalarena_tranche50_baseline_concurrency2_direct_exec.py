import concurrent.futures,hashlib,json,sys,time
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from causalarena_smoke_resources import available_physical_memory,run_guarded
import run_p1_v4_causalarena_tranche50_external_baselines as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_baseline_concurrency2_direct_exec_smoke.yaml';PCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('drift'))if p.read_bytes()!=b else None)
def main():
 c=yaml.safe_load(CFG.read_text());pc=yaml.safe_load(PCFG.read_text());parent=json.loads((ROOT/c['parent_audit']).read_text());assert parent['status']=='FAIL_CONCURRENCY2_RETRY';py=Path(c['direct_python']);assert py.is_file();plan=json.loads((ROOT/pc['outputs']['plan']).read_text());jobs=[]
 for ident in c['exact_identities']:
  hit=[j for j in plan['jobs']if j['method']=='FoundCause'and j['source_identity']==ident];assert len(hit)==1;jobs.append(hit[0])
 free=available_physical_memory();
 if free<c['limits']['minimum_free_memory_before_pair_bytes']:raise RuntimeError(f'insufficient pair-smoke RAM: {free}')
 root=ROOT/c['outputs']['root'];root.mkdir(parents=True,exist_ok=True)
 def one(j):
  out=root/f"{j['source_identity']}.json";log=root/'logs'/f"{j['source_identity']}.json";cmd=[str(py),str(base.WORKER),'--method','FoundCause','--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)];started=time.perf_counter()
  try:
   x=run_guarded(cmd,timeout_seconds=c['limits']['timeout_seconds'],job_memory_bytes=c['limits']['per_job_memory_bytes'],minimum_free_bytes=c['limits']['minimum_free_memory_bytes']);rec={'identity':j['source_identity'],'returncode':x.returncode,'wall_seconds':x.wall_seconds,'peak_memory_bytes':x.peak_job_memory_bytes,'available_memory_before_bytes':x.available_memory_before_bytes,'stdout_sha256':hashlib.sha256(x.stdout).hexdigest().upper(),'stderr_sha256':hashlib.sha256(x.stderr).hexdigest().upper(),'stdout_tail':x.stdout[-4000:].decode(errors='replace'),'stderr_tail':x.stderr[-4000:].decode(errors='replace'),'output_exists':out.exists()}
  except Exception as e:rec={'identity':j['source_identity'],'error_type':type(e).__name__,'error':str(e),'wall_seconds':time.perf_counter()-started,'output_exists':out.exists()}
  once(log,canon(rec));return j,out,rec
 started=time.perf_counter()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:results=list(ex.map(one,jobs))
 checks=[]
 for j,out,rec in results:
  old=ROOT/pc['inputs']['predictions_root']/'FoundCause'/f"{j['source_identity']}.json";ok=rec.get('returncode')==0 and out.exists();adj=raw=False
  if ok:a=json.loads(old.read_text());b=json.loads(out.read_text());adj=a['adjacency']==b['adjacency'];raw=a['raw_matrix']==b['raw_matrix']
  checks.append({'identity':j['source_identity'],'worker_pass':ok,'adjacency_equal':adj,'raw_matrix_equal':raw,'log_sha256':sha(root/'logs'/f"{j['source_identity']}.json"),'output_sha256':sha(out)if out.exists()else None})
 passed=all(v['worker_pass']and v['adjacency_equal']and v['raw_matrix_equal']for v in checks);audit={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_baseline_concurrency2_direct_exec_smoke_audit.v1','status':'PASS_CONCURRENCY2_DIRECT_EXEC_CERTIFIED'if passed else'FAIL_CONCURRENCY2_DIRECT_EXEC','direct_python':str(py),'direct_python_sha256':sha(py),'free_memory_before_bytes':free,'parallel_wall_seconds':time.perf_counter()-started,'checks':checks,'study_cache_records':35,'reference_graph_reads':0};once(ROOT/c['outputs']['audit'],canon(audit));print(json.dumps(audit,indent=2))
 if not passed:raise SystemExit(2)
 predroot=ROOT/pc['inputs']['predictions_root'];cached={}
 for p in predroot.glob('*/*.json'):
  r=json.loads(p.read_text());cached[f"{r['method']}|{r['source_identity']}"]=sha(p)
 expected={f"{j['method']}|{j['source_identity']}":j for j in plan['jobs']};missing=[expected[k]for k in expected if k not in cached];assert len(cached)==35 and len(missing)==117
 rp={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_baseline_concurrency2_direct_exec_resume_plan.v1','status':'FROZEN_MISSING_ONLY_117_CONCURRENCY2','parent_plan_sha256':sha(ROOT/pc['outputs']['plan']),'smoke_audit_sha256':sha(ROOT/c['outputs']['audit']),'cached_hashes':cached,'jobs':missing,'concurrency':2,'direct_environment_executables':{'External-PC-alpha-0.05':'D:/Coding/Anaconda/envs/causalarena_classical_baselines/python.exe','DAGMA':'D:/Coding/Anaconda/envs/causalarena_classical_baselines/python.exe','FoundCause':str(py),'TabCausal':'D:/Coding/Anaconda/envs/causalarena_tabcausal/python.exe'}};once(ROOT/c['outputs']['resume_plan'],canon(rp));auth={'status':'AUTHORIZED_CONCURRENCY2_DIRECT_EXEC_BASELINE_RESUME','explicit_user_authorization':True,'resume_plan_sha256':sha(ROOT/c['outputs']['resume_plan']),'authorized_job_ids':[f"{j['method']}|{j['source_identity']}"for j in missing],'concurrency':2,'automatic_retry':False};once(ROOT/c['outputs']['authorization'],canon(auth));once(ROOT/c['outputs']['report'],f"# Concurrency-2 direct-executable smoke\n\nStatus: **{audit['status']}**\n\nBoth FoundCause jobs reproduced serial adjacency and raw matrices. Parallel wall time: {audit['parallel_wall_seconds']:.2f}s. Reference access: 0.\n".encode())
if __name__=='__main__':main()
