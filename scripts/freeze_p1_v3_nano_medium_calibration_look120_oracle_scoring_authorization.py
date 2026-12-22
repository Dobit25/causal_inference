"""Authorize (but do not perform) development-Oracle scoring for calibration look 120."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_oracle_scoring_authorization.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    parent_paths = {name: ROOT / path for name, path in cfg["parents"].items()}
    output_paths = {name: ROOT / path for name, path in cfg["outputs"].items()}
    if any(not path.is_file() for path in parent_paths.values()):
        raise RuntimeError("authorization parent artifact missing")
    response = json.loads(parent_paths["response_freeze_audit"].read_text(encoding="utf-8"))
    frozen = json.loads(parent_paths["response_freeze_inputs"].read_text(encoding="utf-8"))
    statistical = json.loads(parent_paths["statistical_execution_audit"].read_text(encoding="utf-8"))
    identities = json.loads(parent_paths["exact_identity_plan"].read_text(encoding="utf-8"))
    scene_ids = identities["roles"]["semantic_calibration"]["ordered_scene_ids"][:120]
    if len(scene_ids) != 120 or len(set(scene_ids)) != 120 or any(not scene.startswith("P1V3SC") for scene in scene_ids):
        raise RuntimeError("registered Oracle-scoring scene scope drift")
    group_lines = [json.loads(line) for line in parent_paths["six_vote_groups"].read_text(encoding="utf-8").splitlines() if line]
    group_scenes = {row["scene_id"] for row in group_lines}
    group_variants = {row["story_variant"] for row in group_lines}
    response_hashes = response["hashes"]
    checks = {
        "response_freeze_pass": response.get("status") == "PASS_RESPONSE_FREEZE",
        "exact_2640_terminal_responses": response.get("counts", {}).get("logical_calls") == 2640,
        "frozen_raw_response_hash_matches": frozen.get("hashes", {}).get("raw_semantic_cache") == digest(ROOT / "results/raw/p1_v3_nano_medium_calibration_look120/semantic_calls.jsonl"),
        "response_freeze_hashes_match_artifacts": response_hashes.get("pair_records") == digest(parent_paths["pair_records"]) and response_hashes.get("six_vote_groups") == digest(parent_paths["six_vote_groups"]),
        "statistical_parent_passed": statistical.get("status") == "PASS_STATISTICAL_PARENT_COMPLETE",
        "exact_120_calibration_scene_scope": set(scene_ids) == group_scenes,
        "all_registered_story_variants_present": group_variants == {"full", "partial", "ambiguous", "nonedge"},
        "no_prior_oracle_access": response.get("oracle_access") is False and statistical.get("oracle_access") is False,
        "no_prior_holdout_access": response.get("holdout_access") is False and statistical.get("holdout_access") is False,
        "no_threshold_selection_before_oracle_scoring": response.get("threshold_selection") is False,
    }
    parent_hashes = {name: digest(path) for name, path in sorted(parent_paths.items())}
    passed = all(checks.values())
    authorization = {
        "schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_oracle_scoring_authorization.v1",
        "task": cfg["task"],
        "status": "ELIGIBLE_WAITING_FOR_ORACLE_SCORING_EXECUTION" if passed else "FAIL_AUTHORIZATION_CHECKPOINT",
        "oracle_scoring_authorized": passed,
        "authorized_scope": {"scene_ids": scene_ids, "story_variants": cfg["scope"]["allowed_story_variants"],
                             "allowed_metrics": cfg["scope"]["allowed_metrics"]},
        "prohibited": cfg["scope"]["forbidden"],
        "gates": cfg["gates_to_evaluate_in_separate_execution"],
        "parent_hashes": parent_hashes,
        "oracle_accessed_by_checkpoint": False,
        "holdout_accessed_by_checkpoint": False,
        "semantic_api_calls_by_checkpoint": 0,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_oracle_scoring_authorization_audit.v1",
        "task": cfg["task"], "status": "PASS_OFFLINE_ORACLE_SCORING_AUTHORIZATION_FREEZE" if passed else "FAIL_OFFLINE_ORACLE_SCORING_AUTHORIZATION_FREEZE",
        "checks": checks, "authorization_sha256": hashlib.sha256(encoded(authorization)).hexdigest().upper(),
        "parent_hashes": parent_hashes, "oracle_access": False, "holdout_access": False, "semantic_api_calls": 0,
        "next_action": "separate_look_120_oracle_scoring_execution_order" if passed else "stop_and_review_authorization_failure",
    }
    report = "\n".join([
        "# Calibration look 120: Oracle-scoring authorization", "",
        f"Status: **{audit['status']}**.", "",
        "This checkpoint does not read an Oracle DAG, compute precision/coverage, call an API, or access holdout data.",
        f"It hash-pins the response freeze, statistical parent audit, and exactly {len(scene_ids)} registered calibration scene IDs.",
        "A separately ordered scorer may now access only these development Oracle records to evaluate the registered Full/Partial certification gates and Ambiguous/non-edge diagnostics.", "",
    ]).encode("utf-8")
    return {output_paths["authorization"]: encoded(authorization), output_paths["audit"]: encoded(audit), output_paths["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true")
    args = parser.parse_args(); generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Oracle-scoring authorization artifacts reproduce byte-for-byte; Oracle access=0; API calls=0")
        return
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print(json.dumps(json.loads(next(path for path in generated if path.name.endswith("_audit.json")).read_text(encoding="utf-8")), indent=2))


if __name__ == "__main__":
    main()
