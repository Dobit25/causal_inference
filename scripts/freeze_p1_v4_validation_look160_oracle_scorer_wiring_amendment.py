"""Freeze the implementation-only validation scorer wiring correction."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from typing import Any
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_validation_look160_oracle_scorer_wiring_amendment.yaml"

def cb(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()

def build():
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8")); checks = {}
    for name, spec in cfg["old_frozen_state"].items():
        if isinstance(spec, dict):
            path = ROOT / spec["path"]
            checks[f"old_{name}_preserved"] = path.is_file() and sha(path) == spec["sha256"]
    for name in ("scorer", "materialization_manifest"):
        spec = cfg["corrected_implementation"][name]; path = ROOT / spec["path"]
        checks[f"corrected_{name}_hash"] = path.is_file() and sha(path) == spec["sha256"]
    future = [
        "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_dataset.jsonl",
        "data/manifests/p1_v4_validation_look160_overlay_outputs.jsonl",
        "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_results.json",
        "data/manifests/p1_v4_validation_look160_overlay_oracle_risk_coverage.json",
        "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_audit.json",
        "reports/p1_v4_validation_look160_overlay_oracle_metric_results.md",
    ]
    out = ROOT / cfg["outputs"]["amendment"]
    if out.is_file():
        old = json.loads(out.read_text(encoding="utf-8"))
        clean_at_freeze = old.get("incident", {}).get("metric_outputs_created") == 0
    else:
        clean_at_freeze = all(not (ROOT / path).exists() for path in future)
    checks.update({
        "incident_pre_metric": cfg["incident"]["metric_outputs_created"] == 0,
        "future_outputs_absent_at_freeze": clean_at_freeze,
        "scientific_invariants_unchanged": all(
            value is False for key, value in cfg["scientific_invariants"].items() if key.endswith("_changed")
        ),
        "exact_scope_preserved": cfg["scientific_invariants"]["exact_scenes"] == 160,
        "v2_authorization_required": cfg["authorization_disposition"]["new_v2_authorization_artifact_required_before_resume"] is True,
    })
    passed = all(checks.values()); status = "PASS_IMPLEMENTATION_ONLY_AMENDMENT" if passed else "FAIL"
    amendment = {
        "schema_version": cfg["schema_version"], "task": cfg["task"], "status": status,
        "config_sha256": sha(CFG), "incident": cfg["incident"],
        "old_frozen_state": cfg["old_frozen_state"], "corrected_implementation": cfg["corrected_implementation"],
        "scientific_invariants": cfg["scientific_invariants"], "authorization_disposition": cfg["authorization_disposition"],
    }
    payload = cb(amendment)
    audit = {"schema_version": "fourgraph.p1_v4_validation_look160_oracle_scorer_wiring_amendment_audit.v1",
             "task": cfg["task"], "status": status, "checks": checks,
             "amendment_sha256": hashlib.sha256(payload).hexdigest().upper(), "oracle_metric_outputs": 0,
             "semantic_api_calls": 0, "statistical_reruns": 0, "holdout_access": 0}
    report = f"# P1V4 validation look-160 scorer wiring amendment\n\nStatus: **{status}**. The first authorized execution stopped on a manifest-field lookup before writing metrics. The correction verifies the metadata file hash and reads the already-frozen SCM commitment from that metadata. No scientific policy, threshold, parent, response, formula, closure, scene scope, or decision rule changed. The original checkpoint and authorization hashes remain incident evidence; a v2 authorization is required before resume.\n".encode()
    return audit, {out: payload, ROOT/cfg["outputs"]["audit"]: cb(audit), ROOT/cfg["outputs"]["report"]: report}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); args=ap.parse_args(); audit, arts=build()
    for path, payload in arts.items():
        if args.check:
            if not path.is_file() or path.read_bytes()!=payload: raise RuntimeError(f"amendment replay drift: {path}")
        else: path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
    print(json.dumps(audit, indent=2)); return 0 if audit["status"].startswith("PASS") else 2

if __name__ == "__main__": raise SystemExit(main())
