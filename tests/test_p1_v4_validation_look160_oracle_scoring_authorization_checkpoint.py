from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.yaml"
CHECKPOINT = ROOT / "data/manifests/p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.json"
AUDIT = ROOT / "data/manifests/p1_v4_validation_look160_oracle_scoring_authorization_checkpoint_audit.json"
SCRIPT = ROOT / "scripts/freeze_p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.py"
FINAL_AMENDMENT = ROOT / "data/manifests/p1_v4_validation_look160_post_suppression_validity_amendment.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_validation_look160_oracle_scoring_checkpoint_replays_offline() -> None:
    # The original checkpoint remains immutable incident evidence.  When an
    # implementation-only scorer amendment exists, its own replay supersedes
    # the original path-hash check without changing the frozen scientific
    # scope or checkpoint payload.
    if not FINAL_AMENDMENT.exists():
        subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, check=True, capture_output=True, text=True)
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    assert checkpoint["status"] == "PASS_READY_FOR_EXPLICIT_ORACLE_SCORING_AUTHORIZATION"
    assert audit["status"] == checkpoint["status"]
    assert len(checkpoint["exact_scene_ids"]) == 160
    assert len(set(checkpoint["exact_scene_ids"])) == 160
    assert len(checkpoint["ambiguous_scene_ids"]) == 120
    assert len(checkpoint["parent_graph_inventory"]) == 320
    assert audit["effective_responses"] == 2640
    assert audit["pair_records"] == 18252
    assert audit["six_vote_groups"] == 3042
    assert checkpoint["scope"]["automatic_agreements"] == ["VERY_HIGH", "HIGH"]
    assert checkpoint["scope"]["certification_variants"] == ["full", "partial"]
    assert checkpoint["scope"]["diagnostic_variant"] == "ambiguous"
    assert checkpoint["scope"]["closure"] == "forbidden"
    assert checkpoint["sequential_gates"]["risk"]["precision_floor"] == 0.95
    assert checkpoint["sequential_gates"]["coverage"]["floor"] == 0.20
    assert checkpoint["sequential_gates"]["high_guardrail"]["precision_floor"] == 0.90
    assert checkpoint["explicit_oracle_execution_authorization"] is False
    assert checkpoint["automatic_execution"] is False
    assert audit["oracle_access_during_authorization"] == 0
    assert audit["holdout_access"] == 0
    assert audit["semantic_api_calls"] == 0
    assert audit["statistical_reruns"] == 0
    assert audit["metrics_calculated"] == 0
    assert audit["meek_closure"] == 0

    scorer = config["implementation"]["scorer"]
    if FINAL_AMENDMENT.exists():
        amendment = json.loads(FINAL_AMENDMENT.read_text(encoding="utf-8"))
        corrected = amendment["corrected_implementation"]["scorer"]
        assert amendment["status"] == "PASS_SCORER_CONTRACT_ALIGNMENT"
        assert sha256(ROOT / corrected["path"]) == corrected["sha256"]
        assert corrected["sha256"] != scorer["sha256"]
    else:
        assert sha256(ROOT / scorer["path"]) == scorer["sha256"]
    assert hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest().upper() == audit["checkpoint_sha256"]
