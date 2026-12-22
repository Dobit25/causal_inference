from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ACTUAL_SCORER = ROOT / "scripts/score_p1_v4_validation_look160_oracle.py"
EXECUTION_CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_execution_v4.yaml"
RESULTS = ROOT / "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_results_v2.json"
AUDIT = ROOT / "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_audit_v2.json"
V1_RESULTS = ROOT / "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_results.json"
AMENDMENT = ROOT / "data/manifests/p1_v4_validation_look160_post_suppression_validity_amendment.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_validation_look160_official_v2_oracle_metrics_replay() -> None:
    subprocess.run(
        [sys.executable, str(ACTUAL_SCORER), "--config", str(EXECUTION_CONFIG), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    assert result["status"] == "CONTINUE_TO_REGISTERED_LOOK_200"
    assert audit["status"] == "PASS_ORACLE_SCORING"
    assert audit["oracle_scenes_accessed"] == 160
    assert audit["oracle_commitments_verified"] == 160
    assert audit["semantic_api_calls"] == 0
    assert audit["statistical_reruns"] == 0
    assert audit["meek_closure"] == 0
    assert audit["holdout_access"] == 0
    assert amendment["status"] == "PASS_SCORER_CONTRACT_ALIGNMENT"
    assert sha256(V1_RESULTS) == amendment["parents"]["v1_results"]["sha256"]

    boss = result["conditions"]["Constrained-BOSS"]
    assert boss["variants"]["full"]["end_to_end_overlay"]["correct"] == 854
    assert boss["variants"]["full"]["end_to_end_overlay"]["published"] == 854
    assert boss["variants"]["partial"]["end_to_end_overlay"]["correct"] == 274
    assert boss["variants"]["partial"]["end_to_end_overlay"]["published"] == 274
    assert boss["variants"]["full"]["graph_validity"]["valid_after_fail_closed"] == 160
    assert boss["variants"]["partial"]["graph_validity"]["valid_after_fail_closed"] == 160
    assert boss["variants"]["full"]["High_guardrail"]["pass"] is False
    assert boss["variants"]["partial"]["High_guardrail"]["pass"] is False
    assert boss["ambiguous_abstention_diagnostic"]["pass"] is True
    assert result["futility"]["full"]["futile"] is False
    assert result["futility"]["partial"]["futile"] is False
