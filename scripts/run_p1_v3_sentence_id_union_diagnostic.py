"""Live/resumable runner for the exact authorized 108 sentence-ID calls."""

from __future__ import annotations

import argparse,hashlib,json,os,sys,time
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import validate_response_by_pair

CONFIG=ROOT/"configs/p1_v3_sentence_id_union_diagnostic.yaml"
FINAL_STATUSES={"completed_valid","completed_pair_invalid","completed_schema_invalid"}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()
def rows(path):
    path=Path(path);return [] if not path.exists() else [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]
def pairs(row):return tuple(StablePair(x["pair_id"],x["A"],x["B"],x["node_A_id"],x["node_B_id"]) for x in row["pairs"])
def append(path,row):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8",newline="\n") as handle:handle.write(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")

def load_frozen():
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));out=cfg["outputs"]
    inputs=rows(ROOT/out["input_manifest"]);pre=json.loads((ROOT/out["preflight_audit"]).read_text(encoding="utf-8"));auth=json.loads((ROOT/out["authorization"]).read_text(encoding="utf-8"))
    if len(inputs)!=108 or pre["status"]!="PASS_OFFLINE_PREFLIGHT" or auth["explicit_user_authorization"] is not True:raise RuntimeError("preflight/authorization absent")
    if pre["hashes"]["config"]!=sha(CONFIG) or pre["hashes"]["runner"]!=sha(Path(__file__)):raise RuntimeError("config/runner drift")
    if auth["input_manifest_sha256"]!=sha(ROOT/out["input_manifest"]) or auth["preflight_audit_sha256"]!=sha(ROOT/out["preflight_audit"]):raise RuntimeError("authorization hash drift")
    if auth["authorized_logical_calls"]!=108 or auth["boss_or_bootstrap_runs"] or auth["cohort_or_holdout_access"]:raise RuntimeError("authorization scope mismatch")
    for row in inputs:
        if hashlib.sha256(row["prompt"].encode()).hexdigest().upper()!=row["prompt_sha256"]:raise RuntimeError("prompt drift")
    return cfg,inputs

def retryable(exc):
    status=getattr(exc,"status_code",None)
    return status==429 or (isinstance(status,int) and status>=500) or type(exc).__name__ in {"APIConnectionError","APITimeoutError"}

def execute(cfg,inputs,call_limit=None):
    from openai import OpenAI
    load_dotenv(ROOT/".env",override=True);key=os.environ.get(cfg["model"]["credential_env"],"")
    if not key:raise RuntimeError("OPENAI_API_KEY missing")
    client=OpenAI(api_key=key,timeout=cfg["model"]["timeout_seconds"],max_retries=0)
    schema=json.loads((ROOT/cfg["contract"]["response_schema"]).read_text(encoding="utf-8"))
    raw_path=ROOT/cfg["outputs"]["raw_calls"];cache=rows(raw_path)
    if len({(r["call_id"],r["attempt"]) for r in cache})!=len(cache):raise RuntimeError("duplicate raw cache key")
    by={}
    for row in cache:by.setdefault(row["call_id"],[]).append(row)
    rates=cfg["execution"]["rates_usd_per_million"];spent=sum(float(r.get("accounted_cost_usd",0)) for r in cache);new_calls=0;last=0.0
    for item in inputs:
        existing=sorted(by.get(item["call_id"],[]),key=lambda row:row["attempt"])
        if any(row["status"] in FINAL_STATUSES for row in existing):continue
        if call_limit is not None and new_calls>=call_limit:break
        attempt=len(existing)
        while True:
            if len(cache)>=cfg["execution"]["provider_attempt_ceiling"]:raise RuntimeError("provider attempt ceiling reached")
            reserve=cost_usd(input_tokens=len(item["prompt"].encode()),cached_input_tokens=0,output_tokens=cfg["model"]["max_output_tokens"],
               uncached_input_rate=rates["input"],cached_input_rate=rates["cached_input"],output_rate=rates["output"])
            if spent+reserve>cfg["execution"]["hard_cost_cap_usd"]:raise RuntimeError("hard cost cap reserve exceeded")
            wait=cfg["execution"]["minimum_seconds_between_requests"]-(time.perf_counter()-last)
            if wait>0:time.sleep(wait)
            started=time.perf_counter();response=None
            try:
                response=client.responses.create(model=cfg["model"]["model_snapshot"],input=item["prompt"],max_output_tokens=cfg["model"]["max_output_tokens"],
                    temperature=0,reasoning={"effort":"none"},service_tier="default",store=False,
                    text={"format":{"type":"json_schema","name":"semantic_sentence_id_response_v1","schema":schema,"strict":True}},
                    metadata={"task":cfg["task"],"call_id":item["call_id"],"attempt":str(attempt)})
                last=time.perf_counter()
                if response.status!="completed" or response.model!=cfg["model"]["model_snapshot"] or not response.output_text:raise RuntimeError("provider completion/model/output failure")
                try:parsed=json.loads(response.output_text);validation=validate_response_by_pair(parsed,pairs(item),item["story"])
                except json.JSONDecodeError:parsed=None;validation={"response_valid":False,"pairs":[]}
                usage=response.usage;cached=int(usage.input_tokens_details.cached_tokens or 0)
                amount=cost_usd(input_tokens=int(usage.input_tokens),cached_input_tokens=cached,output_tokens=int(usage.output_tokens),uncached_input_rate=rates["input"],cached_input_rate=rates["cached_input"],output_rate=rates["output"]);spent+=amount
                status="completed_schema_invalid" if not validation["pairs"] else "completed_valid" if validation["response_valid"] else "completed_pair_invalid"
                record={"schema_version":"fourgraph.p1_v3_sentence_id_raw_call.v1","call_id":item["call_id"],"attempt":attempt,"status":status,
                  "response_valid":validation["response_valid"],"valid_pair_count":sum(p.get("pair_valid") is True for p in validation["pairs"]),
                  "invalid_pair_count":sum(p.get("pair_valid") is False for p in validation["pairs"]),"model_snapshot":response.model,
                  "request_id":getattr(response,"_request_id",None),"input_tokens":int(usage.input_tokens),"cached_input_tokens":cached,
                  "output_tokens":int(usage.output_tokens),"reasoning_tokens":int(usage.output_tokens_details.reasoning_tokens or 0),
                  "latency_ms":round((time.perf_counter()-started)*1000),"accounted_cost_usd":amount,"raw_text":response.output_text}
                append(raw_path,record);cache.append(record);by.setdefault(item["call_id"],[]).append(record);new_calls+=1;break
            except Exception as exc:
                last=time.perf_counter();can=response is None and retryable(exc) and attempt<cfg["execution"]["transport_retries_per_call"]
                record={"schema_version":"fourgraph.p1_v3_sentence_id_raw_call.v1","call_id":item["call_id"],"attempt":attempt,"status":"provider_error","retryable":can,
                        "error_type":type(exc).__name__,"error_message":str(exc)[:500],"latency_ms":round((time.perf_counter()-started)*1000),"accounted_cost_usd":0.0}
                append(raw_path,record);cache.append(record);by.setdefault(item["call_id"],[]).append(record)
                if not can:raise
                attempt+=1;time.sleep(3.34*attempt)
    finals={row["call_id"]:row for row in cache if row["status"] in FINAL_STATUSES}
    return {"logical_inputs":108,"completed":len(finals),"new_logical_calls":new_calls,"fully_valid_responses":sum(r["status"]=="completed_valid" for r in finals.values()),
            "provider_attempts":len(cache),"accounted_cost_usd":sum(float(r.get("accounted_cost_usd",0)) for r in cache),"ready_to_score":len(finals)==108}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--execute",action="store_true");parser.add_argument("--check",action="store_true");parser.add_argument("--call-limit",type=int);args=parser.parse_args();cfg,inputs=load_frozen()
    if args.execute:print(json.dumps(execute(cfg,inputs,args.call_limit),indent=2));return 0
    raw=rows(ROOT/cfg["outputs"]["raw_calls"]);print(json.dumps({"mode":"check" if args.check else "preflight","logical_inputs":108,"cached_final_responses":sum(r["status"] in FINAL_STATUSES for r in raw),"api_calls":0},indent=2));return 0

if __name__=="__main__":raise SystemExit(main())
