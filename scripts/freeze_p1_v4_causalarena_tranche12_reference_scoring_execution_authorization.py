#!/usr/bin/env python3
import hashlib,json
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/"configs/p1_v4_causalarena_tranche12_reference_scoring_execution.yaml";SCORER=ROOT/"scripts/score_p1_v4_causalarena_tranche12_reference_authorized.py"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write(p,v):
 b=(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode();p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"drift {p}")
 if not p.exists():p.write_bytes(b)
cfg=yaml.safe_load(CFG.read_text());refs=[json.loads(x)for x in(ROOT/cfg["parents"]["reference_identities"]).read_text().splitlines()if x.strip()];base=json.loads((ROOT/cfg["parents"]["effective_baseline_audit"]).read_text());internal=json.loads((ROOT/cfg["parents"]["internal_execution_audit"]).read_text())
checks={"exact_12":len(refs)==12 and len({r['source_identity']for r in refs})==12,"internal_complete":internal["status"]=="PASS_COMPLETE_2472_OF_2472","baselines_complete":base["status"]=="PASS_48_EFFECTIVE_PREDICTIONS_FROZEN","all_conditions":len(cfg["rules"]["conditions"])==12,"v2_output_absent":not(ROOT/cfg["outputs"]["metric_dataset"]).exists(),"incident_preserved":(ROOT/cfg["parents"]["incident_results"]).exists()and(ROOT/cfg["parents"]["incident_audit"]).exists()}
if not all(checks.values()):raise RuntimeError(checks)
auth={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_reference_scoring_execution_authorization.v2","status":"PASS_EXPLICIT_REFERENCE_SCORING_REPLAY_AUTHORIZED","explicit_user_authorization":True,"checks":checks,"config_sha256":sha(CFG),"scorer_sha256":sha(SCORER),"effective_baseline_audit_sha256":sha(ROOT/cfg["parents"]["effective_baseline_audit"]),"internal_audit_sha256":sha(ROOT/cfg["parents"]["internal_execution_audit"]),"reference_identity_sha256":sha(ROOT/cfg["parents"]["reference_identities"]),"incident_results_sha256":sha(ROOT/cfg["parents"]["incident_results"]),"authorized_reference_replay_decodes":12,"authorized_metric_rows":144};write(ROOT/cfg["outputs"]["authorization"],auth);audit={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_reference_scoring_execution_authorization_audit.v2","status":"PASS_REPLAY_AUTHORIZATION_FROZEN","checks":checks,"authorization_sha256":sha(ROOT/cfg["outputs"]["authorization"]),"reference_graph_decodes_new_information":0};write(ROOT/cfg["outputs"]["authorization_audit"],audit);print(json.dumps(audit))
