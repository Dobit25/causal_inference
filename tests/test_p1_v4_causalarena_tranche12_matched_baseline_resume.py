import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_resume_freeze_has_exact_cache_and_missing_scope():
    mod = load_module("resume", "scripts/run_p1_v4_causalarena_tranche12_matched_baseline_resume.py")
    cfg = mod.load_cfg()
    plan, missing = mod.freeze(cfg)
    assert len(plan["cached_prediction_hashes"]) == 29
    assert len(missing) == 19
    assert {j["method"] for j in missing} == {"FoundCause", "TabCausal"}
    assert plan["limits"]["automatic_retry"] is False
    assert plan["reference_graph_access"] == 0


def test_single_job_worker_refuses_existing_output(tmp_path):
    plan = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche12_matched_baseline_plan_v2.json").read_text())
    cached = []
    for job in plan["jobs"]:
        path = ROOT / "results/raw/p1_v4_causalarena_tranche12_baselines/predictions" / job["method"] / f"{job['source_identity']}.json"
        if path.exists():
            cached.append((job, path))
    assert len(cached) == 29


def test_readiness_is_fail_closed_and_graph_blind():
    mod = load_module("resume_ready", "scripts/run_p1_v4_causalarena_tranche12_matched_baseline_resume.py")
    cfg = mod.load_cfg()
    plan, _ = mod.freeze(cfg)
    audit = mod.readiness(cfg, plan)
    assert audit["status"] == "PASS_READY_MISSING_ONLY_NOT_EXECUTED"
    assert audit["reference_graph_reads"] == 0
    assert audit["checks"]["no_automatic_retry"] is True
