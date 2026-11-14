import concurrent.futures,hashlib,json,sys,time
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from causalarena_smoke_resources import run_guarded
import run_p1_v4_causalarena_tranche50_external_baselines as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_foundcause_cleanup_hang_resume.yaml';PCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml'
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('drift'))if p.read_bytes()!=b else None)
def main():
 c=yaml.safe_load(CFG.read_text());pc=yaml.safe_load(PCFG.read_text());plan=json.loads((ROOT/c['outputs']['resume_plan']).read_text());root=ROOT/pc['inputs']['predictions_root'];resroot=ROOT/'results/raw/p1_v4_causalarena_tranche50_incremental38_baselines/post_cleanup_resources';env=plan['direct_environment_executables']
 def one(j):
  out=root/j['method']/f"{j['source_identity']}.json"
  if out.exists():return
  cmd=[env[j['method']],str(base.WORKER),'--method',j['method'],'--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)];started=time.perf_counter()
  try:x=run_guarded(cmd,timeout_seconds=1800,job_memory_bytes=6442450944,minimum_free_bytes=2147483648);rec={'method':j['method'],'identity':j['source_identity'],'returncode':x.returncode,'wall_seconds':x.wall_seconds,'peak_memory_bytes':x.peak_job_memory_bytes,'stderr_tail':x.stderr[-3000:].decode(errors='replace'),'output_exists':out.exists()}
  except Exception as e:rec={'method':j['method'],'identity':j['source_identity'],'error_type':type(e).__name__,'error':str(e),'wall_seconds':time.perf_counter()-started,'output_exists':out.exists()};once(resroot/j['method']/f"{j['source_identity']}.json",canon(rec));raise
  once(resroot/j['method']/f"{j['source_identity']}.json",canon(rec))
  if x.returncode or not out.exists():raise RuntimeError(f"worker failed {j['method']}|{j['source_identity']}")
 jobs=plan['jobs']
 for i in range(0,len(jobs),2):
  with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:list(ex.map(one,jobs[i:i+2]))
 print(json.dumps(base.audit(pc,json.loads((ROOT/pc['outputs']['plan']).read_text())),indent=2))
if __name__=='__main__':main()
