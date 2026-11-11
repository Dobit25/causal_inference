"""Offline tranche runner and baseline pin conformance; zero statistical fits."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import run_p1_v4_causalarena_tranche12 as tranche  # noqa: E402


def config() -> dict:
    return tranche.load_config()


def test_exact_2472_plan_and_byte_replay() -> None:
    cfg = config()
    plan = json.loads((ROOT / cfg["outputs"]["plan"]).read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["readiness_audit"]).read_text(encoding="utf-8"))
    assert tranche.file_sha(ROOT / cfg["outputs"]["plan"]) == "B42F4E921279A0AACA1B0DBBB1AD66CC52B5435D9CF4E401032144982A0C7872"
    assert len(plan["jobs"]) == len({job["run_id"] for job in plan["jobs"]}) == 2472
    assert plan["jobs_by_algorithm"] == {"Single-BOSS": 12, "Bootstrap-BOSS": 2400,
                                          "PC": 12, "MMPC": 12, "FGES": 12,
                                          "Constrained-BOSS": 12, "Constrained-FGES": 12}
    assert len({job["source_identity"] for job in plan["jobs"]}) == 12
    assert Counter(job["repeat"] for job in plan["jobs"] if job["algorithm"] == "Single-BOSS") == {1: 3, 2: 3, 3: 3, 4: 3}
    assert all("obs_only_repeats_001_004" in job["local_source_path"] for job in plan["jobs"])
    assert audit["actual_statistical_fits"] == audit["reference_graph_reads"] == audit["semantic_api_calls"] == 0
    assert audit["baseline_version_targets_pinned"] is True
    assert audit["baseline_runtime_and_checkpoint_artifacts_ready"] is False


def test_successor_live_authorization_matches_frozen_readiness() -> None:
    cfg = config()
    authorization = ROOT / cfg["outputs"]["live_authorization"]
    assert authorization.is_file()
    grant = json.loads(authorization.read_text(encoding="utf-8"))
    assert grant["execution_started"] is False
    assert grant["maximum_planned_identities"] == 2472
    assert grant["plan_sha256"] == "B42F4E921279A0AACA1B0DBBB1AD66CC52B5435D9CF4E401032144982A0C7872"


def test_resource_and_execution_boundaries() -> None:
    cfg = config()
    resources = cfg["resources"]
    assert resources == {"platform": "windows_job_object_required", "concurrency": 1,
                         "worker_job_memory_mib": 6144,
                         "minimum_free_physical_memory_mib_before_each_fit": 2048,
                         "minimum_free_disk_mib_before_each_fit": 2048,
                         "worker_timeout_seconds": 600, "total_tranche_wall_seconds": 10800,
                         "no_automatic_retry": True}
    assert not any(cfg["boundary"].values())
    runtime = ROOT / cfg["outputs"]["runtime_root"]
    assert runtime.exists()  # retained fail-closed incident evidence
    assert len(list((runtime / "attempts").glob("*.json"))) == 1
    assert len(list((runtime / "errors").glob("*.json"))) == 1
    assert not (runtime / "normalized").exists()


def test_baseline_sources_and_environments_are_pinned_but_execution_blocked() -> None:
    cfg = config()
    baseline = yaml.safe_load((ROOT / cfg["baseline_environment_freeze"]).read_text(encoding="utf-8"))
    assert baseline["sources"]["TabCausal"]["commit"] == "6ca71944c8d2f9ff55f2c4c25e3210949c8049c1"
    assert baseline["sources"]["FoundCause"]["commit"] == "d937cbfcb1db7af64251dbc20424836a457e6f46"
    assert baseline["sources"]["DAGMA"]["upstream_commit_observed_2026_11_10"] == "088616885d71b56c0573cd4902c1fcbac02e649f"
    assert baseline["sources"]["PC"]["alpha"] == 0.05
    assert baseline["execution"] == {"source_archives_acquired_and_hashed": False,
                                      "dependency_locks_created_and_hashed": False,
                                      "checkpoints_acquired_and_hashed": False,
                                      "per_method_fixture_smokes_passed": False,
                                      "baseline_fits_authorized": False,
                                      "reference_graph_reads_authorized": False,
                                      "semantic_api_calls_authorized": False}
    assert baseline["decision"] == "FAIL_CLOSED_BASELINE_EXECUTION_NOT_READY"


def test_worker_cannot_be_invoked_without_exact_authorization(tmp_path: Path) -> None:
    cfg = config()
    plan = json.loads((ROOT / cfg["outputs"]["plan"]).read_text(encoding="utf-8"))
    job = plan["jobs"][0]
    missing = tmp_path / "missing_authorization.json"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/causalarena_tranche12_fit_worker.py"),
                           "--config", str(tranche.CONFIG), "--plan", str(ROOT / cfg["outputs"]["plan"]),
                           "--authorization", str(missing), "--run-id", job["run_id"],
                           "--output", str(tmp_path / "out.json")], cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode != 0
    assert not (tmp_path / "out.json").exists()


def test_successor_cli_check_replays_without_new_runtime() -> None:
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_p1_v4_causalarena_tranche12_successor.py"), "--check"],
                          cwd=ROOT, capture_output=True, text=True, check=True)
    out = json.loads(proc.stdout)
    assert out["planned_jobs"] == 2472 and out["replacement"] == 1 and out["untouched"] == 2471
