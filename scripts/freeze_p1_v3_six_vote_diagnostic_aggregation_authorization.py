from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_six_vote_diagnostic_aggregation_authorization.yaml"
SCHEMA = ROOT / "schemas/p1_v3_six_vote_diagnostic_aggregation_authorization_v1.schema.json"
AUTH = ROOT / "data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization_audit.json"
REPORT = ROOT / "reports/p1_v3_six_vote_diagnostic_aggregation_authorization.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(obj: object) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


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
        ("parent", (("rescore_records", "rescore_records_sha256"),
                    ("rescore_audit", "rescore_audit_sha256"),
                    ("rescore_config", "rescore_config_sha256"),
                    ("validator_conformance_audit", "validator_conformance_audit_sha256"))),
        ("aggregator", (("implementation", "implementation_sha256"),)),
    ):
        for path_key, hash_key in pairs:
            deps.append(dependency(cfg[section][path_key], cfg[section][hash_key]))

    records = [json.loads(line) for line in (ROOT / cfg["parent"]["rescore_records"]).read_text(encoding="utf-8").splitlines()]
    inventory = cfg["frozen_inventory"]
    if len(records) != inventory["source_pair_records"]:
        raise RuntimeError("source pair-record count drift")
    v4 = [row for row in records if row["v4_applicable"]]
    legacy = [row for row in records if not row["v4_applicable"]]
    if len(v4) != inventory["v4_pair_records"] or len(legacy) != inventory["legacy_A1_records_excluded"]:
        raise RuntimeError("v4/legacy boundary drift")
    if any(row["validator_status"] != "LEGACY_A1_NOT_V4_APPLICABLE" for row in legacy):
        raise RuntimeError("legacy exclusion status drift")

    keys = tuple(cfg["grouping_key"])
    groups: dict[tuple[object, ...], list[dict]] = defaultdict(list)
    for row in v4:
        groups[tuple(row[key] for key in keys)].append(row)
    expected_prompts = set(cfg["aggregator"]["intended_prompts"])
    if len(groups) != inventory["six_vote_groups"]:
        raise RuntimeError("six-vote group count drift")
    if any(len(rows) != inventory["records_per_group"] for rows in groups.values()):
        raise RuntimeError("a group does not contain six vote opportunities")
    if any({row["prompt_identity"] for row in rows} != expected_prompts for rows in groups.values()):
        raise RuntimeError("a group does not contain exact P1-P6 identities")
    branch_counts = Counter(key[0] for key in groups)
    story_index = keys.index("story_variant")
    story_counts = Counter(key[story_index] for key in groups)
    if dict(branch_counts) != inventory["branch_groups"] or dict(story_counts) != inventory["story_groups"]:
        raise RuntimeError("registered group strata drift")
    life = cfg["lifecycle"]
    if not life["explicit_user_authorization"] or life["automatic_execution"] or life["aggregation_started"]:
        raise RuntimeError("authorization lifecycle invalid")

    authorization = {
        **cfg["authorized_operation"],
        "authorization_status": "eligible_waiting_for_separate_offline_aggregation_order",
        "automatic_execution": False, "aggregation_started": False,
        "separate_execution_order_required": True, "next_action": life["next_action"],
    }
    auth = {
        "schema_version": "fourgraph.p1_v3_six_vote_diagnostic_aggregation_authorization.v1",
        "task": cfg["task"], "status": "AUTHORIZED_WAITING_FOR_SEPARATE_OFFLINE_AGGREGATION",
        "inventory": {"source_pair_records": len(records), "v4_pair_records": len(v4),
                      "legacy_A1_records_excluded": len(legacy), "six_vote_groups": len(groups),
                      "records_per_group": 6, "branch_groups": dict(sorted(branch_counts.items())),
                      "story_groups": dict(sorted(story_counts.items())),
                      "exact_prompt_set": sorted(expected_prompts)},
        "rules": cfg["frozen_rules"], "denominators": cfg["diagnostic_denominators"],
        "authorization": authorization,
        "evidence_boundary": {"groups_aggregated": 0, "directions_published": 0,
                              "oracle_records_read": 0, "api_calls": 0,
                              "boss_or_bootstrap_fits": 0, "cohort_scenes_materialized": 0,
                              "holdout_accessed": False},
        "dependencies": [{"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "bytes": CONFIG.stat().st_size, "sha256": digest(CONFIG)},
                         {"path": str(SCHEMA.relative_to(ROOT)).replace("\\", "/"), "bytes": SCHEMA.stat().st_size, "sha256": digest(SCHEMA)},
                         *deps],
        "verdict": {"diagnostic_aggregation_eligible": True,
                    "diagnostic_aggregation_executed": False,
                    "scientific_claim_or_direction_publication_authorized": False,
                    "next_action": life["next_action"]},
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_six_vote_diagnostic_aggregation_authorization_audit.v1",
        "task": cfg["task"], "status": "PASS_AUTHORIZATION_CHECKPOINT_AGGREGATION_NOT_STARTED",
        "inventory_checks": {"exact_957_records": True, "exact_864_v4_records": True,
                             "exact_93_legacy_excluded": True, "exact_144_groups": True,
                             "all_groups_have_P1_to_P6": True,
                             "branch_groups": dict(sorted(branch_counts.items())),
                             "story_groups": dict(sorted(story_counts.items()))},
        "frozen_boundaries": {"complete_only_agreement": True,
                              "invalid_vote_not_valid_abstention": True,
                              "candidate_not_published_direction": True,
                              "BC_and_NONEDGE_denominators_separate": True,
                              "A1_excluded": True},
        "evidence_boundary": auth["evidence_boundary"],
        "authorization": {"eligible": True, "automatic_execution": False,
                          "aggregation_started": False, "next_action": life["next_action"]},
        "authorization_manifest_sha256": hashlib.sha256(encoded(auth)).hexdigest().upper(),
    }
    report = """# P1-v3 six-vote diagnostic aggregation — Authorization checkpoint

Status: **PASS_AUTHORIZATION_CHECKPOINT_AGGREGATION_NOT_STARTED**.

The frozen 957-record artifact contains 864 validator-v4 records that form exactly 144 groups with one P1–P6 opportunity each: 117 B/C groups and 27 non-edge diagnostic groups. The 93 legacy A1 records are excluded because they are not six-vote validator-v4 observations.

A later, separate offline execution may calculate COMPLETE/NEAR_COMPLETE/INCOMPLETE, complete-only agreement, B/C semantic-candidate coverage and the separate non-edge candidate rate. It may not use Oracle, score direction accuracy, publish/apply a direction, run closure/Hybrid, select a threshold, call an API, run BOSS, generate a cohort or access holdout data.
""".encode("utf-8")
    return encoded(auth), encoded(audit), report


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = dict(zip((AUTH, AUDIT, REPORT), build()))
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("six-vote diagnostic aggregation authorization reproduces byte-for-byte; groups aggregated=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        print("six-vote diagnostic aggregation eligible; 144 groups inventoried; aggregation not started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
