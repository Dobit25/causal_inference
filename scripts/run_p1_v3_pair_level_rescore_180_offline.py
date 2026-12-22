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

from fourgraph.comparison_runtime_pilot import (
    build_pilot_stability_candidates, common_union_edges, deterministic_nonedge_sample,
)
from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.p1_stories import assign_aliases
from fourgraph.partial_graph import PartialGraph
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v4 import (
    RESPONSE_SCHEMA, normalize_legacy_status, validate_response_by_pair,
)
from fourgraph.semantic_pair_contract_v4_reference import reference_validate

CONFIG = ROOT / "configs/p1_v3_pair_level_rescore_180_execution.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(obj: object) -> bytes:
    return canonical_json_bytes(obj) + b"\n"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines() if row.strip()]


def stable_pairs(edges: tuple[tuple[str, str], ...], aliases: dict[str, str]) -> tuple[StablePair, ...]:
    return tuple(StablePair(f"pair_{i:03d}", aliases[a], aliases[b], a, b)
                 for i, (a, b) in enumerate(sorted(edges), 1))


def invalid_reason(status: str) -> str | None:
    return {
        "VALID": None,
        "INVALID_SCHEMA": "record_missing_duplicate_unknown_or_wrong_typed",
        "INVALID_MAPPING": "cause_effect_not_exactly_the_requested_public_pair",
        "INVALID_QUOTE": "evidence_quote_missing_nonexact_or_contradictory",
        "INVALID_FALSE_NO_EVIDENCE": "model_reported_no_direct_evidence_but_public_story_contains_direct_pair_clause",
    }[status]


def verify(path: str, expected: str) -> Path:
    target = ROOT / path
    if digest(target) != expected:
        raise RuntimeError(f"dependency hash drift: {path}")
    return target


def reconstruct_context(cfg: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    preflight = yaml.safe_load((ROOT / cfg["inputs"]["live_preflight"]).read_text(encoding="utf-8"))
    story_cfg = yaml.safe_load((ROOT / cfg["inputs"]["story_config"]).read_text(encoding="utf-8"))
    fits = read_jsonl(ROOT / cfg["inputs"]["statistical_fits"])
    by_pilot: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in fits:
        by_pilot[row["pilot_id"]].append(row)
    scene_by_pilot = {row["pilot_id"]: row["scene_id"] for row in preflight["pilot"]["exact_plans"]}
    contexts: dict[str, dict[str, Any]] = {}
    for pilot_id, rows in sorted(by_pilot.items()):
        single_rows = [row for row in rows if row["kind"] == "single"]
        bootstrap_rows = sorted((row for row in rows if row["kind"] == "bootstrap"), key=lambda row: row["repetition"])
        if len(single_rows) != 1 or len(bootstrap_rows) != 30:
            raise RuntimeError(f"frozen statistical cache incomplete: {pilot_id}")
        single = PartialGraph.build(**single_rows[0]["graph"])
        graphs = [PartialGraph.build(**row["graph"]) for row in bootstrap_rows]
        _, candidates = build_pilot_stability_candidates(scene_by_pilot[pilot_id], single.nodes, graphs)
        aliases = dict(assign_aliases(single.nodes, story_cfg["aliases"]["lexicon"],
                                      int(story_cfg["randomness"]["master_seed"]), pilot_id))
        if pilot_id in preflight["pilot"]["primary_semantic_scene_ids"]:
            edges = common_union_edges(single, candidates)
            kind = "BC"
        elif pilot_id in preflight["pilot"]["nonedge_diagnostic_scene_ids"]:
            edges = deterministic_nonedge_sample(single.nodes, single, candidates)
            kind = "NONEDGE"
        else:
            raise RuntimeError("pilot identity has no semantic role")
        contexts[pilot_id] = {"single": single, "aliases": aliases,
                              "pairs": stable_pairs(edges, aliases), "kind": kind}
    return contexts, scene_by_pilot


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for section, pairs in (
        ("authorization", (("manifest", "manifest_sha256"), ("audit", "audit_sha256"))),
        ("inputs", (("raw_responses", "raw_responses_sha256"),
                    ("statistical_fits", "statistical_fits_sha256"),
                    ("live_preflight", "live_preflight_sha256"),
                    ("story_config", "story_config_sha256"))),
        ("validators", (("production", "production_sha256"), ("reference", "reference_sha256"))),
    ):
        for path_key, hash_key in pairs:
            verify(cfg[section][path_key], cfg[section][hash_key])
    auth = json.loads((ROOT / cfg["authorization"]["manifest"]).read_text(encoding="utf-8"))
    if not auth["verdict"]["offline_rescore_eligible"] or auth["verdict"]["offline_rescore_executed"]:
        raise RuntimeError("offline rescore authorization unavailable")
    if auth["authorization"]["api_calls"] or auth["authorization"]["boss_or_bootstrap_execution"]:
        raise RuntimeError("authorization boundary unexpectedly permits live/statistical work")

    contexts, scene_by_pilot = reconstruct_context(cfg)
    raw_rows = read_jsonl(ROOT / cfg["inputs"]["raw_responses"])
    output: list[dict[str, Any]] = []
    prod_ref = 0
    response_all_valid = Counter()
    v4_statuses: Counter[str] = Counter()
    status_by_kind: dict[str, Counter[str]] = defaultdict(Counter)
    status_by_story: dict[str, Counter[str]] = defaultdict(Counter)

    for source_index, raw in enumerate(raw_rows):
        parts = raw["call_id"].split(":")
        pilot_id, story_variant, kind = parts[:3]
        prompt_id = parts[3] if len(parts) == 4 else "A1"
        scene_id = scene_by_pilot[pilot_id]
        story_path = ROOT / f"results/raw/p1_v3_comparison_runtime_cost_pilot/scenes/{pilot_id}/story_{story_variant}.json"
        story_record = json.loads(story_path.read_text(encoding="utf-8"))
        story = story_record["builder_input"]["story"]
        story_sha = hashlib.sha256(story.encode("utf-8")).hexdigest().upper()
        response_sha = hashlib.sha256(raw["raw_text"].encode("utf-8")).hexdigest().upper()
        parsed = json.loads(raw["raw_text"])
        context = contexts[pilot_id]

        if kind == "A1":
            preferences = parsed.get("preferences")
            if parsed.get("schema_version") != "fourgraph.p1_semantic_preferences_response.v1" or not isinstance(preferences, list):
                raise RuntimeError("legacy A1 response schema drift")
            alias_to_node = {alias: node for node, alias in context["aliases"].items()}
            expected = {tuple(sorted((context["aliases"][a], context["aliases"][b]))) for a, b in context["single"].undirected}
            seen = set()
            for pair_index, row in enumerate(preferences, 1):
                left, right = row["left"], row["right"]
                seen.add(tuple(sorted((left, right))))
                node_a, node_b = sorted((alias_to_node[left], alias_to_node[right]))
                alias_a, alias_b = context["aliases"][node_a], context["aliases"][node_b]
                output.append({
                    "schema_version": "fourgraph.p1_v3_pair_level_v4_rescore_record.v1",
                    "record_id": f"R{len(output):04d}", "source_response_index": source_index,
                    "source_call_id": raw["call_id"], "source_response_sha256": response_sha,
                    "branch": "A1", "pilot_id": pilot_id, "scene_id": scene_id,
                    "story_variant": story_variant, "prompt_identity": prompt_id,
                    "story_sha256": story_sha, "pair_id": f"legacy_pair_{pair_index:03d}",
                    "node_a_id": node_a, "node_b_id": node_b,
                    "node_a_alias": alias_a, "node_b_alias": alias_b,
                    "raw_model_status": "LEGACY_PROBABILITY_PREFERENCE",
                    "model_status": "LEGACY_PROBABILITY_PREFERENCE",
                    "validator_status": "LEGACY_A1_NOT_V4_APPLICABLE",
                    "v4_applicable": False, "pair_valid": None,
                    "direction": None, "cause": None, "effect": None, "evidence_quote": None,
                    "legacy_probability_left_causes_right": row["probability_left_causes_right"],
                    "legacy_evidence_text": row["evidence"],
                    "invalid_reason": "legacy_probability_schema_not_v4_applicable",
                    "production_reference_agree": None,
                })
            if seen != expected:
                raise RuntimeError("legacy A1 preference coverage drift")
            continue

        if kind not in {"BC", "NONEDGE"} or prompt_id not in {f"P{i}" for i in range(1, 7)}:
            raise RuntimeError("unexpected v4 source identity")
        pairs = context["pairs"]
        candidate = {"schema_version": RESPONSE_SCHEMA, "judgments": parsed.get("judgments")}
        production = validate_response_by_pair(candidate, pairs, story)
        grouped: dict[str, list[object]] = defaultdict(list)
        for row in parsed.get("judgments", []) if isinstance(parsed.get("judgments"), list) else []:
            if isinstance(row, dict) and isinstance(row.get("pair_id"), str):
                grouped[row["pair_id"]].append(row)
        if len(production["pairs"]) != len(pairs):
            raise RuntimeError("production validator pair cardinality drift")
        response_all_valid[kind] += int(production["response_valid"])
        for pair, prod in zip(pairs, production["pairs"]):
            candidates = grouped.get(pair.pair_id, [])
            raw_judgment = candidates[0] if len(candidates) == 1 else {}
            ref = reference_validate(raw_judgment, pair.public_record(), story)
            comparison = (prod["pair_valid"], prod["validator_status"], prod["direction"])
            reference_comparison = (ref["pair_valid"], ref["validator_status"], ref["direction"])
            if comparison != reference_comparison:
                raise RuntimeError(f"production/reference mismatch: {raw['call_id']}:{pair.pair_id}")
            prod_ref += 1
            validator_status = str(prod["validator_status"])
            v4_statuses[validator_status] += 1
            status_by_kind[kind][validator_status] += 1
            status_by_story[story_variant][validator_status] += 1
            raw_status = raw_judgment.get("status") if isinstance(raw_judgment, dict) else None
            output.append({
                "schema_version": "fourgraph.p1_v3_pair_level_v4_rescore_record.v1",
                "record_id": f"R{len(output):04d}", "source_response_index": source_index,
                "source_call_id": raw["call_id"], "source_response_sha256": response_sha,
                "branch": kind, "pilot_id": pilot_id, "scene_id": scene_id,
                "story_variant": story_variant, "prompt_identity": prompt_id,
                "story_sha256": story_sha, "pair_id": pair.pair_id,
                "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                "node_a_alias": pair.node_a_alias, "node_b_alias": pair.node_b_alias,
                "raw_model_status": raw_status,
                "model_status": normalize_legacy_status(raw_status),
                "validator_status": validator_status,
                "v4_applicable": True, "pair_valid": bool(prod["pair_valid"]),
                "direction": prod["direction"],
                "cause": raw_judgment.get("cause") if isinstance(raw_judgment, dict) else None,
                "effect": raw_judgment.get("effect") if isinstance(raw_judgment, dict) else None,
                "evidence_quote": raw_judgment.get("evidence_quote") if isinstance(raw_judgment, dict) else None,
                "legacy_probability_left_causes_right": None, "legacy_evidence_text": None,
                "invalid_reason": invalid_reason(validator_status),
                "production_reference_agree": True,
            })

    scope = cfg["scope"]
    if len(raw_rows) != scope["responses"] or len(output) != scope["output_pair_records"]:
        raise RuntimeError("execution cardinality mismatch")
    if prod_ref != scope["required_production_reference_agreements"]:
        raise RuntimeError("production/reference agreement count mismatch")
    if sum(row["v4_applicable"] for row in output) != scope["v4_pairs"]:
        raise RuntimeError("v4 scope count mismatch")
    if sum(not row["v4_applicable"] for row in output) != scope["legacy_A1_pairs"]:
        raise RuntimeError("legacy scope count mismatch")

    records_body = b"".join(line(row) for row in output)
    outputs = {key: ROOT / path for key, path in cfg["outputs"].items()}
    valid_v4 = v4_statuses["VALID"]
    invalid_v4 = scope["v4_pairs"] - valid_v4
    audit = {
        "schema_version": "fourgraph.p1_v3_pair_level_v4_rescore_957_audit.v1",
        "task": cfg["task"], "status": "PASS_OFFLINE_RESCORE_DEVELOPMENT_DIAGNOSTIC",
        "counts": {"source_responses": len(raw_rows), "output_pair_records": len(output),
                   "v4_applicable_pairs": scope["v4_pairs"], "legacy_A1_pairs": scope["legacy_A1_pairs"],
                   "v4_valid": valid_v4, "v4_invalid": invalid_v4,
                   "production_reference_agreements": prod_ref,
                   "fully_valid_v4_responses": sum(response_all_valid.values())},
        "v4_validator_statuses": dict(sorted(v4_statuses.items())),
        "v4_statuses_by_branch": {key: dict(sorted(value.items())) for key, value in sorted(status_by_kind.items())},
        "v4_statuses_by_story": {key: dict(sorted(value.items())) for key, value in sorted(status_by_story.items())},
        "rates": {"v4_pair_validity": valid_v4 / scope["v4_pairs"],
                  "v4_pair_invalidity": invalid_v4 / scope["v4_pairs"]},
        "legacy_A1_policy": {"records": scope["legacy_A1_pairs"],
                             "validator_status": "LEGACY_A1_NOT_V4_APPLICABLE",
                             "excluded_from_v4_validity_denominator": True},
        "checks": {"raw_cache_hash_verified": True, "raw_cache_mutated": False,
                   "production_reference_match_864_of_864": True,
                   "exact_957_records": True, "six_vote_aggregation_performed": False,
                   "oracle_access_or_accuracy": False, "threshold_or_gate_selected": False},
        "evidence_boundary": cfg["evidence_boundary"],
        "records_sha256": hashlib.sha256(records_body).hexdigest().upper(),
        "dependencies": {"config": digest(CONFIG),
                         "runner": digest(Path(__file__)),
                         "authorization_manifest": cfg["authorization"]["manifest_sha256"],
                         "production_validator": cfg["validators"]["production_sha256"],
                         "reference_validator": cfg["validators"]["reference_sha256"]},
        "verdict": {"offline_rescore_complete": True, "development_diagnostic_only": True,
                    "scientific_claim_authorized": False,
                    "next_action": "P1_V3_SIX_VOTE_DIAGNOSTIC_AGGREGATION_AUTHORIZATION_CHECKPOINT"},
    }
    audit_body = line(audit)
    report = f"""# P1-v3 pair-level validator v4 offline re-score\n\nStatus: **PASS_OFFLINE_RESCORE_DEVELOPMENT_DIAGNOSTIC**.\n\n- Source responses: 180.\n- Output pair records: 957.\n- Validator-v4 scope: 864 B/C + non-edge records; valid {valid_v4}, invalid {invalid_v4}, validity {valid_v4 / 864:.2%}.\n- Production/reference agreement: {prod_ref}/864.\n- Legacy A1: 93 records marked `LEGACY_A1_NOT_V4_APPLICABLE` and excluded from v4 validity.\n- Validator outcomes: {dict(sorted(v4_statuses.items()))}.\n\nNo six-vote aggregation, Oracle scoring, threshold selection, API call, BOSS fit, cohort materialization or holdout access occurred. Results remain engineering/development diagnostic only.\n""".encode("utf-8")
    return {outputs["records"]: records_body, outputs["audit"]: audit_body, outputs["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("957 pair records reproduce byte-for-byte; API calls=0; BOSS fits=0; aggregation=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
        print(json.dumps(json.loads(audit_path.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
