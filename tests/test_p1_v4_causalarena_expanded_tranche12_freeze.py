"""Offline tranche identity and scoring-parity conformance; no fits or reference reads."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import freeze_p1_v4_causalarena_expanded_tranche12 as freeze  # noqa: E402


def config() -> dict:
    return yaml.safe_load(freeze.CONFIG.read_text(encoding="utf-8"))


def test_exact_12_files_and_replay_without_fits() -> None:
    cfg = config()
    expected_manifest, expected_audit = freeze.build()
    assert (ROOT / cfg["outputs"]["selected_manifest"]).read_bytes() == expected_manifest
    assert (ROOT / cfg["outputs"]["audit"]).read_bytes() == expected_audit
    audit = json.loads(expected_audit)
    rows = [json.loads(line) for line in expected_manifest.splitlines()]
    assert audit["status"] == "PASS_DESIGN_FREEZE_EXECUTION_NOT_AUTHORIZED"
    assert len(rows) == len({row["scm_id"] for row in rows}) == 12
    assert len({row["domain"] for row in rows}) == 10
    assert Counter(row["repeat"] for row in rows) == {1: 3, 2: 3, 3: 3, 4: 3}
    assert Counter(row["node_bin"] for row in rows) == {"18_21": 3, "22_23": 3, "24": 3, "25": 3}
    assert audit["planned_statistical_fits"] == 12 * 206 == 2472
    assert audit["actual_statistical_fits"] == audit["reference_graph_reads"] == audit["semantic_api_calls"] == 0
    assert not (ROOT / cfg["outputs"]["future_runtime_root"]).exists()


def test_rep001_004_paths_are_exact_and_outside_old_rep000_cache() -> None:
    cfg = config()
    rows = [json.loads(line) for line in
            (ROOT / cfg["outputs"]["selected_manifest"]).read_text(encoding="utf-8").splitlines()]
    for row in rows:
        path = freeze.source_path(row)
        assert path.is_file()
        assert "obs_only_repeats_001_004" in str(path)
        assert freeze.file_sha(path) == row["source_sha256"]
        assert row["local_source_path"] == path.relative_to(ROOT).as_posix()


def test_baseline_parity_and_resource_boundaries_are_explicit() -> None:
    cfg = config()
    parity = cfg["baseline_parity_contract"]
    assert parity["required_methods"] == ["PC", "DAGMA", "FoundCause", "TabCausal"]
    assert parity["baseline_versions_checkpoints_and_runtimes"] == "PENDING_SEPARATE_BASELINE_READINESS"
    assert parity["baseline_fits_authorized"] is False
    assert parity["official_leaderboard_equivalence"] == "NOT_ESTABLISHED"
    assert cfg["resource_stop_policy"]["worker_timeout_seconds"] == 600
    assert cfg["resource_stop_policy"]["worker_job_memory_mib"] == 6144
    assert cfg["resource_stop_policy"]["minimum_free_disk_mib_before_fit"] == 2048
    assert cfg["resource_stop_policy"]["tranche_wall_ceiling_seconds"] == 10800
    assert not any(cfg["boundary"].values())


def test_source_manifest_pin_drift_fails_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = config()
    cfg["source_manifest"]["sha256"] = "0" * 64
    mutated = tmp_path / "mutated.yaml"
    mutated.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    monkeypatch.setattr(freeze, "CONFIG", mutated)
    with pytest.raises(ValueError, match="Pinned dependency changed: source_manifest"):
        freeze.build()


def test_cli_byte_replay_passes_without_live_execution() -> None:
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/freeze_p1_v4_causalarena_expanded_tranche12.py"),
                           "--check"], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(proc.stdout)["fits"] == 2472
