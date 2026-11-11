#!/usr/bin/env python3
"""Freeze exact identities, rules, and scorer without decoding reference graphs."""

import hashlib,json,subprocess,sys
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/"configs/p1_v4_causalarena_tranche12_reference_scoring_protocol.yaml"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write_once(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"artifact drift: {p}")
 if not p.exists():p.write_bytes(b)
def main():
 cfg=yaml.safe_load(CFG.read_text(encoding="utf-8"));exact=ROOT/cfg["inputs"]["exact_inputs"];execution=ROOT/cfg["inputs"]["final_execution_audit"];base=ROOT/cfg["baselines"]["environment_audit"]
 rows=[json.loads(x)for x in exact.read_text(encoding="utf-8").splitlines()if x.strip()]
 refs=[]
 for row in rows:
  refs.append({"source_identity":row["source_identity"],"scm_id":row["scm_id"],"repeat":row["repeat"],"container_path":row["local_source_path"],"container_sha256":row["source_sha256"],"reference_member":"g","node_identity_member":"node_ids","exported_nodes":row["exported_nodes"],"canonical_node_order_sha256":row["observed_node_order_sha256"],"mapping_rule":"node_ids[index]_to_X{index:03d}","reference_decoded_at_freeze":False})
 if len(refs)!=12 or len({r["source_identity"]for r in refs})!=12:raise SystemExit("not exact 12")
 ref_path=ROOT/cfg["outputs"]["reference_identity_manifest"];write_once(ref_path,b"".join(canonical(r)for r in refs))
 final=json.loads(execution.read_text());baseline=json.loads(base.read_text())
 checks={"exact_12":len(refs)==12,"execution_complete":final["status"]=="PASS_COMPLETE_2472_OF_2472","all_predictions_frozen":final["graph_status_counts"]=={"VALID":2472},"baseline_environments_ready":baseline["status"]=="PASS","baseline_predictions_pending":cfg["baselines"]["rerun_outputs_status"]=="PENDING_SEPARATE_EXECUTION_AND_FREEZE","reference_locked":not cfg["boundary"]["reference_scoring_authorized"],"no_reference_decode":cfg["boundary"]["reference_graph_decodes"]==0,"no_metrics":cfg["boundary"]["metric_rows_computed"]==0,"no_new_fits":cfg["boundary"]["statistical_fits"]==0 and cfg["boundary"]["baseline_fits"]==0,"no_api_or_oracle":cfg["boundary"]["semantic_api_calls"]==0 and cfg["boundary"]["p1v4_oracle_holdout_access"]==0}
 if not all(checks.values()):raise SystemExit(checks)
 result=subprocess.run([sys.executable,str(ROOT/"scripts/score_p1_v4_causalarena_tranche12_reference.py"),"dry-run"],cwd=ROOT,capture_output=True,text=True,check=True)
 dry=json.loads(result.stdout)
 audit={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_reference_scoring_protocol_audit.v1","status":"PASS_PROTOCOL_FROZEN_REFERENCE_SCORING_LOCKED","checks":checks,"hashes":{"config":sha(CFG),"exact_inputs":sha(exact),"reference_identities":sha(ref_path),"execution_audit":sha(execution),"baseline_environment_audit":sha(base),"scorer":sha(ROOT/"scripts/score_p1_v4_causalarena_tranche12_reference.py")},"dry_run":dry,"reference_graph_decodes":0,"metric_rows_computed":0,"next_gate":"FREEZE_MATCHED_BASELINE_PREDICTIONS_THEN_SEPARATE_REFERENCE_SCORING_AUTHORIZATION"}
 audit_path=ROOT/cfg["outputs"]["protocol_audit"];write_once(audit_path,canonical(audit))
 report=f"""# P1V4 CausalArena tranche-12 reference-scoring protocol freeze

Status: **PASS — protocol frozen; reference scoring remains locked**.

- Exact inputs/reference containers: **12/12**, mapped by frozen node order.
- Frozen framework conditions: **8**.
- Reference member `g` decoded: **0**; metric rows computed: **0**.
- Primary metrics: skeleton precision/recall/F1 and graph validity.
- Explicit-direction precision/recall/F1 are reported separately; undirected CPDAG edges are not treated as direction claims.
- SHD after deterministic consistent-DAG extension is sensitivity-only.
- Pooled and equal-weight file-macro results use a registered 10,000-replicate paired file-cluster bootstrap CI.
- External PC, DAGMA, FoundCause and TabCausal must be rerun and prediction-frozen on these same 12 inputs before reference access. Published aggregate scores cannot be substituted.
- No tuning, condition selection, API calls, new fits, P1V4 Oracle or holdout access occurred.

Next gate: freeze matched-baseline predictions, then create a separate authorization to decode exactly these 12 reference graphs and score offline.
"""
 write_once(ROOT/cfg["outputs"]["report"],report.encode())
if __name__=="__main__":main()
