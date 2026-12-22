from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_pair_level_rescore_180_authorization.yaml"
SCHEMA = ROOT / "schemas/p1_v3_pair_level_rescore_180_authorization_v1.schema.json"
AUTH = ROOT / "data/manifests/p1_v3_pair_level_rescore_180_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pair_level_rescore_180_authorization_audit.json"
REPORT = ROOT / "reports/p1_v3_pair_level_rescore_180_authorization.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(obj: object) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def story_bundle(glob: str) -> tuple[list[Path], str]:
    files = sorted(ROOT.glob(glob))
    payload = "".join(
        f"{path.relative_to(ROOT).as_posix()}\0{digest(path)}\n" for path in files
    ).encode("utf-8")
    return files, hashlib.sha256(payload).hexdigest().upper()


def dependency(path: str, expected: str) -> dict[str, object]:
    target = ROOT / path
    actual = digest(target)
    if actual != expected:
        raise RuntimeError(f"dependency hash drift: {path}")
    return {"path": path, "bytes": target.stat().st_size, "sha256": actual}


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    deps = []
    for section, pairs in (
        ("parent", (("protocol_manifest", "protocol_manifest_sha256"),
                    ("protocol_audit", "protocol_audit_sha256"),
                    ("v4_conformance_audit", "v4_conformance_audit_sha256"),
                    ("execution_audit", "execution_audit_sha256"),
                    ("execution_scores", "execution_scores_sha256"))),
        ("frozen_inputs", (("raw_responses", "raw_responses_sha256"),
                           ("statistical_fits", "statistical_fits_sha256"),
                           ("live_preflight", "live_preflight_sha256"),
                           ("source_runner", "source_runner_sha256"),
                           ("source_module", "source_module_sha256"))),
        ("branch_aware_policy", (("v4_validator", "v4_validator_sha256"),
                                 ("v4_reference", "v4_reference_sha256"))),
    ):
        for path_key, hash_key in pairs:
            deps.append(dependency(cfg[section][path_key], cfg[section][hash_key]))
    files, stories_hash = story_bundle(cfg["frozen_inputs"]["story_glob"])
    if len(files) != cfg["frozen_inputs"]["story_file_count"] or stories_hash != cfg["frozen_inputs"]["story_bundle_sha256"]:
        raise RuntimeError("public-story bundle drift")

    # This is inventory only: no validator is invoked and no score is produced.
    raw_path = ROOT / cfg["frozen_inputs"]["raw_responses"]
    rows = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    schemas: Counter[str] = Counter()
    items: Counter[str] = Counter()
    for row in rows:
        payload = json.loads(row["raw_text"])
        schema = str(payload.get("schema_version"))
        schemas[schema] += 1
        records = payload.get("judgments", payload.get("preferences", []))
        if not isinstance(records, list):
            raise RuntimeError("raw response items are not a list")
        items[schema] += len(records)
    inventory = cfg["inventory"]
    if len(rows) != inventory["responses"] or sum(items.values()) != inventory["pair_opportunities"]:
        raise RuntimeError("raw inventory count drift")
    if schemas != Counter(inventory["schema_counts"]):
        raise RuntimeError(f"raw schema inventory drift: {schemas}")
    if items["fourgraph.semantic_whole_graph_response.v3"] != inventory["v4_applicable_pairs"]:
        raise RuntimeError("v4 pair opportunity count drift")
    if items["fourgraph.p1_semantic_preferences_response.v1"] != inventory["legacy_A1_pairs"]:
        raise RuntimeError("legacy A1 pair opportunity count drift")
    if inventory["v4_applicable_pairs"] + inventory["legacy_A1_pairs"] != inventory["pair_opportunities"]:
        raise RuntimeError("branch-aware pair arithmetic mismatch")
    life = cfg["lifecycle"]
    if not life["explicit_user_authorization"] or life["automatic_execution"] or life["execution_started"]:
        raise RuntimeError("authorization lifecycle is invalid")

    story_deps = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": digest(p)} for p in files]
    scope = {
        "responses_in_inventory": 180,
        "pair_records_to_emit_in_future_execution": 957,
        "v4_applicable": {"responses": 162, "pairs": 864, "branches": ["B_C", "NONEDGE"]},
        "legacy_not_v4_applicable": {"responses": 18, "pairs": 93, "branch": "A1"},
        "A1_excluded_from_v4_validity_denominator": True,
        "scientific_role": "development_diagnostic_only",
    }
    authorization = {
        **cfg["authorized_operation"],
        "authorization_status": "eligible_waiting_for_separate_offline_execution_order",
        "automatic_execution": False,
        "execution_started": False,
        "separate_execution_order_required": True,
        "next_action": life["next_action"],
    }
    auth = {
        "schema_version": "fourgraph.p1_v3_pair_level_rescore_180_authorization.v1",
        "task": cfg["task"], "status": "AUTHORIZED_WAITING_FOR_SEPARATE_OFFLINE_EXECUTION",
        "scope": scope,
        "inputs": [{"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "bytes": CONFIG.stat().st_size, "sha256": digest(CONFIG)},
                   {"path": str(SCHEMA.relative_to(ROOT)).replace("\\", "/"), "bytes": SCHEMA.stat().st_size, "sha256": digest(SCHEMA)},
                   *deps, *story_deps],
        "authorization": authorization,
        "evidence_boundary": {"raw_inventory_read_only": True, "responses_validated": 0,
                              "pair_records_scored": 0, "api_calls": 0,
                              "boss_or_bootstrap_fits": 0, "cohort_scenes_materialized": 0,
                              "holdout_accessed": False},
        "verdict": {"offline_rescore_eligible": True, "offline_rescore_executed": False,
                    "all_957_pairs_claimed_as_v4": False,
                    "reason": "93_A1_pairs_use_legacy_probability_schema_and_cannot_be_coerced_into_v4",
                    "next_action": life["next_action"]},
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_pair_level_rescore_180_authorization_audit.v1",
        "task": cfg["task"], "status": "PASS_AUTHORIZATION_CHECKPOINT_EXECUTION_NOT_STARTED",
        "inventory": {"responses": len(rows), "pair_opportunities": sum(items.values()),
                      "schema_response_counts": dict(sorted(schemas.items())),
                      "schema_pair_counts": dict(sorted(items.items()))},
        "branch_aware_boundary": scope,
        "checks": {"all_dependency_hashes_match": True, "story_bundle_files": len(files),
                   "story_bundle_hash_matches": True, "v4_conformance_passed": True,
                   "cross_schema_coercion_forbidden": True, "future_output_exactly_957": True},
        "evidence_boundary": auth["evidence_boundary"],
        "authorization": {"offline_rescore_eligible": True, "execution_started": False,
                          "automatic_execution": False, "api_or_statistical_execution_authorized": False,
                          "next_action": life["next_action"]},
        "authorization_manifest_sha256": hashlib.sha256(encoded(auth)).hexdigest().upper(),
    }
    report = """# P1-v3 pair-level re-score 180 — Authorization checkpoint

Status: **PASS_AUTHORIZATION_CHECKPOINT_EXECUTION_NOT_STARTED**.

The frozen cache contains 180 responses and 957 pair opportunities. A read-only inventory found two incompatible source schemas: 162 cause/effect responses containing 864 pairs are eligible for validator v4, while 18 A1 probability responses containing 93 pairs are not v4-compatible. Future execution must emit all 957 records, mark the 93 A1 records `LEGACY_A1_NOT_V4_APPLICABLE`, and exclude them from the v4 validity denominator. Cross-schema coercion and raw-response mutation are forbidden.

This checkpoint authorizes a later, separate offline execution only. It performed zero validation/scoring, zero API calls, zero BOSS/Bootstrap fits, no cohort materialization and no holdout access. Six-vote aggregation, Oracle accuracy, gate selection and scientific claims remain unauthorized.
""".encode("utf-8")
    return encoded(auth), encoded(audit), report


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = dict(zip((AUTH, AUDIT, REPORT), build()))
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("pair-level 180-response offline rescore authorization reproduces byte-for-byte; scoring not started")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        print("offline rescore eligible; 180 responses inventoried; 0 responses scored; separate execution order required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
