"""Freeze/check the Oracle-free scorer-correction amendment."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import score_p1_v4_validation_look160_overlay_corrected as successor  # noqa: E402

OUTPUT = ROOT / "data/manifests/p1_v4_validation_look160_overlay_scorer_correction_audit.json"
TESTS = [
    "tests/test_p1_v4_validation_look160_overlay_scorer_correction.py",
    "tests/test_p1_v4_evidence_annotated_partial_contract.py",
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def audit() -> dict:
    # Deliberately make any accidental Oracle reconstruction fail in preflight.
    with patch.object(successor.historical, "reconstruct_oracles", side_effect=RuntimeError("Oracle access in offline freeze")):
        cfg, old, scenes, parents, pools, groups = successor.load_frozen()
    if set(cfg["outputs"].values()) & set(old["outputs"].values()):
        raise RuntimeError("corrected outputs collide with historical outputs")
    if any((ROOT / path).exists() for path in cfg["outputs"].values()):
        raise RuntimeError("corrected Oracle outputs already exist before authorization")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    test = subprocess.run([sys.executable, "-m", "pytest", "-q", *TESTS], cwd=ROOT, env=env, capture_output=True, text=True, check=False)
    if test.returncode:
        raise RuntimeError("offline conformance failed: " + test.stdout + test.stderr)
    expected = cfg["cohort"]
    if (len(scenes), len(parents), len(pools), len(groups)) != (expected["exact_scene_count"], expected["exact_parent_graphs"], expected["exact_scene_count"], expected["exact_six_vote_groups"]):
        raise RuntimeError("cohort cardinality drift")
    return {
        "schema_version": "fourgraph.p1_v4_validation_look160_overlay_scorer_correction_audit.v1",
        "status": "PASS_OFFLINE_FROZEN_AWAITING_SEPARATE_ORACLE_AUTHORIZATION",
        "task": cfg["task"],
        "config_sha256": digest(successor.CONFIG),
        "scorer_sha256": digest(Path(successor.__file__)),
        "freeze_script_sha256": digest(Path(__file__)),
        "fixture_test_sha256": {name: digest(ROOT / name) for name in TESTS},
        "conformance": {"pytest_pass": True, "test_files": len(TESTS), "preflight_scene_ids": len(scenes), "parent_cpdag_hashes_verified": len(parents), "semantic_pools": len(pools), "six_vote_groups": len(groups), "expected_edge_records": expected["exact_metric_edge_records"], "expected_outputs": 880},
        "historical_results_sha256": cfg["pinned_artifacts"]["historical_validation_results"]["sha256"],
        "oracle_replay_authorized": False,
        "boundary": {"new_oracle_access": 0, "semantic_api_calls": 0, "statistical_fits": 0, "new_scenes": 0, "holdout_access": 0, "historical_metrics_overwritten": False},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["execute", "check"])
    args = parser.parse_args()
    payload = successor.canonical(audit())
    if args.mode == "execute":
        if OUTPUT.exists():
            raise RuntimeError("freeze audit exists; use check, do not overwrite")
        OUTPUT.write_bytes(payload)
    elif OUTPUT.read_bytes() != payload:
        raise RuntimeError("freeze audit replay differs byte-for-byte")
    result = json.loads(payload)
    print(json.dumps({"status": result["status"], "audit_sha256": digest(OUTPUT), "oracle_access": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
