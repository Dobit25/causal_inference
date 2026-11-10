"""Offline provenance and registered-gate tests; never open Oracle."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_descriptive_disposition_replays_without_scoring() -> None:
    process = subprocess.run([sys.executable,
                              str(ROOT / "scripts/freeze_p1_v4_validation_look160_descriptive_disposition.py"),
                              "--check"], capture_output=True, text=True, check=True, cwd=ROOT)
    result = json.loads(process.stdout)
    assert result["scientific_status"] == "DESCRIPTIVE_NOT_CERTIFIED"
    assert result["registered_scorer_decision"] == "CONTINUE_TO_REGISTERED_LOOK_200"
    assert result["validation_look200_authorized"] is False
    assert result["holdout_authorized"] is False
    assert result["primary"]["partial"]["high_contributing_scenes"] == 18


def test_historical_incident_remains_pinned() -> None:
    result = json.loads((ROOT / "data/manifests/p1_v4_validation_look160_descriptive_disposition_audit.json").read_text())
    assert result["parents"]["historical_incident_results"] == "9244D3DB27D0F5A49FE428C393AAE08DC1D8CA24B80EB7039F05F8A14B4606CD"
    assert result["supplemental80_is_validation"] is False
