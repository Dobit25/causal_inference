from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_p1_v3_runtime_cost_pilot_v3 as runner


CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_successor.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> dict[Path, bytes]:
    config, _, inputs, parent = runner.validate_successor(CONFIG)
    artifacts = config["artifacts"]
    valid = invalid = 0
    input_map = {row["call_id"]: row for row in inputs}
    invalid_rows = []
    for row in parent:
        classification, error = runner.classify_response(row["raw_text"], input_map[row["call_id"]])
        if classification == "VALID":
            valid += 1
        else:
            invalid += 1
            invalid_rows.append({"call_id": row["call_id"], "classification": classification,
                                 "reason": error, "reused_without_recall": True})
    if valid != 19 or invalid != 1 or len(inputs) - len(parent) != 88:
        raise RuntimeError("successor lineage counts drift")
    if invalid_rows[0]["call_id"] != config["parent_cache_expected"]["invalid_call_id"]:
        raise RuntimeError("frozen invalid call drift")

    freeze = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_successor_protocol_freeze.v1",
        "task": config["task"],
        "status": "protocol_frozen_live_execution_forbidden",
        "unchanged_components": config["frozen_components"],
        "response_handling": config["response_handling"],
        "metrics": config["metrics"],
        "lineage": {
            "frozen_inputs": len(inputs), "observed_parent_responses": len(parent),
            "valid_parent_responses": valid, "invalid_parent_responses": invalid,
            "unstarted_inputs": len(inputs) - len(parent), "invalid_parent_records": invalid_rows,
        },
        "budget_and_attempts": config["budget_and_attempts"],
        "authorization_after_freeze": config["authorization_after_freeze"],
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_successor_protocol_audit.v1",
        "task": config["task"],
        "status": "PASS_OFFLINE_PROTOCOL_ONLY",
        "checks": {
            "model_prompt_schema_inputs_unchanged": True,
            "all_20_parent_responses_reclassified_deterministically": True,
            "valid_parent_count_19": valid == 19,
            "invalid_parent_count_1": invalid == 1,
            "invalid_parent_not_recalled_or_repaired": True,
            "remaining_unstarted_inputs_88": len(inputs) - len(parent) == 88,
            "invalid_responses_remain_in_metric_denominators": True,
            "shared_cost_and_attempt_caps_not_reset": True,
            "live_execution_forbidden": config["authorization_after_freeze"]["live_remaining_88"] is False,
        },
        "dependencies": [
            {"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(CONFIG)},
            *config["dependencies"],
        ],
        "evidence_boundary": config["evidence_boundary"],
        "verdict": {
            "protocol_ready": True,
            "live_execution_authorized": False,
            "next_action": config["authorization_after_freeze"]["next_action"],
        },
    }
    report = f"""# P1-v3 runtime/cost pilot v3 successor protocol

The successor changes only outcome handling. Model snapshot, prompt, response schema, 108 exact inputs, decoding, rate card and scientific evidence remain unchanged.

A completed response that fails the strict semantic contract is labeled `INVALID`, receives no corrective retry, contributes no direction, remains in every registered denominator and does not stop later calls. Provider transport failures retain the preregistered transport-only retry policy. Snapshot drift or a missing provider completion remains globally terminal.

The exact v2 lineage is reused without recall: {valid} valid responses, {invalid} invalid response and 88 inputs that have never been called. The invalid parent response is not repaired or called again. At completion the study must report valid-response rate, self-contradiction rate, invalid-response rate, call and pair coverage, coverage lost, all token classes and cost.

This freeze made zero API calls. Live execution remains forbidden until a separate authorization checkpoint. BOSS/bootstrap, successor cohorts and final holdout remain sealed.
""".encode("utf-8")
    return {
        ROOT / artifacts["protocol_freeze"]: encoded(freeze),
        ROOT / artifacts["protocol_audit"]: encoded(audit),
        ROOT / artifacts["report"]: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v3 successor protocol reproduces byte-for-byte; live execution forbidden")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v3 successor protocol frozen offline; 19 valid + 1 INVALID reused; 88 unstarted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
