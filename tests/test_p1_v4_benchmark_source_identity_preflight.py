import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "benchmark_source_identity_preflight",
    ROOT / "scripts/check_p1_v4_benchmark_source_identity_preflight.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_source_identities_are_exact_and_execution_blocked():
    result = MODULE.inspect()
    assert result["status"] == "PASS_SOURCE_IDENTITY_PREFLIGHT_EXECUTION_BLOCKED"
    assert all(result["checks"].values())
    assert result["counts"]["causalds_fresh_identities"] == 0
    assert result["counts"]["arena_candidate_identities"] == 50
    assert result["counts"]["arena_within_7_nodes"] == 0
    assert result["counts"]["chamber_candidate_identities"] == 1
    assert result["execution_gate"]["no_benchmark_execution_authorized"] is True


def test_identity_and_audit_byte_replay():
    import json
    import yaml

    config = yaml.safe_load(MODULE.CONFIG.read_text(encoding="utf-8"))
    identities, _ = MODULE.expected_identities(config)
    assert MODULE.canonical_lines(identities) == (ROOT / config["identity_manifest"]["path"]).read_bytes()
    expected_audit = (json.dumps(MODULE.inspect(config), sort_keys=True, indent=2) + "\n").encode("utf-8")
    assert expected_audit == MODULE.AUDIT.read_bytes()
