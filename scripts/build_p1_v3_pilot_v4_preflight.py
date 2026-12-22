from __future__ import annotations

import argparse, hashlib, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import render_cause_effect_prompt

CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v4_cause_effect.yaml"

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()
def chash(value): return hashlib.sha256(canonical_json_bytes(value)).hexdigest().upper()
def rows(path): return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x]
def payload(values): return b"".join(canonical_json_bytes(v)+b"\n" for v in values)

def build():
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8")); a=cfg["artifacts"]
    conformance=ROOT/cfg["parent"]["offline_conformance_audit"]
    if json.loads(conformance.read_text(encoding="utf-8"))["status"] != "PASS": raise RuntimeError("offline conformance not passed")
    base_path=ROOT/cfg["parent"]["baseline_inputs"]; base=rows(base_path)
    schema_hash=sha(ROOT/cfg["semantic"]["response_schema"])
    decoding={k:cfg["semantic"][k] for k in ("model_snapshot","reasoning_effort","temperature","service_tier","store","max_output_tokens")}
    decoding_hash=chash(decoding); out=[]
    for old in base:
        pairs=tuple(StablePair(p["pair_id"],p["A"],p["B"],p["node_A_id"],p["node_B_id"]) for p in old["pairs"])
        prompt=render_cause_effect_prompt(prompt_id=old["prompt_variant"],story=old["story"],pairs=pairs)
        call_id=old["call_id"].rsplit(":",1)[0]+":v4"
        record={k:old[k] for k in ("pilot_id","scene_id","story_variant","prompt_variant","story","story_sha256","pairs","requested_pairs_sha256","node_count")}
        record.update({"schema_version":"fourgraph.p1_v3_pilot_v4_input.v1","call_id":call_id,"baseline_call_id":old["call_id"],
                       "prompt":prompt,"prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest().upper()})
        identity={"model_snapshot":cfg["semantic"]["model_snapshot"],"prompt_variant":record["prompt_variant"],
                  "prompt_sha256":record["prompt_sha256"],"story_sha256":record["story_sha256"],
                  "requested_pairs_sha256":record["requested_pairs_sha256"],"response_schema_sha256":schema_hash,
                  "decoding_sha256":decoding_hash}
        record["cache_identity_sha256"]=chash(identity); out.append(record)
    if len(out)!=108 or len({r["call_id"] for r in out})!=108: raise RuntimeError("input cardinality/identity failure")
    body=payload(out)
    deps=[]
    for rel in (cfg["parent"]["baseline_inputs"],cfg["parent"]["baseline_scores"],cfg["parent"]["baseline_rescore_audit"],
                cfg["parent"]["offline_conformance_audit"],cfg["semantic"]["prompt"],cfg["semantic"]["response_schema"],
                "src/fourgraph/semantic_pair_contract_v3.py","src/fourgraph/semantic_pair_contract_v3_reference.py"):
        deps.append({"path":rel,"sha256":sha(ROOT/rel)})
    audit={"schema_version":"fourgraph.p1_v3_pilot_v4_preflight_audit.v1","task":cfg["task"],"status":"PASS_OFFLINE",
           "inputs":{"logical_calls":108,"story_variants":{"full":36,"partial":36,"ambiguous":36},"prompts_per_story":6,
                     "same_scene_story_pairs_query_as_baseline":True,"input_manifest_sha256":hashlib.sha256(body).hexdigest().upper()},
           "frozen":{"model_snapshot":cfg["semantic"]["model_snapshot"],"schema_sha256":schema_hash,"decoding_sha256":decoding_hash},
           "dependencies":deps,"evidence_boundary":{"api_or_model_calls":0,"boss_or_bootstrap_runs":0,
           "successor_scenes_generated":0,"final_holdout_accessed":False},"live_execution_authorized":False}
    return {ROOT/a["input_manifest"]:body,ROOT/a["preflight_audit"]:canonical_json_bytes(audit)+b"\n"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");args=p.parse_args(); gen=build()
    if args.check:
        for path,body in gen.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("v4 preflight reproduces byte-for-byte; API calls=0")
    else:
        for path,body in gen.items(): path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
        print(json.dumps(json.loads(gen[next(p for p in gen if p.name.endswith('audit.json'))]),indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
