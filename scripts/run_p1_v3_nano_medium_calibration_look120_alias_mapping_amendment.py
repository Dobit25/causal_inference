"""Offline alias-map recovery and development-Oracle rescore for calibration look 120.

The original semantic calls used public aliases correctly, but the prior scoring
bridge incorrectly treated alphabetical aliases in the story header as X000…
order.  This amendment reconstructs the T19 alias map deterministically,
replays every frozen response, and writes new artifacts without changing the
superseded metric files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle  # noqa: E402
from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import aggregate_six_votes, validate_response_by_pair  # noqa: E402
from fourgraph.semantic_sentence_id_contract_reference import reference_aggregate, reference_validate  # noqa: E402
from fourgraph.sequential_evidence import coverage_e_value, crosses, risk_e_value  # noqa: E402
from run_p1_v3_nano_medium_calibration_look120_live import build_jobs  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_alias_mapping_amendment.yaml"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def risk_summary(losses: list[float], *, ceiling: float, alternatives: list[float], alpha: float) -> dict[str, Any]:
    if not losses:
        return {"contributing_scenes": 0, "mean_error": None, "e_value": 0.0, "crosses": False}
    error_sum = sum(losses)
    value = float(risk_e_value(error_sum, len(losses), ceiling, alternatives))
    return {"contributing_scenes": len(losses), "mean_error": error_sum / len(losses), "e_value": value,
            "crosses": bool(crosses(value, alpha))}


def coverage_summary(values: list[float], *, floor: float, alternatives: list[float], alpha: float) -> dict[str, Any]:
    value = float(coverage_e_value(sum(values), len(values), floor, alternatives))
    return {"scenes": len(values), "mean_coverage": sum(values) / len(values), "e_value": value,
            "crosses": bool(crosses(value, alpha))}


def wilson_lower(correct: int, total: int) -> float:
    if not total:
        return 0.0
    z = 1.6448536269514722
    p = correct / total
    denom = 1 + z * z / total
    center = p + z * z / (2 * total)
    radius = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (center - radius) / denom


def load_config() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def check_parents(cfg: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    for name, commitment in cfg["parents"].items():
        path = ROOT / commitment["path"]
        if not path.is_file():
            raise RuntimeError(f"missing frozen parent: {name}")
        observed = digest(path)
        if observed != str(commitment["sha256"]).upper():
            raise RuntimeError(f"parent hash drift: {name}")
        result[name] = observed
    return result


def input_story_index(cfg: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    manifest = json.loads((ROOT / cfg["parents"]["public_input_manifest"]["path"]).read_text(encoding="utf-8"))
    records = manifest.get("records")
    if not isinstance(records, list) or len(records) != 360:
        raise RuntimeError("public input manifest is not the frozen 360-story cohort")
    index = {(str(row["scene_id"]), str(row["variant"])): row for row in records}
    if len(index) != 360:
        raise RuntimeError("duplicate public story identity")
    return index


def recover_aliases(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, dict[str, str]], dict[str, str]]:
    story_index = input_story_index(cfg)
    t19 = yaml.safe_load((ROOT / cfg["parents"]["t19_story_config"]["path"]).read_text(encoding="utf-8"))
    root = ROOT / cfg["paths"]["scene_root"]
    story_root = ROOT / cfg["paths"]["story_root"]
    scene_ids = sorted({scene for scene, _ in story_index})
    if len(scene_ids) != int(cfg["scope"]["exact_scene_count"]) or any(not item.startswith(cfg["scope"]["scene_namespace"]) for item in scene_ids):
        raise RuntimeError("amendment scene scope drift")
    mapping_rows: list[dict[str, Any]] = []
    alias_by_scene: dict[str, dict[str, str]] = {}
    source_hashes: dict[str, str] = {}
    for scene_id in scene_ids:
        scm_path = root / scene_id / "scm_internal.json"
        if not scm_path.is_file():
            raise RuntimeError(f"missing materialized SCM: {scene_id}")
        scm = json.loads(scm_path.read_text(encoding="utf-8"))
        if scm.get("study_id") != scene_id:
            raise RuntimeError(f"SCM identity drift: {scene_id}")
        bundle = build_story_bundle(scm, t19)
        validate_story_bundle(bundle, t19)
        alias_map = dict(bundle.alias_map)
        alias_to_node = {alias: node for node, alias in alias_map.items()}
        if len(alias_to_node) != len(alias_map) or len(alias_to_node) not in {5, 6, 7}:
            raise RuntimeError(f"invalid deterministic alias map: {scene_id}")
        replay_hashes: dict[str, str] = {}
        for public in bundle.public_records:
            variant = str(public["evidence_variant"])
            key = (scene_id, variant)
            if key not in story_index:
                raise RuntimeError(f"story variant outside frozen manifest: {scene_id}:{variant}")
            path = ROOT / str(story_index[key]["path"])
            expected = str(story_index[key]["content_sha256"])
            if digest(path) != expected:
                raise RuntimeError(f"frozen story hash drift: {scene_id}:{variant}")
            # Generator payload and stored payload must be identical, not merely story-text equivalent.
            generated = json.dumps(public, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            if path.read_bytes() != generated:
                raise RuntimeError(f"T19 generator replay mismatch: {scene_id}:{variant}")
            if public_builder_view(public)["story"] != json.loads(path.read_text(encoding="utf-8"))["builder_input"]["story"]:
                raise RuntimeError(f"public story text replay mismatch: {scene_id}:{variant}")
            replay_hashes[variant] = expected
        source_hashes[scene_id] = digest(scm_path)
        mapping_rows.append({
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_recovered_alias_map.v1",
            "scene_id": scene_id,
            "source_scm_sha256": source_hashes[scene_id],
            "t19_config_sha256": cfg["parents"]["t19_story_config"]["sha256"],
            "t19_generator_sha256": cfg["parents"]["t19_story_generator"]["sha256"],
            "mapping": [{"canonical_id": node, "public_alias": alias} for node, alias in bundle.alias_map],
            "replayed_public_story_sha256": replay_hashes,
            "story_replay": "PASS_EXACT_PAYLOAD",
            "model_visible": False,
        })
        alias_by_scene[scene_id] = alias_to_node
    return mapping_rows, alias_by_scene, source_hashes


def terminal_raw(cfg: dict[str, Any], jobs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    raw = read_jsonl(ROOT / cfg["parents"]["frozen_raw_semantic_cache"]["path"])
    if len({(str(row.get("logical_id")), int(row.get("attempt", -1))) for row in raw}) != len(raw):
        raise RuntimeError("duplicate raw execution identity")
    job_ids = {str(job["logical_id"]) for job in jobs}
    by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in raw:
        if str(row.get("logical_id")) not in job_ids:
            raise RuntimeError("raw response outside frozen logical universe")
        by_id[str(row["logical_id"])].append(row)
    latest = {key: max(value, key=lambda item: int(item["attempt"])) for key, value in by_id.items()}
    terminal = {"completed_valid", "completed_pair_invalid", "completed_schema_invalid"}
    if set(latest) != job_ids or any(row.get("status") not in terminal for row in latest.values()):
        raise RuntimeError("raw response cache is not a complete frozen terminal response set")
    return latest


def replay_semantic(cfg: dict[str, Any], alias_by_scene: dict[str, dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    jobs = build_jobs()
    if len(jobs) != int(cfg["scope"]["raw_logical_calls"]) or len({str(job["logical_id"]) for job in jobs}) != len(jobs):
        raise RuntimeError("frozen logical job universe drift")
    raw_by_id = terminal_raw(cfg, jobs)
    original_pairs = read_jsonl(ROOT / cfg["parents"]["original_pair_records"]["path"])
    original_groups = read_jsonl(ROOT / cfg["parents"]["original_six_vote_groups"]["path"])
    old_pair_by_key = {(row["logical_id"], row["pair_id"]): row for row in original_pairs}
    old_group_by_key = {(row["scene_id"], row["story_variant"], row["pair_id"]): row for row in original_groups}
    pair_rows: list[dict[str, Any]] = []
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    pair_agree = 0
    mapped_node_changes = 0
    statuses: Counter[str] = Counter()
    for job in jobs:
        raw = raw_by_id[str(job["logical_id"])]
        if raw.get("story_sha256") != job["story_sha256"] or raw.get("prompt_render_sha256") != job["prompt_render_sha256"]:
            raise RuntimeError("raw story/prompt hash drift")
        alias_to_node = alias_by_scene[job["scene_id"]]
        # StablePair intentionally anchors A/B to ascending canonical IDs.  The
        # raw prompt may list aliases in alphabetical order instead, so retain
        # that order separately and only canonicalize the internal anchor here.
        raw_pair_aliases = {
            str(item["pair_id"]): (str(item["node_a_alias"]), str(item["node_b_alias"]))
            for item in job["pairs"]
        }
        pairs_list: list[StablePair] = []
        for item in job["pairs"]:
            pair_id = str(item["pair_id"])
            first, second = raw_pair_aliases[pair_id]
            first_id, second_id = alias_to_node[first], alias_to_node[second]
            if first_id < second_id:
                pairs_list.append(StablePair(pair_id, first, second, first_id, second_id))
            else:
                pairs_list.append(StablePair(pair_id, second, first, second_id, first_id))
        pairs = tuple(pairs_list)
        try:
            parsed = json.loads(raw.get("raw_text") or "")
        except json.JSONDecodeError:
            parsed = None
        production = validate_response_by_pair(parsed, pairs, job["story"])
        judgments = {row.get("pair_id"): row for row in parsed.get("judgments", [])} if isinstance(parsed, dict) else {}
        for pair, result in zip(pairs, production["pairs"]):
            reference = reference_validate(judgments.get(pair.pair_id), pair.public_record(), job["story"])
            if any(result[field] != reference[field] for field in ("pair_valid", "validator_status", "direction")):
                raise RuntimeError(f"production/reference disagreement: {job['logical_id']}:{pair.pair_id}")
            pair_agree += 1
            old = old_pair_by_key.get((job["logical_id"], pair.pair_id))
            if old is None:
                raise RuntimeError("original pair replay identity missing")
            invariant = ("model_status", "validator_status", "pair_valid", "evidence_sentence_ids")
            if any(old[field] != result.get(field, old[field]) for field in invariant if field in old):
                raise RuntimeError("semantic replay changed an alias-level judgment")
            mapped_node_changes += int(old["node_a_id"] != pair.node_a_id or old["node_b_id"] != pair.node_b_id)
            statuses[str(result["validator_status"])] += 1
            record = {
                "schema_version": "fourgraph.p1_v3_nano_medium_calibration_pair_record_alias_mapping_amendment.v1",
                "logical_id": job["logical_id"], "scene_id": job["scene_id"], "story_variant": job["story_variant"],
                "role": job["role"], "prompt_id": job["prompt_variant"], "pair_id": pair.pair_id,
                "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                "node_a_alias": pair.node_a_alias, "node_b_alias": pair.node_b_alias,
                "raw_prompt_node_a_alias": raw_pair_aliases[pair.pair_id][0],
                "raw_prompt_node_b_alias": raw_pair_aliases[pair.pair_id][1],
                "model_status": result["model_status"], "validator_status": result["validator_status"],
                "pair_valid": result["pair_valid"], "direction": result["direction"],
                "evidence_sentence_ids": result["evidence_sentence_ids"],
                "response_sha256": hashlib.sha256((raw.get("raw_text") or "").encode()).hexdigest().upper(),
            }
            pair_rows.append(record)
            groups[(job["scene_id"], job["story_variant"], pair.pair_id)].append(record)
    group_rows: list[dict[str, Any]] = []
    group_agree = 0
    for key, votes in sorted(groups.items()):
        result = aggregate_six_votes(votes, balanced=False)
        reference = reference_aggregate(votes, balanced=False)
        # Candidate direction may flip only because it is now expressed against
        # the correct canonical anchor, while all semantic agreement properties
        # must stay unchanged.
        fields = ("valid_votes", "completeness", "agreement", "automatic_candidate", "review_candidate")
        if len(votes) != 6 or any(result[field] != reference[field] for field in fields):
            raise RuntimeError(f"production/reference six-vote disagreement: {key}")
        previous = old_group_by_key.get(key)
        if previous is None or any(previous[field] != result[field] for field in fields):
            raise RuntimeError("semantic aggregation drifted under mapping-only amendment")
        # All votes for this pair have identical corrected identities.
        group_agree += 1
        group_rows.append({
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_six_vote_group_alias_mapping_amendment.v1",
            "scene_id": key[0], "story_variant": key[1], "pair_id": key[2],
            "node_a_id": votes[0]["node_a_id"], "node_b_id": votes[0]["node_b_id"],
            "valid_votes": result["valid_votes"], "invalid_votes": result["invalid_votes"],
            "completeness": result["completeness"], "agreement": result["agreement"],
            "vote_counts": result["vote_counts"], "automatic_candidate": result["automatic_candidate"],
            "review_candidate": result["review_candidate"], "candidate_direction": result["candidate_direction"],
            "oracle_scored": False, "threshold_selected": False,
        })
    if len(pair_rows) != int(cfg["scope"]["expected_pair_records"]) or len(group_rows) != int(cfg["scope"]["expected_six_vote_groups"]):
        raise RuntimeError("replayed pair/group cardinality drift")
    return pair_rows, group_rows, {"production_reference_pair_agreements": pair_agree,
                                   "production_reference_group_agreements": group_agree,
                                   "mapped_node_identity_changes": mapped_node_changes,
                                   "validator_status_counts": dict(sorted(statuses.items()))}


def score(cfg: dict[str, Any], groups: list[dict[str, Any]], source_hashes: dict[str, str]) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], dict[str, str]]:
    scene_root = ROOT / cfg["paths"]["scene_root"]
    oracle_edges: dict[str, set[tuple[str, str]]] = {}
    oracle_hashes: dict[str, str] = {}
    scene_ids = sorted({row["scene_id"] for row in groups})
    if len(scene_ids) != int(cfg["scope"]["exact_scene_count"]):
        raise RuntimeError("oracle scoring scope drift")
    for scene_id in scene_ids:
        path = scene_root / scene_id / "scm_internal.json"
        if digest(path) != source_hashes[scene_id]:
            raise RuntimeError("SCM hash drift after mapping recovery")
        scm = json.loads(path.read_text(encoding="utf-8"))
        oracle_edges[scene_id] = {tuple(map(str, edge)) for edge in scm["oracle_dag"]["directed"]}
        oracle_hashes[scene_id] = digest(path)
    by_scene_variant: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    metric_rows: list[dict[str, Any]] = []
    for group in groups:
        automatic = bool(group["automatic_candidate"])
        predicted: tuple[str, str] | None = None
        relationship, correct = "ABSTAIN", None
        if automatic:
            predicted = (group["node_a_id"], group["node_b_id"]) if group["candidate_direction"] == "A_TO_B" else (group["node_b_id"], group["node_a_id"])
            reverse = (predicted[1], predicted[0])
            relationship = "MATCH" if predicted in oracle_edges[group["scene_id"]] else "REVERSED" if reverse in oracle_edges[group["scene_id"]] else "FALSE_ADJACENCY"
            correct = relationship == "MATCH"
        record = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_oracle_metric_alias_mapping_amendment.v1",
                  "scene_id": group["scene_id"], "story_variant": group["story_variant"], "pair_id": group["pair_id"],
                  "node_a_id": group["node_a_id"], "node_b_id": group["node_b_id"], "agreement": group["agreement"],
                  "completeness": group["completeness"], "automatic_candidate": automatic,
                  "candidate_direction": group["candidate_direction"], "oracle_relationship": relationship, "correct": correct}
        metric_rows.append(record)
        by_scene_variant[(record["scene_id"], record["story_variant"])].append(record)
    metric_rows.sort(key=lambda row: (row["scene_id"], row["story_variant"], row["pair_id"]))
    gate = cfg["oracle_scoring"]
    policies: dict[str, Any] = {}
    risk_coverage: dict[str, Any] = {}
    for name, policy in gate["certification_policies"].items():
        variant = policy["story_variant"]
        answers, scene_coverage, losses, high_losses = [], [], [], []
        for scene_id in scene_ids:
            selected = [row for row in by_scene_variant[(scene_id, variant)] if row["automatic_candidate"] and row["agreement"] in policy["agreements"]]
            all_rows = by_scene_variant[(scene_id, variant)]
            scene_coverage.append(len(selected) / len(all_rows))
            answers.extend(selected)
            if selected:
                losses.append(sum(not bool(row["correct"]) for row in selected) / len(selected))
            high = [row for row in selected if row["agreement"] == "HIGH"]
            if high:
                high_losses.append(sum(not bool(row["correct"]) for row in high) / len(high))
        correct = sum(bool(row["correct"]) for row in answers)
        risk = risk_summary(losses, ceiling=float(gate["risk"]["error_ceiling"]),
                            alternatives=gate["risk"]["alternatives"], alpha=float(gate["risk"]["alpha_per_policy"]))
        coverage = coverage_summary(scene_coverage, floor=float(gate["coverage"]["floor"]),
                                    alternatives=gate["coverage"]["alternatives"], alpha=float(gate["coverage"]["alpha_per_policy"]))
        high = risk_summary(high_losses, ceiling=float(gate["high_guardrail"]["error_ceiling"]),
                            alternatives=gate["high_guardrail"]["alternatives"], alpha=float(gate["high_guardrail"]["alpha"]))
        high_pass = high["contributing_scenes"] >= int(gate["high_guardrail"]["minimum_contributing_scenes"]) and high["crosses"]
        passed = risk["contributing_scenes"] >= int(gate["risk"]["minimum_contributing_scenes"]) and risk["crosses"] and coverage["crosses"] and high_pass
        policies[name] = {"answered": len(answers), "correct": correct,
                          "point_precision": correct / len(answers) if answers else None,
                          "one_sided_95_wilson_lower_diagnostic": wilson_lower(correct, len(answers)),
                          "risk": risk, "coverage": coverage, "high_guardrail": {**high, "pass": high_pass}, "pass": passed}
        risk_coverage[name] = {"scene_coverage": scene_coverage, "scene_error_on_contributing": losses,
                               "high_scene_error": high_losses, "risk": risk, "coverage": coverage}
    amb = []
    for scene_id in scene_ids:
        amb.append(float(any(row["automatic_candidate"] for row in by_scene_variant[(scene_id, "ambiguous")])))
    ambiguous = risk_summary(amb, ceiling=float(gate["ambiguous"]["error_ceiling"]),
                             alternatives=gate["ambiguous"]["alternatives"], alpha=float(gate["ambiguous"]["alpha"]))
    nonedge = [row for row in metric_rows if row["story_variant"] == "nonedge"]
    nonedge_auto = [row for row in nonedge if row["automatic_candidate"]]
    diagnostics = {"ambiguous": {"scenes": len(scene_ids), "automatic_direction_scenes": int(sum(amb)), "risk": ambiguous, "pass": ambiguous["crosses"]},
                   "nonedge": {"groups": len(nonedge), "automatic_directions": len(nonedge_auto),
                               "false_adjacency_orientations": sum(row["oracle_relationship"] == "FALSE_ADJACENCY" for row in nonedge_auto)}}
    passed = all(row["pass"] for row in policies.values()) and diagnostics["ambiguous"]["pass"]
    metric_body = b"".join(canonical(row) for row in metric_rows)
    result = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_oracle_scoring_alias_mapping_amendment.v1",
              "task": cfg["task"], "status": "PASS_CALIBRATION_LOOK120_GATES" if passed else "CONTINUE_OR_STOP_PER_SEQUENTIAL_RULE",
              "registered_look": 120, "scene_count": len(scene_ids), "policies": policies, "diagnostics": diagnostics,
              "selection_performed": False, "oracle_scope": "development_calibration_look_120_only",
              "holdout_access": False, "metric_dataset_sha256": hashlib.sha256(metric_body).hexdigest().upper()}
    return metric_rows, result, risk_coverage, oracle_hashes


def render(*, with_oracle: bool) -> dict[Path, bytes]:
    cfg = load_config()
    parent_hashes = check_parents(cfg)
    maps, aliases, source_hashes = recover_aliases(cfg)
    if not with_oracle:
        preflight = {"status": "PASS_ALIAS_MAPPING_RECOVERY_PREFLIGHT", "parent_hashes": parent_hashes,
                     "scene_count": len(maps), "story_payload_replay": "PASS_EXACT_360_OF_360",
                     "oracle_access": False, "semantic_api_calls": 0, "holdout_access": False}
        return {ROOT / cfg["paths"]["audit"]: canonical(preflight)}
    pairs, groups, replay = replay_semantic(cfg, aliases)
    metrics, results, risk_coverage, oracle_hashes = score(cfg, groups, source_hashes)
    maps_body = b"".join(canonical(row) for row in maps)
    pairs_body = b"".join(canonical(row) for row in pairs)
    groups_body = b"".join(canonical(row) for row in groups)
    metrics_body = b"".join(canonical(row) for row in metrics)
    old_results = ROOT / cfg["parents"]["superseded_oracle_results"]["path"]
    old_audit = ROOT / cfg["parents"]["superseded_oracle_audit"]["path"]
    incident = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_alias_mapping_incident.v1",
                "status": "SUPERSEDED_NOT_OVERWRITTEN", "reason": "alphabetical_public_alias_header_was_incorrectly_assumed_to_be_canonical_X_order",
                "affected_artifacts": [{"path": str(old_results.relative_to(ROOT)).replace("\\\\", "/"), "sha256": digest(old_results)},
                                       {"path": str(old_audit.relative_to(ROOT)).replace("\\\\", "/"), "sha256": digest(old_audit)}],
                "scope": "internal_alias_to_canonical_pair_identity_only", "raw_semantic_responses_changed": False,
                "semantic_api_calls": 0, "statistical_reruns": 0, "holdout_access": False}
    checks = {"all_parent_hashes_pinned": True, "exact_120_scene_scope": len(maps) == 120,
              "exact_360_public_story_payload_replay": all(row["story_replay"] == "PASS_EXACT_PAYLOAD" for row in maps),
              "exact_2640_raw_semantic_responses_replayed": replay["production_reference_pair_agreements"] == int(cfg["scope"]["expected_pair_records"]),
              "production_reference_pair_agreement": replay["production_reference_pair_agreements"] == len(pairs),
              "production_reference_six_vote_agreement": replay["production_reference_group_agreements"] == len(groups),
              "exact_pair_group_cardinality": len(pairs) == int(cfg["scope"]["expected_pair_records"]) and len(groups) == int(cfg["scope"]["expected_six_vote_groups"]),
              "superseded_artifacts_preserved": digest(old_results) == cfg["parents"]["superseded_oracle_results"]["sha256"] and digest(old_audit) == cfg["parents"]["superseded_oracle_audit"]["sha256"],
              "no_semantic_api_calls": True, "no_statistical_reruns": True, "no_holdout_access": True,
              "no_selection_or_look160": True}
    audit = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_alias_mapping_amendment_audit.v1",
             "task": cfg["task"], "status": "PASS_ALIAS_MAPPING_AMENDMENT_AND_ORACLE_RESCORE" if all(checks.values()) else "FAIL_ALIAS_MAPPING_AMENDMENT_AND_ORACLE_RESCORE",
             "checks": checks, "parent_hashes": parent_hashes, "replay": replay,
             "output_hashes": {"alias_mapping_manifest": hashlib.sha256(maps_body).hexdigest().upper(), "pair_records": hashlib.sha256(pairs_body).hexdigest().upper(),
                               "six_vote_groups": hashlib.sha256(groups_body).hexdigest().upper(), "metric_dataset": hashlib.sha256(metrics_body).hexdigest().upper(),
                               "results": hashlib.sha256(canonical(results)).hexdigest().upper()},
             "oracle_record_hashes": oracle_hashes, "oracle_access": True, "holdout_access": False,
             "semantic_api_calls": 0, "statistical_reruns": 0, "selection_performed": False,
             "next_action": "review_corrected_look120_metrics_before_any_sequential_decision"}
    report_lines = ["# Calibration look 120: alias-mapping amendment", "", f"Status: **{audit['status']}**.", "",
                    "- Recovered deterministic T19 alias maps for 120/120 scenes and replayed all 360 frozen public-story payloads exactly.",
                    f"- Replayed {len(pairs):,} pair records and {len(groups):,} six-vote groups from 2,640 frozen raw semantic responses; no API call or statistical rerun occurred.",
                    f"- Corrected internal node identity changed in {replay['mapped_node_identity_changes']:,}/{len(pairs):,} pair records. Alias-level validation and six-vote classifications are unchanged.",
                    "- The original Oracle metric artifacts remain immutable incident evidence and are not used for gates.",
                    "- Oracle access is limited to the 120 registered development-calibration scenes; holdout access is zero.", "",
                    "## Corrected registered diagnostics", ""]
    for name, policy in results["policies"].items():
        precision = "n/a" if policy["point_precision"] is None else f"{policy['point_precision']:.2%}"
        report_lines.append(f"- {name}: {policy['correct']}/{policy['answered']} correct; point precision {precision}; gate pass={policy['pass']}.")
    report_lines.extend([f"- Ambiguous automatic-direction scenes: {results['diagnostics']['ambiguous']['automatic_direction_scenes']}/120.",
                         "- No threshold/candidate selection, calibration look 160, downstream reasoner, or holdout action occurred.", ""])
    paths = {name: ROOT / path for name, path in cfg["paths"].items()}
    return {paths["alias_mapping_manifest"]: maps_body, paths["corrected_pair_records"]: pairs_body,
            paths["corrected_six_vote_groups"]: groups_body, paths["metric_dataset"]: metrics_body,
            paths["results"]: canonical(results), paths["risk_coverage"]: canonical(risk_coverage),
            paths["incident"]: canonical(incident), paths["audit"]: canonical(audit), paths["report"]: "\n".join(report_lines).encode("utf-8")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if args.preflight or not (args.execute or args.check):
        body = render(with_oracle=False)
        print(body[next(iter(body))].decode("utf-8"))
        return 0
    generated = render(with_oracle=True)
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Alias-mapping amendment artifacts reproduce byte-for-byte; API=0; statistical reruns=0; holdout=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print((ROOT / load_config()["paths"]["audit"]).read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
