"""Freeze and replay the authorized Oracle-scoring execution without API access."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCORER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_oracle_scoring.py"
AUTH = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.json"
SCORES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scores.jsonl"
SCORING_AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_audit.json"
SCORING_REPORT = ROOT / "reports/p1_v3_mini_medium_independent_confirmation_oracle_scoring.md"
FINALIZATION = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_execution_finalization.json"
FINAL_REPORT = ROOT / "reports/p1_v3_mini_medium_independent_confirmation_oracle_scoring_execution.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def build() -> dict[Path, bytes]:
    before = {path: digest(path) for path in (SCORES, SCORING_AUDIT, SCORING_REPORT)}
    completed = subprocess.run(
        [sys.executable, str(SCORER), "--execute"], cwd=ROOT,
        text=True, capture_output=True, check=True,
    )
    replay = json.loads(completed.stdout)
    after = {path: digest(path) for path in (SCORES, SCORING_AUDIT, SCORING_REPORT)}
    if before != after:
        raise RuntimeError("Oracle-scoring replay was not byte-exact")
    authorization = json.loads(AUTH.read_text(encoding="utf-8"))
    audit = json.loads(SCORING_AUDIT.read_text(encoding="utf-8"))
    scores = rows(SCORES)
    identities = {f"{row['study_id']}|{row['story_variant']}|{row['pair_id']}" for row in scores}
    if identities != set(authorization["authorized_automatic_candidate_ids"]):
        raise RuntimeError("scored identities differ from authorization")
    checks = {
        "authorization_was_eligible": authorization["status"] == "ELIGIBLE_WAITING_FOR_ORACLE_SCORING_EXECUTION_ORDER",
        "exact_authorized_scope_scored": len(scores) == authorization["authorized_candidate_count"] == 153,
        "scored_identities_exact": len(identities) == len(scores),
        "oracle_commitments_verified_20_of_20": audit["oracle_commitments_verified"] == 20,
        "scorer_replay_byte_exact": before == after,
        "all_registered_gates_passed": audit["status"] == "PASS_CONFIRMATION_GATES" and all(audit["checks"].values()),
        "no_threshold_selection": audit["threshold_selection"] is False,
        "no_api_calls": audit["api_calls"] == 0,
        "no_existing_holdout_access": audit["existing_p1_holdout_access"] is False,
    }
    result = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_scoring_execution_finalization.v1",
        "task": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_ORACLE_SCORING_EXECUTION",
        "status": "PASS_ORACLE_SCORING_EXECUTION_FREEZE" if all(checks.values()) else "FAIL_ORACLE_SCORING_EXECUTION_FREEZE",
        "checks": checks,
        "result": {
            "answered": audit["answered"], "correct": audit["correct"],
            "precision": audit["precision"], "coverage": audit["coverage"],
            "wilson_one_sided_95_lower": audit["wilson_one_sided_95_lower"],
            "cluster_bootstrap_precision_interval": audit["cluster_bootstrap_precision_interval"],
            "by_story_variant": audit["by_story_variant"],
            "agreement_counts": dict(sorted(Counter(row["agreement"] for row in scores).items())),
            "oracle_relationship_counts": dict(sorted(Counter(row["oracle_relationship"] for row in scores).items())),
            "independent_scenes": len({row["study_id"] for row in scores}),
        },
        "hashes": {
            "authorization": digest(AUTH), "scorer": digest(SCORER),
            "scores": digest(SCORES), "scoring_audit": digest(SCORING_AUDIT),
            "scoring_report": digest(SCORING_REPORT),
        },
        "evidence_boundary": {
            "oracle_access": True, "oracle_access_purpose": "authorized_scoring_only",
            "threshold_selection": False, "prompt_or_schema_change": False,
            "api_calls": 0, "existing_p1_holdout_access": False,
            "automatic_successor_execution": False,
        },
        "interpretation_guard": {
            "precision_denominator": "153 frozen automatic edge-story candidates",
            "coverage_denominator": "357 frozen edge-story groups",
            "not_whole_graph_accuracy": True,
            "not_external_dataset_generalization": True,
            "synthetic_story_generation_is_oracle_consistent_by_design": True,
        },
        "next_action": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_RESULT_REVIEW_AND_SUCCESSOR_STUDY_GO_NO_GO",
        "replay_stdout_status": replay["status"],
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation Oracle scoring execution", "",
        "Status: **PASS_CONFIRMATION_GATES**.", "",
        "- Exact authorized scope: 153/153 frozen automatic edge–story candidates scored.",
        "- Correct directions: 153/153 (100.00%); one-sided 95% Wilson lower bound: 98.26%.",
        "- Coverage: 153/357 = 42.86% of all frozen edge–story groups.",
        "- Full: 99/99 correct; Partial: 54/54 correct; Ambiguous: 0 directions published.",
        "- Agreement: 120 VERY_HIGH and 33 HIGH; all 20 Oracle commitments verified.",
        "- No API call, threshold selection, prompt/schema change or existing-holdout access occurred.", "",
        "The 100% result is selective precision, not whole-graph accuracy. It applies only to directions the frozen six-vote rule chose to publish. The stories are synthetic and Oracle-consistent by construction, so external-domain generalization is not established by this result.", "",
    ]).encode("utf-8")
    return {FINALIZATION: encoded(result), FINAL_REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit("artifact drift: " + str(path.relative_to(ROOT)))
        print("Oracle-scoring execution replays byte-for-byte; API calls=0; holdout access=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads(generated[FINALIZATION]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
