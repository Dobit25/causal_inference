import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_protocol_freeze_is_fail_closed():
 a=json.loads((ROOT/"data/manifests/p1_v4_causalarena_tranche12_reference_scoring_protocol_audit.json").read_text())
 assert a["status"]=="PASS_PROTOCOL_FROZEN_REFERENCE_SCORING_LOCKED"
 assert a["reference_graph_decodes"]==0 and a["metric_rows_computed"]==0
 assert a["dry_run"]["registered_inputs"]==12
 assert a["dry_run"]["baseline_predictions_frozen"] is False
def test_execute_is_locked_and_dry_run_replays():
 scorer=ROOT/"scripts/score_p1_v4_causalarena_tranche12_reference.py"
 dry=subprocess.run([sys.executable,str(scorer),"dry-run"],cwd=ROOT,capture_output=True,text=True)
 execute=subprocess.run([sys.executable,str(scorer),"execute"],cwd=ROOT,capture_output=True,text=True)
 assert dry.returncode==0 and json.loads(dry.stdout)["reference_graph_decodes"]==0
 assert execute.returncode!=0 and "remains locked" in execute.stderr
