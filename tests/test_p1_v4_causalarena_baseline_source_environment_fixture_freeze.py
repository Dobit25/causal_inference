import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_causalarena_baseline_source_environment_fixture_freeze.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_baseline_source_environment_fixture_audit.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_checkpoint_passes_without_live_execution():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert config["status"] == audit["status"] == "PASS"
    assert config["scope"]["tranche12_statistical_execution"] is False
    assert audit["gates"]["tranche12_fits"] == 0
    assert audit["gates"]["reference_graph_access"] == 0
    assert audit["gates"]["semantic_api_calls"] == 0


def test_all_four_input_only_fixtures_are_frozen():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["fixture"]["input_keys"] == ["node_ids", "x"]
    assert set(audit["fixture"]["results"]) == {"PC", "DAGMA", "TabCausal", "FoundCause"}
    assert all(item["status"] == "PASS" for item in audit["fixture"]["results"].values())


def test_large_checkpoints_match_frozen_hashes():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    tab = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal/checkpoints/tabcausal-base.pt"
    found = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/checkpoints/foundcause/checkpoint.pt"
    assert digest(tab) == audit["sources"]["TabCausal"]["checkpoint_sha256"]
    assert digest(found) == audit["sources"]["FoundCause"]["checkpoint_sha256"]


def test_fixture_input_contains_no_reference_graph_key():
    import numpy as np

    fixture = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/fixtures/input_only/fixture_input_only.npz"
    with np.load(fixture, allow_pickle=False) as payload:
        assert set(payload.files) == {"x", "node_ids"}
        assert payload["x"].shape == (1000, 20)
