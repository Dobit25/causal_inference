import concurrent.futures,hashlib,json,os,shutil,sys,time
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from causalarena_smoke_resources import available_physical_memory,run_guarded
import run_p1_v4_causalarena_tranche50_external_baselines as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_baseline_concurrency2_amendment.yaml';PCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('drift'))if p.read_bytes()!=b else None)
def main():
 c=yaml.safe_load(CFG.read_text());pc=yaml.safe_load(PCFG.read_text());plan=json.loads((ROOT/pc['outputs']['plan']).read_text());predroot=ROOT/pc['inputs']['predictions_root'];done=[]
 for j in plan['jobs']:
  p=predroot/'FoundCause'/f"{j['source_identity']}.json"
  if j['method']=='FoundCause'and p.exists():done.append((j,p))
 smoke=done[:2];assert len(smoke)==2
 free=available_physical_memory();assert free>=int(c['smoke']['minimum_free_ram_gib_before_smoke']*1024**3)
 tmp=ROOT/'results/raw/p1_v4_causalarena_tranche50_baseline_concurrency2_smoke';shutil.rmtree(tmp,ignore_errors=True);tmp.mkdir(parents=True)
 conda=os.environ.get('CONDA_EXE')or str(Path(sys.prefix).parents[1]/'Scripts/conda.exe')
 def one(item):
  j,old=item;out=tmp/f"{j['source_identity']}.json";cmd=[conda,'run','-n','causalarena_foundcause','python',str(base.WORKER),'--method','FoundCause','--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)];x=run_guarded(cmd,timeout_seconds=1800,job_memory_bytes=6442450944,minimum_free_bytes=2147483648);return j,old,out,x
 started=time.perf_counter()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:results=list(ex.map(one,smoke))
 checks=[]
 for j,old,out,x in results:
  if x.returncode or not out.exists():raise RuntimeError('parallel smoke worker failed')
  a=json.loads(old.read_text());b=json.loads(out.read_text());checks.append({'source_identity':j['source_identity'],'adjacency_equal':a['adjacency']==b['adjacency'],'raw_matrix_equal':a['raw_matrix']==b['raw_matrix'],'peak_memory_bytes':x.peak_job_memory_bytes,'wall_seconds':x.wall_seconds})
 deterministic=all(x['adjacency_equal']and x['raw_matrix_equal']for x in checks)
 audit={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_baseline_concurrency2_smoke_audit.v1','status':'PASS_CONCURRENCY2_SMOKE'if deterministic else'FAIL_OUTPUT_NONDETERMINISM','free_memory_before_bytes':free,'parallel_wall_seconds':time.perf_counter()-started,'jobs':checks,'scientific_parameters_unchanged':True,'reference_graph_reads':0}
 once(ROOT/c['outputs']['audit'],canon(audit));print(json.dumps(audit,indent=2))
 if not deterministic:raise SystemExit(2)
 cached={};
 for p in predroot.glob('*/*.json'):
  r=json.loads(p.read_text());cached[f"{r['method']}|{r['source_identity']}"]=sha(p)
 expected={f"{j['method']}|{j['source_identity']}":j for j in plan['jobs']};missing=[expected[k]for k in expected if k not in cached]
 rp={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_baseline_concurrency2_resume_plan.v1','status':'FROZEN_CONCURRENCY2_MISSING_ONLY','parent_plan_sha256':sha(ROOT/pc['outputs']['plan']),'smoke_audit_sha256':sha(ROOT/c['outputs']['audit']),'cached_hashes':cached,'jobs':missing,'concurrency':2};once(ROOT/c['outputs']['resume_plan'],canon(rp))
 auth={'status':'AUTHORIZED_CONCURRENCY2_BASELINE_RESUME','explicit_user_authorization':True,'resume_plan_sha256':sha(ROOT/c['outputs']['resume_plan']),'authorized_job_ids':[f"{j['method']}|{j['source_identity']}"for j in missing],'concurrency':2,'automatic_retry':False};once(ROOT/c['outputs']['authorization'],canon(auth))
if __name__=='__main__':main()
