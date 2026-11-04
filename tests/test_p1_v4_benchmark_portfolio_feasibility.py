import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "portfolio_feasibility",
    ROOT / "scripts/check_p1_v4_benchmark_portfolio_feasibility.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_offline_feasibility_is_fail_closed():
    audit = MODULE.inspect()
    assert audit["status"] == "PASS_FEASIBILITY_CLASSIFICATION_EXECUTION_BLOCKED"
    assert all(audit["checks"].values())
    assert audit["causalds_release"]["fresh_compatible_released_scene_count"] == 0
    assert all(value.startswith("BLOCKED_") for value in audit["benchmark_verdicts"].values())
    assert all(value == 0 for value in audit["boundary"].values())


def test_frozen_audit_replays_byte_for_byte():
    import json

    expected = (json.dumps(MODULE.inspect(), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    assert expected == MODULE.AUDIT.read_bytes()
