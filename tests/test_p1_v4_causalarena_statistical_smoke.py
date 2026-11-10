"""Offline smoke-runner conformance; no discovery fit or reference graph read."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import run_p1_v4_causalarena_statistical_smoke as smoke  # noqa: E402
from causalarena_smoke_resources import run_guarded  # noqa: E402
from causalarena_smoke_fit_worker import backend_algorithm, method_parameters  # noqa: E402
from adapters.tetrad_adapter import TetradAdapter, TetradAdapterError  # noqa: E402


def config() -> dict:
    return smoke.load_config(smoke.CONFIG)


def test_exact_single_boss_backend_dispatch_and_predecessor_incident() -> None:
    assert backend_algorithm("Single-BOSS") == "BOSS"
    for name in ("Bootstrap-BOSS", "Constrained-BOSS", "Constrained-FGES", "PC", "MMPC", "FGES"):
        assert backend_algorithm(name) == name
    with pytest.raises(ValueError, match="Unregistered statistical method"):
        backend_algorithm("single_boss")
    predecessor = smoke.verify_predecessor(config())
    assert predecessor["old_attempts"] == 1
    assert predecessor["old_successful_fits"] == 0
    assert predecessor["unattempted"] == 617


def test_frozen_three_input_618_job_dry_run_replay() -> None:
    cfg = config()
    expected_plan, expected_audit = smoke.build_plan(cfg)
    assert (ROOT / cfg["outputs"]["plan"]).read_bytes() == smoke.canonical(expected_plan)
    assert (ROOT / cfg["outputs"]["readiness_audit"]).read_bytes() == smoke.canonical(expected_audit)
    assert expected_audit["status"] == "PASS_DRY_RUN_READY_LIVE_LOCKED"
    assert expected_audit["planned_jobs"] == 618
    assert expected_plan["jobs_by_algorithm"]["Bootstrap-BOSS"] == 600
    assert expected_audit["reference_graphs_decoded"] == 0
    plan = expected_plan
    assert len({row["run_id"] for row in plan["jobs"]}) == 618
    assert sorted({len(row["canonical_nodes"]) for row in plan["jobs"]}) == [17, 23, 25]
    proc = subprocess.run([sys.executable,
                           str(ROOT / "scripts/run_p1_v4_causalarena_statistical_smoke.py"),
                           "--check"], capture_output=True, text=True, cwd=ROOT)
    if (ROOT / cfg["outputs"]["runtime_root"]).exists():
        assert proc.returncode != 0
        assert "cannot claim zero fits" in proc.stderr
    else:
        assert proc.returncode == 0


def test_missing_separate_authorization_is_fail_closed() -> None:
    cfg = config()
    cfg["outputs"]["live_authorization"] = "data/manifests/never_authorized_smoke_fixture.json"
    plan, audit = smoke.build_plan(cfg)
    with pytest.raises(RuntimeError, match="authorization is absent"):
        smoke._authorized(cfg, plan, audit)


def test_source_identity_or_hash_drift_is_rejected() -> None:
    cfg = config()
    cfg["exact_sources"][0]["source_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Frozen smoke identity drift"):
        smoke.build_plan(cfg)


def test_resource_guard_enforces_process_tree_cap_without_fit() -> None:
    result = run_guarded([sys.executable, "-c", "import time; time.sleep(.2); print('OK')"],
                         timeout_seconds=10, job_memory_bytes=256 * 1024 * 1024,
                         minimum_free_bytes=1024 * 1024)
    assert result.returncode == 0 and result.stdout.strip() == b"OK"
    assert 0 < result.peak_job_memory_bytes < 256 * 1024 * 1024
    with pytest.raises(RuntimeError, match="Available RAM"):
        run_guarded([sys.executable, "-c", "print('NEVER_STARTED')"],
                    timeout_seconds=10, job_memory_bytes=256 * 1024 * 1024,
                    minimum_free_bytes=2**63)


def test_frozen_algorithm_params_and_bootstrap_size() -> None:
    cfg = config()
    manifest = yaml.safe_load((ROOT / cfg["algorithm_manifest"]["path"]).read_text(encoding="utf-8"))
    assert method_parameters(manifest, "Single-BOSS") == {"penalty_discount": 1.0, "truncation_limit": 3}
    assert method_parameters(manifest, "PC")["alpha"] == 0.01
    assert method_parameters(manifest, "MMPC")["undirected"] is True
    assert cfg["statistical_contract"]["bootstrap_resample_rows"] == manifest["methods"]["bootstrap_boss"]["sample_size"] == 2000
    assert cfg["statistical_contract"]["bootstrap_source_row_count"] == 1000


@pytest.mark.parametrize("invalid_pc,invalid_fges,expected_status,edge_expected", [
    (False, False, "VALID_3_OF_5", True),
    (True, False, "VALID_3_OF_4", True),
    (True, True, "FAIL_CLOSED_INSUFFICIENT_VALID_METHODS", False),
])
def test_aggregate_200_bootstrap_fits_then_outer_vote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                       invalid_pc: bool, invalid_fges: bool,
                                                       expected_status: str, edge_expected: bool) -> None:
    monkeypatch.setattr(smoke, "ROOT", tmp_path)
    cfg = {"statistical_contract": {"method_level_bootstrap_adjacency_stability": 0.8},
           "outputs": {"runtime_root": "runtime"}}
    identity = "FIXTURE__rep000"
    jobs = []
    for method in smoke.METHODS[:5]:
        count = 200 if method == "Bootstrap-BOSS" else 1
        for rep in range(count):
            run_id = f"{method}_{rep}"
            job = {"algorithm": method, "repetition": rep, "run_id": run_id,
                   "source_identity": identity}
            jobs.append(job)
            graph = {"directed": [], "undirected": [["X000", "X001"]] if method != "MMPC" else []}
            status = "INVALID_NO_VOTE" if ((method == "PC" and invalid_pc)
                                           or (method == "FGES" and invalid_fges)) else "VALID"
            path = smoke._runtime_paths(cfg, run_id)["normalized"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"status": status, "graph": graph}), encoding="utf-8")
    result = smoke._aggregate_scene(cfg, jobs)
    assert result["status"] == expected_status
    assert (["X000", "X001"] in result["allowed_edges"]) is edge_expected


def test_worker_requires_mask_only_for_constrained_fit(tmp_path: Path) -> None:
    cfg = config()
    plan = {"config_sha256": smoke.file_sha(smoke.CONFIG),
            "jobs": [{"run_id": "FIXTURE", "algorithm": "Constrained-BOSS",
                      "source_identity": "FIXTURE"}]}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/causalarena_smoke_fit_worker.py"),
                           "--config", str(smoke.CONFIG), "--plan", str(path),
                           "--run-id", "FIXTURE", "--output", str(tmp_path / "out.json")],
                          capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode != 0
    assert "required" in proc.stderr
    assert not (tmp_path / "out.json").exists()


def test_constrained_adapter_rejects_malformed_mask_before_fixture() -> None:
    cfg = config()
    adapter = TetradAdapter(ROOT / cfg["environment"]["tetrad_jar"],
                            cfg["environment"]["tetrad_jar_sha256"], fixture=True)
    scene = SimpleNamespace(anonymous_names=("X000", "X001"))
    with pytest.raises(TetradAdapterError, match="invalid constrained edge universe"):
        adapter.run_constrained(scene, "BOSS", {}, {("X000", "X999")})
    with pytest.raises(TetradAdapterError, match="supports BOSS/FGES only"):
        adapter.run_constrained(scene, "PC", {}, {("X000", "X001")})
