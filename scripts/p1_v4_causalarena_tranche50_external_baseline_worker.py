import argparse,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import p1_v4_causalarena_tranche12_baseline_worker as frozen
def predictor(method):
 if method=='FoundCause':
  src=ROOT/'data/raw/benchmark_portfolio/causalarena/baselines/source/foundcause';sys.path.insert(0,str(src));from predict import load_model;import torch;return(load_model(str(ROOT/'data/raw/benchmark_portfolio/causalarena/baselines/checkpoints/foundcause/checkpoint.pt'),torch.device('cpu')),torch)
 if method=='TabCausal':
  src=ROOT/'data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal';sys.path.insert(0,str(src));from tabcausal.inference import TabCausalPredictor;return TabCausalPredictor(src/'checkpoints/tabcausal-base.pt',device='cpu')
def main():
 p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--identity',required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();x,nodes=frozen.load(a.input);start=time.perf_counter()
 try:
  pred=predictor(a.method)
  if a.method=='TabCausal':
   two=np.stack((x,np.zeros_like(x)),axis=-1)[None,...];raw=pred.predict_proba(two)[0];adj=(raw>=.5).astype(int)
  else:raw,adj=frozen.predict_one(a.method,x,nodes,pred)
  frozen.write(a.output,a.method,a.identity,nodes,adj,raw,time.perf_counter()-start,frozen.sha(a.input))
 except Exception as e:frozen.fail(a.output,a.method,a.identity,time.perf_counter()-start,frozen.sha(a.input),e)
if __name__=='__main__':main()

