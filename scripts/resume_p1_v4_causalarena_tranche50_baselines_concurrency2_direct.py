import concurrent.futures,hashlib,json,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from causalarena_smoke_resources import run_guarded
import run_p1_v4_causalarena_tranche50_external_baselines as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_baseline_concurrency2_direct_exec_smoke.yaml';PCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('drift'))if p.read_bytes()!=b else None)
def main():
 c=yaml.safe_load(CFG.read_text());pc=yaml.safe_load(PCFG.read_text());plan=json.loads((ROOT/c['outputs']['resume_plan']).read_text());auth=json.loads((ROOT/c['outputs']['authorization']).read_text());assert auth['resume_plan_sha256']==sha(ROOT/c['outputs']['resume_plan'])and plan['concurrency']==2
 root=ROOT/pc['inputs']['predictions_root'];resroot=ROOT/'results/raw/p1_v4_causalarena_tranche50_incremental38_baselines/concurrency2_resources';envs=plan['direct_environment_executables']
 for key,path in plan['cached_hashes'].items():
  m,i=key.split('|',1);assert sha(root/m/f'{i}.json')==path
 def one(j):
  out=root/j['method']/f"{j['source_identity']}.json"
  if out.exists():return {'cached':True,'job':j}
  cmd=[envs[j['method']],str(base.WORKER),'--method',j['method'],'--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)];x=run_guarded(cmd,timeout_seconds=1800,job_memory_bytes=6442450944,minimum_free_bytes=2147483648);rec={'method':j['method'],'source_identity':j['source_identity'],'returncode':x.returncode,'wall_seconds':x.wall_seconds,'peak_memory_bytes':x.peak_job_memory_bytes,'available_memory_before_bytes':x.available_memory_before_bytes,'stdout_sha256':hashlib.sha256(x.stdout).hexdigest().upper(),'stderr_sha256':hashlib.sha256(x.stderr).hexdigest().upper(),'stderr_tail':x.stderr[-3000:].decode(errors='replace'),'output_exists':out.exists()};once(resroot/j['method']/f"{j['source_identity']}.json",canon(rec));
  if x.returncode or not out.exists():raise RuntimeError(f"baseline worker failed: {j['method']}|{j['source_identity']}")
  return rec
 jobs=plan['jobs']
 for i in range(0,len(jobs),2):
  pair=jobs[i:i+2]
  with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:list(ex.map(one,pair))
 result=base.audit(pc,json.loads((ROOT/pc['outputs']['plan']).read_text()));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
