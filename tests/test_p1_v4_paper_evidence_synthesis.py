import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/freeze_p1_v4_paper_evidence_synthesis.py"


def test_evidence_synthesis_replays_and_keeps_data_locked():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    path = ROOT / "data/manifests/p1_v4_paper_evidence_snapshot.json"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    audit = json.loads((ROOT / "data/manifests/p1_v4_paper_evidence_synthesis_manuscript_plan_audit.json").read_text())
    assert before == after
    assert audit["status"] == "PASS_MANUSCRIPT_PLAN_FROZEN"
    assert audit["new_metrics"] == audit["new_fits"] == audit["semantic_api_calls"] == 0
    assert audit["oracle_access"] == audit["p1v4_holdout_access"] == 0
    assert audit["full250_authorized"] is False


def test_snapshot_preserves_scientific_dispositions():
    snapshot = json.loads((ROOT / "data/manifests/p1_v4_paper_evidence_snapshot.json").read_text())
    controlled = snapshot["controlled_validation"]
    assert controlled["scope"] == "independent_validation_look160_descriptive_not_certified"
    assert controlled["primary_full"]["correct"] == controlled["primary_full"]["published"] == 889
    assert controlled["primary_partial"]["correct"] == controlled["primary_partial"]["published"] == 513
    assert controlled["certification_status"].startswith("NOT_CERTIFIED")
    assert snapshot["external_benchmark"]["scenarios"] == 50
    assert snapshot["external_benchmark"]["semantic_stage_evaluated"] is False
    assert snapshot["scientific_disposition"]["p1v4_holdout"] == "sealed_not_opened"
