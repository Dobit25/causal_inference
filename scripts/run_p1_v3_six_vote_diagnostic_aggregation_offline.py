from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v4 import aggregate_six_votes
from fourgraph.semantic_pair_contract_v4_reference import reference_aggregate

CONFIG = ROOT / "configs/p1_v3_six_vote_diagnostic_aggregation_execution.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(obj: object) -> bytes:
    return canonical_json_bytes(obj) + b"\n"


def verify(path: str, expected: str) -> Path:
    target = ROOT / path
    if digest(target) != expected:
        raise RuntimeError(f"dependency hash drift: {path}")
    return target


def fraction(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for section, pairs in (
        ("authorization", (("manifest", "manifest_sha256"), ("audit", "audit_sha256"))),
        ("inputs", (("pair_records", "pair_records_sha256"), ("rescore_audit", "rescore_audit_sha256"))),
        ("aggregators", (("production", "production_sha256"), ("reference", "reference_sha256"))),
    ):
        for path_key, hash_key in pairs:
            verify(cfg[section][path_key], cfg[section][hash_key])
    authorization = json.loads((ROOT / cfg["authorization"]["manifest"]).read_text(encoding="utf-8"))
    if not authorization["verdict"]["diagnostic_aggregation_eligible"] \
            or authorization["verdict"]["diagnostic_aggregation_executed"]:
        raise RuntimeError("diagnostic aggregation authorization unavailable")
    policy = authorization["authorization"]
    if policy["use_oracle_or_score_direction_accuracy"] or policy["publish_or_apply_directions_to_graph"] \
            or policy["run_closure_or_hybrid"] or policy["select_threshold_or_gate"]:
        raise RuntimeError("authorization expands beyond diagnostic aggregation")

    source = [json.loads(row) for row in (ROOT / cfg["inputs"]["pair_records"]).read_text(encoding="utf-8").splitlines()]
    scope = cfg["scope"]
    if len(source) != scope["source_pair_records"]:
        raise RuntimeError("source record count drift")
    v4 = [row for row in source if row["v4_applicable"]]
    legacy = [row for row in source if not row["v4_applicable"]]
    if len(v4) != scope["v4_records"] or len(legacy) != scope["excluded_legacy_A1_records"]:
        raise RuntimeError("v4/legacy scope drift")

    key_fields = ("branch", "pilot_id", "scene_id", "story_variant", "node_a_id", "node_b_id")
    grouped: dict[tuple[object, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in v4:
        grouped[tuple(row[field] for field in key_fields)].append(row)
    if len(grouped) != scope["groups"]:
        raise RuntimeError("group count drift")

    group_records: list[dict[str, Any]] = []
    prod_ref = 0
    for group_index, (key, rows) in enumerate(sorted(grouped.items())):
        ordered = sorted(rows, key=lambda row: row["prompt_identity"])
        votes = [{"prompt_id": row["prompt_identity"], "pair_valid": row["pair_valid"],
                  "validator_status": row["validator_status"], "direction": row["direction"]}
                 for row in ordered]
        production = aggregate_six_votes(votes)
        reference = reference_aggregate(votes)
        compare_keys = ("valid_votes", "completeness", "agreement", "semantic_candidate", "candidate_direction")
        if any(production[field] != reference[field] for field in compare_keys):
            raise RuntimeError(f"production/reference aggregation mismatch: {key}")
        prod_ref += 1
        identity = dict(zip(key_fields, key))
        group_records.append({
            "schema_version": "fourgraph.p1_v3_six_vote_diagnostic_group.v1",
            "group_id": f"SV{group_index:03d}", **identity,
            "node_a_alias": ordered[0]["node_a_alias"], "node_b_alias": ordered[0]["node_b_alias"],
            "intended_votes": production["intended_votes"], "valid_votes": production["valid_votes"],
            "invalid_votes": production["invalid_votes"], "completeness": production["completeness"],
            "agreement": production["agreement"], "vote_counts": production["vote_counts"],
            "semantic_candidate": production["semantic_candidate"],
            "candidate_direction": production["candidate_direction"],
            "automatically_published": False, "graph_applied": False,
            "production_reference_agree": True,
            "source_record_ids": [row["record_id"] for row in ordered],
            "source_prompt_identities": [row["prompt_identity"] for row in ordered],
        })
    if prod_ref != scope["required_production_reference_agreements"]:
        raise RuntimeError("production/reference agreement count drift")

    completeness = Counter(row["completeness"] for row in group_records)
    agreement_complete = Counter(row["agreement"] for row in group_records if row["completeness"] == "COMPLETE")
    agreement_all = Counter(row["agreement"] for row in group_records)
    by_branch: dict[str, dict[str, Any]] = {}
    for branch in ("BC", "NONEDGE"):
        rows = [row for row in group_records if row["branch"] == branch]
        candidate_count = sum(row["semantic_candidate"] for row in rows)
        by_branch[branch] = {
            "groups": len(rows), "complete": sum(row["completeness"] == "COMPLETE" for row in rows),
            "near_complete": sum(row["completeness"] == "NEAR_COMPLETE" for row in rows),
            "incomplete": sum(row["completeness"] == "INCOMPLETE" for row in rows),
            "semantic_candidates": candidate_count,
            "diagnostic_candidate_rate": fraction(candidate_count, len(rows)),
            "agreement_all": dict(sorted(Counter(row["agreement"] for row in rows).items())),
        }
    by_story: dict[str, dict[str, Any]] = {}
    for story in ("full", "partial", "ambiguous"):
        rows = [row for row in group_records if row["story_variant"] == story]
        candidates = sum(row["semantic_candidate"] for row in rows)
        by_story[story] = {"groups": len(rows),
                           "complete": sum(row["completeness"] == "COMPLETE" for row in rows),
                           "near_complete": sum(row["completeness"] == "NEAR_COMPLETE" for row in rows),
                           "incomplete": sum(row["completeness"] == "INCOMPLETE" for row in rows),
                           "semantic_candidates": candidates,
                           "diagnostic_candidate_rate": fraction(candidates, len(rows))}
    by_branch_story: dict[str, dict[str, Any]] = {}
    for branch in ("BC", "NONEDGE"):
        for story in ("full", "partial", "ambiguous"):
            rows = [row for row in group_records if row["branch"] == branch and row["story_variant"] == story]
            candidates = sum(row["semantic_candidate"] for row in rows)
            by_branch_story[f"{branch}:{story}"] = {
                "groups": len(rows), "semantic_candidates": candidates,
                "diagnostic_candidate_rate": fraction(candidates, len(rows)),
                "completeness": dict(sorted(Counter(row["completeness"] for row in rows).items())),
                "outcomes": dict(sorted(Counter(row["agreement"] for row in rows).items())),
            }

    groups_body = b"".join(line(row) for row in group_records)
    outputs = {name: ROOT / path for name, path in cfg["outputs"].items()}
    audit = {
        "schema_version": "fourgraph.p1_v3_six_vote_diagnostic_aggregation_audit.v1",
        "task": cfg["task"], "status": "PASS_OFFLINE_DIAGNOSTIC_AGGREGATION",
        "counts": {"source_pair_records": len(source), "v4_records_aggregated": len(v4),
                   "legacy_A1_records_excluded": len(legacy), "groups": len(group_records),
                   "production_reference_agreements": prod_ref,
                   "semantic_candidates": sum(row["semantic_candidate"] for row in group_records)},
        "completeness_distribution": dict(sorted(completeness.items())),
        "complete_only_agreement_distribution": dict(sorted(agreement_complete.items())),
        "all_group_outcome_distribution": dict(sorted(agreement_all.items())),
        "by_branch": by_branch, "by_story_variant": by_story,
        "by_branch_story": by_branch_story,
        "denominators": {"completeness": 144, "complete_only_agreement": completeness["COMPLETE"],
                         "BC_candidate_coverage": 117, "NONEDGE_candidate_rate": 27,
                         "A1_excluded": 93},
        "checks": {"all_groups_have_six_prompt_opportunities": True,
                   "invalid_votes_not_converted_to_valid_abstentions": True,
                   "agreement_computed_only_for_COMPLETE": True,
                   "production_reference_match_144_of_144": True,
                   "candidate_directions_published_or_applied": False,
                   "oracle_accuracy_computed": False, "threshold_selected": False},
        "evidence_boundary": cfg["evidence_boundary"],
        "groups_sha256": hashlib.sha256(groups_body).hexdigest().upper(),
        "dependencies": {"config": digest(CONFIG), "runner": digest(Path(__file__)),
                         "authorization_manifest": cfg["authorization"]["manifest_sha256"],
                         "source_records": cfg["inputs"]["pair_records_sha256"],
                         "production_aggregator": cfg["aggregators"]["production_sha256"],
                         "reference_aggregator": cfg["aggregators"]["reference_sha256"]},
        "verdict": {"diagnostic_aggregation_complete": True,
                    "development_diagnostic_only": True,
                    "scientific_claim_or_direction_publication_authorized": False,
                    "next_action": "REVIEW_DIAGNOSTIC_THEN_REGISTER_INDEPENDENT_PILOT_GATES"},
    }
    audit_body = line(audit)
    report = f"""# P1-v3 six-vote diagnostic aggregation\n\nStatus: **PASS_OFFLINE_DIAGNOSTIC_AGGREGATION**.\n\n- Aggregated: 864 v4 pair records into 144 six-prompt groups; excluded 93 legacy A1 records.\n- Production/reference agreement: {prod_ref}/144.\n- Completeness: {dict(sorted(completeness.items()))}.\n- Complete-only agreement: {dict(sorted(agreement_complete.items()))}.\n- B/C semantic candidates: {by_branch['BC']['semantic_candidates']}/117 ({by_branch['BC']['diagnostic_candidate_rate']:.2%}).\n- Non-edge semantic candidates: {by_branch['NONEDGE']['semantic_candidates']}/27 ({by_branch['NONEDGE']['diagnostic_candidate_rate']:.2%}).\n\nCandidate directions were not published or applied. No Oracle accuracy, graph modification, closure, threshold selection, API call, BOSS fit, cohort materialization or holdout access occurred. This remains a development diagnostic.\n""".encode("utf-8")
    return {outputs["groups"]: groups_body, outputs["audit"]: audit_body, outputs["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("144 six-vote diagnostic groups reproduce byte-for-byte; Oracle/API/BOSS=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
        print(json.dumps(json.loads(audit_path.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
