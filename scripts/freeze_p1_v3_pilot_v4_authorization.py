from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"configs/p1_v3_runtime_cost_pilot_v4_cause_effect.yaml"
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");args=p.parse_args()
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8")); a=cfg["artifacts"]
    record={"schema_version":"fourgraph.p1_v3_pilot_v4_live_authorization.v1","task":"P1_V3_CAUSE_EFFECT_PAIRED_DIAGNOSTIC_LIVE_AUTHORIZATION",
            "explicit_user_authorization":True,"authorized_logical_calls":108,"maximum_provider_attempts":120,
            "hard_cap_usd":1.5,"config_sha256":sha(CONFIG),"preflight_audit_sha256":sha(ROOT/a["preflight_audit"]),
            "input_manifest_sha256":sha(ROOT/a["input_manifest"]),"offline_conformance_sha256":sha(ROOT/cfg["parent"]["offline_conformance_audit"]),
            "only_scientific_change":"cause_effect_output_contract_and_abstention_taxonomy",
            "boss_or_bootstrap_runs":False,"successor_cohort_generation":False,"final_holdout_access":False}
    body=(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
    path=ROOT/a["authorization"]
    if args.check:
        if not path.is_file() or path.read_bytes()!=body: raise SystemExit("authorization artifact drift")
        print("v4 authorization reproduces byte-for-byte; no API call made")
    else: path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body);print(json.dumps(record,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
