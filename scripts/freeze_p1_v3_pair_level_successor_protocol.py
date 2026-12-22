"""Freeze the pair-level successor protocol without implementing or executing it."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_pair_level_successor_protocol.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def validate(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    dependencies: list[dict[str, Any]] = []
    pairs = (
        ("execution_audit", "execution_audit_sha256"),
        ("execution_scores", "execution_scores_sha256"),
        ("raw_responses", "raw_responses_sha256"),
        ("current_prompt", "current_prompt_sha256"),
        ("current_schema", "current_schema_sha256"),
        ("parent_protocol", "parent_protocol_sha256"),
    )
    for path_key, hash_key in pairs:
        path = ROOT / cfg["lineage"][path_key]
        expected = cfg["lineage"][hash_key]
        if not path.is_file() or sha256(path) != expected:
            raise RuntimeError(f"lineage drift: {path_key}")
        dependencies.append({"path": path.relative_to(ROOT).as_posix(), "sha256": expected, "bytes": path.stat().st_size})

    execution = json.loads((ROOT / cfg["lineage"]["execution_audit"]).read_text(encoding="utf-8"))
    if execution["status"] != "COMPLETE_ENGINEERING_MEASUREMENT":
        raise RuntimeError("parent engineering pilot is incomplete")
    if execution["counts"]["semantic_logical_calls"] != 180 or execution["counts"]["pair_total"] != 957:
        raise RuntimeError("parent 180/957 diagnostic universe drift")
    if execution["evidence_boundary"]["scientific_claims_authorized"]:
        raise RuntimeError("parent pilot unexpectedly authorizes scientific claims")

    fixed = cfg["fixed_semantic_design"]
    if fixed["model_snapshot"] != "gpt-5.4-nano-2026-03-17" or fixed["evidence_packets"] != "forbidden":
        raise RuntimeError("frozen model/evidence-packet decision drift")
    if fixed["prompt_variants"] != ["P1", "P2", "P3", "P4", "P5", "P6"]:
        raise RuntimeError("six-prompt design drift")
    if set(cfg["model_statuses"]) - {"exhaustive"} != {
        "DIRECTED", "NO_DIRECT_DIRECTION_EVIDENCE", "PROCESSING_UNCERTAIN"
    }:
        raise RuntimeError("model-status universe drift")
    if cfg["validator_statuses"]["precedence"] != [
        "INVALID_SCHEMA", "INVALID_MAPPING", "INVALID_QUOTE", "INVALID_FALSE_NO_EVIDENCE", "VALID"
    ]:
        raise RuntimeError("validator precedence drift")
    if cfg["six_vote_completeness"]["invalid_vote_is_valid_abstention"]:
        raise RuntimeError("invalid votes cannot be converted to valid abstentions")
    if cfg["complete_only_agreement"]["scope"] != "COMPLETE_only":
        raise RuntimeError("agreement must remain complete-only")

    hybrid = cfg["hybrid_policy"]
    if hybrid["candidate_is_automatically_published"] or not hybrid["independent_calibration_and_statistical_veto_required"]:
        raise RuntimeError("protocol bypasses independent calibration/veto")
    if set(hybrid["direction_sources"]) != {"compelled", "semantic_selected", "closure_propagated", "unresolved"}:
        raise RuntimeError("direction provenance universe drift")
    boundary = cfg["current_180_boundary"]
    if boundary["scientific_claim_use"] != "forbidden" or boundary["threshold_or_gate_selection_use"] != "forbidden":
        raise RuntimeError("current pilot cannot select claims or gates")
    auth = cfg["authorization"]
    if any(value is True for key, value in auth.items() if key != "next_action"):
        raise RuntimeError("offline protocol freeze unexpectedly grants execution")
    return dependencies


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    dependencies = validate(cfg)
    schema_path = ROOT / cfg["outputs"]["protocol_schema"]
    json.loads(schema_path.read_text(encoding="utf-8"))
    dependencies.append({"path": schema_path.relative_to(ROOT).as_posix(), "sha256": sha256(schema_path), "bytes": schema_path.stat().st_size})
    boundary = {
        "api_calls": 0, "boss_or_bootstrap_fits": 0, "new_scenes_materialized": 0,
        "current_responses_rescored": 0, "synthetic_cases_generated": 0,
        "development_scenes_opened": 0, "calibration_scenes_opened": 0,
        "validation_scenes_opened": 0, "final_holdout_accessed": False,
    }
    manifest = {
        "schema_version": "fourgraph.p1_v3_pair_level_successor_protocol.v1",
        "task": cfg["task"], "status": "FROZEN_OFFLINE_EXECUTION_FORBIDDEN",
        "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
        "lineage": dependencies,
        "fixed_semantic_design": cfg["fixed_semantic_design"],
        "model_statuses": cfg["model_statuses"],
        "validator_statuses": cfg["validator_statuses"],
        "legacy_migration": cfg["legacy_migration"],
        "six_vote_completeness": cfg["six_vote_completeness"],
        "complete_only_agreement": cfg["complete_only_agreement"],
        "hybrid_policy": cfg["hybrid_policy"],
        "denominators_and_metrics": cfg["denominators_and_metrics"],
        "current_180_boundary": cfg["current_180_boundary"],
        "future_sequence": cfg["future_sequence"],
        "authorization": cfg["authorization"],
        "evidence_boundary": boundary,
    }
    manifest_bytes = canonical(manifest)
    report = f"""# P1-v3 pair-level successor protocol freeze

## Decision

The successor contract is frozen offline. GPT-5.4 Nano, whole-graph calls and six balanced prompts remain fixed; evidence packets, retries and model changes are forbidden.

The model has exactly three statuses: `DIRECTED`, `NO_DIRECT_DIRECTION_EVIDENCE` and `PROCESSING_UNCERTAIN`. Validation is pair-local. Invalid schema, mapping, quote or false-no-evidence judgments abstain only that pair and can never be converted into a valid undetermined vote.

## Six-vote contract

- `COMPLETE`: 6/6 valid pair judgments; only this group receives the frozen VERY_HIGH/HIGH/MEDIUM/UNCERTAIN/CONFLICT agreement labels.
- `NEAR_COMPLETE`: 5/6 valid; diagnostic only and remains undirected.
- `INCOMPLETE`: at most 4/6 valid; abstains and remains undirected.

VERY_HIGH and HIGH are semantic candidates, not automatically published directions. Independent calibration, statistical veto and global graph validity remain mandatory. Closure-derived directions are reported as `closure_propagated`, never as `semantic_selected`.

## Evidence and execution boundary

The existing 180 responses/957 pair records are development diagnostics only. They cannot support scientific claims, model/prompt ranking, thresholds or gates. This checkpoint performed zero rescoring, synthetic generation, API calls, BOSS/Bootstrap fits or cohort access.

Next: `{cfg['authorization']['next_action']}`. That successor must build independent production/reference validators and a synthetic conformance suite offline before any rescoring or live execution.
""".encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_pair_level_successor_protocol_audit.v1",
        "task": cfg["task"], "status": "PASS_PROTOCOL_FROZEN_EXECUTION_FORBIDDEN",
        "checks": {
            "three_model_statuses_frozen": True, "validator_precedence_frozen": True,
            "pair_local_abstention_frozen": True, "six_vote_completeness_frozen": True,
            "complete_only_agreement_frozen": True, "hybrid_provenance_frozen": True,
            "all_denominators_frozen": True, "current_pilot_diagnostic_only": True,
            "model_unchanged": True, "evidence_packets_forbidden": True,
        },
        "counts": boundary,
        "outputs": [
            {"path": cfg["outputs"]["protocol_manifest"], "sha256": hashlib.sha256(manifest_bytes).hexdigest().upper(), "bytes": len(manifest_bytes)},
            {"path": cfg["outputs"]["report"], "sha256": hashlib.sha256(report).hexdigest().upper(), "bytes": len(report)},
        ],
        "implementation": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())},
        "next_action": cfg["authorization"]["next_action"],
    }
    return manifest_bytes, canonical(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest, audit, report = build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    outputs = ((ROOT / cfg["outputs"]["protocol_manifest"], manifest),
               (ROOT / cfg["outputs"]["audit"], audit),
               (ROOT / cfg["outputs"]["report"], report))
    if args.check:
        for path, body in outputs:
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("pair-level successor protocol reproduces byte-for-byte; execution remains forbidden")
        return 0
    for path, body in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print("pair-level successor protocol frozen offline; no execution authorized")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
