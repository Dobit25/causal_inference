from __future__ import annotations

import argparse, hashlib, json, os, sys, time
from pathlib import Path
from typing import Any
import yaml
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import validate_response_by_pair

DEFAULT=ROOT/"configs/p1_v3_runtime_cost_pilot_v4_cause_effect.yaml"
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def jsonl(p):
    p=Path(p); return [] if not p.exists() else [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
def pairs(row): return tuple(StablePair(x["pair_id"],x["A"],x["B"],x["node_A_id"],x["node_B_id"]) for x in row["pairs"])

def validate_frozen(config_path:Path):
    cfg=yaml.safe_load(config_path.read_text(encoding="utf-8")); a=cfg["artifacts"]
    audit=json.loads((ROOT/a["preflight_audit"]).read_text(encoding="utf-8")); inputs=jsonl(ROOT/a["input_manifest"])
    if audit["status"]!="PASS_OFFLINE" or len(inputs)!=108 or sha(ROOT/a["input_manifest"])!=audit["inputs"]["input_manifest_sha256"]:
        raise RuntimeError("frozen preflight drift")
    for row in inputs:
        if hashlib.sha256(row["prompt"].encode()).hexdigest().upper()!=row["prompt_sha256"]: raise RuntimeError("prompt drift")
        if any(f"X{i:03d}" in row["prompt"] for i in range(7)): raise RuntimeError("canonical ID leaked")
    return cfg,inputs

def require_auth(cfg,config_path):
    p=ROOT/cfg["artifacts"]["authorization"]
    r=json.loads(p.read_text(encoding="utf-8"))
    if r.get("explicit_user_authorization") is not True or r.get("authorized_logical_calls")!=108: raise RuntimeError("live authorization absent")
    if r["config_sha256"]!=sha(config_path) or r["preflight_audit_sha256"]!=sha(ROOT/cfg["artifacts"]["preflight_audit"]):
        raise RuntimeError("authorization hash drift")
    if any(r.get(k) is not False for k in ("boss_or_bootstrap_runs","successor_cohort_generation","final_holdout_access")):
        raise RuntimeError("authorization scope expansion")
    return r

def retryable(exc):
    status=getattr(exc,"status_code",None)
    return status==429 or (isinstance(status,int) and status>=500) or type(exc).__name__ in {"APIConnectionError","APITimeoutError"}

def classify(text,row):
    try:
        parsed=json.loads(text)
    except json.JSONDecodeError as exc:
        return {"response_valid":False,"response_error":f"JSONDecodeError: {exc}","pairs":[]}
    return validate_response_by_pair(parsed,pairs(row),row["story"])

def run(cfg,inputs):
    from openai import OpenAI
    load_dotenv(ROOT/".env",override=True); key=os.environ.get(cfg["semantic"]["credential_env"],"")
    if not key: raise RuntimeError("OPENAI_API_KEY is missing")
    client=OpenAI(api_key=key,timeout=cfg["retry"]["timeout_seconds"],max_retries=0)
    schema=json.loads((ROOT/cfg["semantic"]["response_schema"]).read_text(encoding="utf-8"))
    raw_path=ROOT/cfg["artifacts"]["raw_calls"];raw_path.parent.mkdir(parents=True,exist_ok=True)
    cache=jsonl(raw_path)
    if len({(r["call_id"],r["attempt"]) for r in cache})!=len(cache): raise RuntimeError("duplicate raw cache key")
    by={};
    for r in cache: by.setdefault(r["call_id"],[]).append(r)
    rates=cfg["budget"]["official_rate_usd_per_million"]; spent=sum(float(r.get("accounted_cost_usd",0)) for r in cache)
    last=0.0; completed=0; clean=0
    for row in inputs:
        existing=sorted(by.get(row["call_id"],[]),key=lambda r:r["attempt"])
        finals=[r for r in existing if r["status"] in ("completed_valid","completed_pair_invalid","completed_schema_invalid")]
        if finals:
            completed+=1;clean+=int(finals[-1]["status"]=="completed_valid");continue
        attempt=len(existing)
        while True:
            if len(cache)>=cfg["retry"]["maximum_total_provider_attempts"]: raise RuntimeError("provider-attempt cap reached")
            reserve=cost_usd(input_tokens=len(row["prompt"].encode()),cached_input_tokens=0,output_tokens=cfg["semantic"]["max_output_tokens"],
                uncached_input_rate=rates["input"],cached_input_rate=rates["cached_input"],output_rate=rates["output"])
            if spent+reserve>cfg["budget"]["hard_cap_usd"]: raise RuntimeError("hard cost cap reserve exceeded")
            wait=cfg["retry"]["minimum_seconds_between_requests"]-(time.perf_counter()-last)
            if wait>0: time.sleep(wait)
            started=time.perf_counter();response=None
            try:
                response=client.responses.create(model=cfg["semantic"]["model_snapshot"],input=row["prompt"],
                    max_output_tokens=cfg["semantic"]["max_output_tokens"],temperature=0,reasoning={"effort":"none"},
                    text={"format":{"type":"json_schema","name":"semantic_whole_graph_response_v3","schema":schema,"strict":True}},
                    service_tier="default",store=False,metadata={"task":"P1_V3_CAUSE_EFFECT_PAIRED_DIAGNOSTIC","call_id":row["call_id"],"attempt":str(attempt)})
                last=time.perf_counter()
                if response.status!="completed" or response.model!=cfg["semantic"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model snapshot/output failure")
                result=classify(response.output_text,row);usage=response.usage;cached=int(usage.input_tokens_details.cached_tokens or 0)
                amount=cost_usd(input_tokens=int(usage.input_tokens),cached_input_tokens=cached,output_tokens=int(usage.output_tokens),
                    uncached_input_rate=rates["input"],cached_input_rate=rates["cached_input"],output_rate=rates["output"]);spent+=amount
                if not result["pairs"]: status="completed_schema_invalid"
                elif result["response_valid"]: status="completed_valid"
                else: status="completed_pair_invalid"
                record={"schema_version":"fourgraph.p1_v3_pilot_v4_raw_call.v1","call_id":row["call_id"],"attempt":attempt,
                    "status":status,"response_valid":result["response_valid"],"response_error":result["response_error"],
                    "valid_pair_count":sum(p.get("pair_valid") is True for p in result["pairs"]),"invalid_pair_count":sum(p.get("pair_valid") is False for p in result["pairs"]),
                    "retryable":False,"model_snapshot":response.model,"request_id":getattr(response,"_request_id",None),
                    "input_tokens":usage.input_tokens,"cached_input_tokens":cached,"output_tokens":usage.output_tokens,
                    "reasoning_tokens":int(usage.output_tokens_details.reasoning_tokens or 0),"latency_ms":round((time.perf_counter()-started)*1000),
                    "raw_text":response.output_text,"accounted_cost_usd":amount}
                with raw_path.open("a",encoding="utf-8",newline="\n") as h:h.write(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
                cache.append(record);by.setdefault(row["call_id"],[]).append(record);completed+=1;clean+=int(status=="completed_valid");break
            except Exception as exc:
                last=time.perf_counter();can=response is None and retryable(exc)
                record={"schema_version":"fourgraph.p1_v3_pilot_v4_raw_call.v1","call_id":row["call_id"],"attempt":attempt,
                        "status":"provider_error","retryable":can,"error_type":type(exc).__name__,"error_message":str(exc)[:500],
                        "latency_ms":round((time.perf_counter()-started)*1000),"accounted_cost_usd":0.0}
                with raw_path.open("a",encoding="utf-8",newline="\n") as h:h.write(json.dumps(record,sort_keys=True,separators=(",",":"))+"\n")
                cache.append(record);by.setdefault(row["call_id"],[]).append(record)
                if not can or attempt>=cfg["retry"]["maximum_transport_retries_per_call"]: raise
                attempt+=1;time.sleep(cfg["retry"]["transport_backoff_seconds"][attempt-1])
    return {"logical_inputs":len(inputs),"completed":completed,"fully_clean_responses":clean,"responses_with_pair_invalidity":completed-clean,
            "provider_attempt_records":len(cache),"accounted_cost_usd":spent}

def main():
    p=argparse.ArgumentParser();p.add_argument("--config",type=Path,default=DEFAULT);p.add_argument("--execute",action="store_true");p.add_argument("--check",action="store_true");args=p.parse_args()
    cp=args.config if args.config.is_absolute() else ROOT/args.config;cfg,inputs=validate_frozen(cp);raw=ROOT/cfg["artifacts"]["raw_calls"]
    if not args.execute:
        print(json.dumps({"mode":"check" if args.check else "preflight","logical_inputs":len(inputs),"cached_final_responses":sum(r.get("status","").startswith("completed_") for r in jsonl(raw)),"api_calls":0},indent=2));return 0
    require_auth(cfg,cp);print(json.dumps(run(cfg,inputs),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
