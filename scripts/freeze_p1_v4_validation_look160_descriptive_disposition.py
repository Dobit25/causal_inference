"""Freeze the user-directed descriptive stop without opening Oracle or changing metrics."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_validation_look160_descriptive_disposition.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> tuple[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for name, pin in cfg["parents"].items():
        if sha(ROOT / pin["path"]) != pin["sha256"]:
            raise ValueError(f"Frozen parent hash drift: {name}")
    results = json.loads((ROOT / cfg["parents"]["corrected_results"]["path"]).read_text(encoding="utf-8"))
    review = json.loads((ROOT / cfg["parents"]["corrected_review_audit"]["path"]).read_text(encoding="utf-8"))
    if results["status"] != cfg["registered_scorer_decision"] or review["decision"] != results["status"]:
        raise ValueError("Registered scorer decision changed")
    if review["status"] != "PASS_CORRECTED_REPLAY_REVIEW" or review["exact_validation_scenes"] != 160:
        raise ValueError("Corrected replay did not pass on the exact look")
    if results["holdout_access"] or results["semantic_api_calls"] or results["statistical_reruns"]:
        raise ValueError("Validation boundary changed")
    if cfg["validation_look200_authorized"] or cfg["holdout_authorized"]:
        raise ValueError("Disposition may not authorize a new look or holdout")
    if cfg["scientific_status"] != "DESCRIPTIVE_NOT_CERTIFIED" or cfg["user_disposition"] != "STOP_AFTER_LOOK160_NO_LOOK200":
        raise ValueError("Unregistered interpretation")
    primary = results["conditions"][cfg["primary_parent"]]
    summary = {}
    for variant, expected_high, expected_correct, expected_coverage in (
        ("full", 37, 889, 0.807018172799423),
        ("partial", 18, 513, 0.46955965909090897),
    ):
        row = primary["variants"][variant]
        if (row["High_guardrail"]["pass"] is not False
                or row["High_guardrail"]["contributing_scenes"] != expected_high
                or row["registered_gate_pass"] is not False
                or row["precision_confidence_sequence"]["crosses"] is not True
                or row["coverage"]["pass"] is not True
                or row["end_to_end_overlay"]["correct"] != expected_correct
                or row["end_to_end_overlay"]["published"] != expected_correct
                or row["coverage"]["mean_coverage"] != expected_coverage):
            raise ValueError(f"Corrected validation outcome drift: {variant}")
        summary[variant] = {"published_correct": expected_correct,
                            "coverage_scene_mean": expected_coverage,
                            "high_contributing_scenes": expected_high,
                            "registered_gate_pass": False}
    if primary["ambiguous_abstention_diagnostic"]["automatic_direction_scenes"] != 0:
        raise ValueError("Ambiguous abstention drift")
    output = {"schema_version": cfg["schema_version"], "checkpoint": cfg["checkpoint"],
              "status": "PASS_DESCRIPTIVE_STOP_FROZEN", "scientific_status": cfg["scientific_status"],
              "registered_scorer_decision": results["status"], "user_disposition": cfg["user_disposition"],
              "exact_validation_scenes": 160, "minimum_high_scenes": cfg["high_minimum_contributing_scenes"],
              "primary": summary, "ambiguous_automatic_direction_scenes": 0,
              "supplemental80_is_validation": False, "calibration_look440_result_rewritten": False,
              "validation_look200_authorized": False, "holdout_authorized": False,
              "parents": {name: pin["sha256"] for name, pin in cfg["parents"].items()},
              "config_sha256": sha(CONFIG), "report_sha256": sha(ROOT / cfg["outputs"]["report"]),
              "new_oracle_access": 0, "statistical_fits": 0, "semantic_api_calls": 0}
    return ROOT / cfg["outputs"]["audit"], canonical(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path, data = build()
    if args.freeze:
        if path.exists():
            raise SystemExit("Disposition already frozen; do not overwrite")
        path.write_bytes(data)
    elif path.read_bytes() != data:
        raise SystemExit("Descriptive disposition replay mismatch")
    print(json.dumps(json.loads(data), sort_keys=True))


if __name__ == "__main__":
    main()
