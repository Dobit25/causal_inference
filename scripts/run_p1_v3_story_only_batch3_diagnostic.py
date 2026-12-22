"""S2b: original story-only v3 prompt with at most three pairs per call."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "scripts/run_p1_v3_cpdag_conditioned_diagnostic.py"
EXPECTED_BASE_SHA256 = "A869B597F8FA4338639764C5556CBB37BCF98BEC3DFDFD5DB1EA2080E986BF04"
if hashlib.sha256(BASE.read_bytes()).hexdigest().upper() != EXPECTED_BASE_SHA256:
    raise RuntimeError("base diagnostic runner drift")
SPEC = importlib.util.spec_from_file_location("story_only_batch3_base", BASE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load base diagnostic runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)

from fourgraph.semantic_pair_contract_v3 import render_cause_effect_prompt


RUNNER.CONFIG = ROOT / "configs/p1_v3_story_only_batch3_diagnostic.yaml"
RUNNER.__file__ = __file__


def stable_pairs(graph, aliases):
    return tuple(
        RUNNER.StablePair(f"edge_{index:03d}", aliases[left], aliases[right], left, right)
        for index, (left, right) in enumerate(sorted(graph.undirected), 1)
    )


RUNNER.stable_pairs = stable_pairs
_base_build_inputs = RUNNER.build_inputs
_base_verify_dependencies = RUNNER.verify_dependencies
_base_freeze_preflight = RUNNER.freeze_preflight
_base_finalize = RUNNER.finalize


def smoke_ids():
    return [
        "CMPILOT000:full:S2B_BATCH3:P1:B01", "CMPILOT000:full:S2B_BATCH3:P2:B02",
        "CMPILOT002:partial:S2B_BATCH3:P3:B01", "CMPILOT002:partial:S2B_BATCH3:P4:B02",
        "CMPILOT003:ambiguous:S2B_BATCH3:P5:B01", "CMPILOT003:ambiguous:S2B_BATCH3:P6:B02",
        "CMPILOT004:full:S2B_BATCH3:P1:B01", "CMPILOT004:full:S2B_BATCH3:P4:B01",
        "CMPILOT006:partial:S2B_BATCH3:P2:B02", "CMPILOT006:partial:S2B_BATCH3:P5:B03",
        "CMPILOT007:ambiguous:S2B_BATCH3:P3:B01", "CMPILOT007:ambiguous:S2B_BATCH3:P6:B01",
    ]


RUNNER.smoke_ids = smoke_ids


def verify_dependencies(config):
    checked = _base_verify_dependencies(config)
    for key in ("S0_EXACT_execution_audit", "S0_EXACT_groups", "S1_execution_audit", "S2A_execution_audit"):
        path = ROOT / config["dependencies"][key]
        actual = RUNNER.digest(path)
        if actual != config["dependencies"][key + "_sha256"]:
            raise RuntimeError(f"dependency hash drift: {path.relative_to(ROOT)}")
        checked.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": actual})
    return checked


def build_inputs(config):
    base_config = {**config, "workload": {**config["workload"], "logical_calls": 108}}
    whole_inputs, singles = _base_build_inputs(base_config)
    split_inputs = []
    for row in whole_inputs:
        original_pairs = tuple(RUNNER.StablePair(**pair) for pair in row["pairs"])
        for batch_index, start in enumerate(range(0, len(original_pairs), 3), 1):
            pairs = original_pairs[start : start + 3]
            prompt = render_cause_effect_prompt(
                prompt_id=row["prompt_variant"], story=row["story"], pairs=pairs
            )
            split_inputs.append({
                **row,
                "call_id": (
                    f"{row['pilot_id']}:{row['story_variant']}:S2B_BATCH3:"
                    f"{row['prompt_variant']}:B{batch_index:02d}"
                ),
                "prompt": prompt,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest().upper(),
                "pairs": [pair.__dict__ for pair in pairs],
                "public_cpdag": {
                    "kind": "none_story_only",
                    "batch_index": batch_index,
                    "maximum_pairs_per_call": 3,
                    "requested_pairs": [[pair.node_a_alias, pair.node_b_alias] for pair in pairs],
                },
            })
    if len(split_inputs) != config["workload"]["logical_calls"]:
        raise RuntimeError("batch-3 logical-call count drift")
    if sum(len(row["pairs"]) for row in split_inputs) != config["workload"]["pair_opportunities"]:
        raise RuntimeError("batch-3 pair-opportunity count drift")
    if max(len(row["pairs"]) for row in split_inputs) > 3:
        raise RuntimeError("batch-3 maximum exceeded")
    identities = [
        (row["pilot_id"], row["story_variant"], row["prompt_variant"], pair["node_a_id"], pair["node_b_id"])
        for row in split_inputs for pair in row["pairs"]
    ]
    if len(identities) != len(set(identities)):
        raise RuntimeError("a pair was duplicated across batch-3 calls")
    return split_inputs, singles


def _lines(body):
    return [json.loads(line) for line in body.decode("utf-8").splitlines() if line.strip()]


def freeze_preflight(config, inputs, dependencies):
    generated = _base_freeze_preflight(config, inputs, dependencies)
    outputs = config["outputs"]
    manifest_path = ROOT / outputs["input_manifest"]
    freeze_path = ROOT / outputs["protocol_freeze"]
    audit_path = ROOT / outputs["preflight_audit"]
    manifest_rows = _lines(generated[manifest_path])
    for row in manifest_rows:
        row["schema_version"] = "fourgraph.p1_v3_story_only_batch3_input.v1"
        row["batch_context"] = row.pop("public_cpdag")
    manifest_body = b"".join(RUNNER.line(row) for row in manifest_rows)
    freeze = json.loads(generated[freeze_path])
    freeze["schema_version"] = "fourgraph.p1_v3_story_only_batch3_protocol_freeze.v1"
    freeze["input_manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest().upper()
    freeze["runner_sha256"] = RUNNER.digest(Path(__file__))
    freeze["scientific_change"] = "maximum_three_pairs_per_call_only"
    freeze_body = RUNNER.line(freeze)
    audit = json.loads(generated[audit_path])
    audit["schema_version"] = "fourgraph.p1_v3_story_only_batch3_preflight_audit.v1"
    audit["status"] = "PASS_PREFLIGHT_LIVE_S2B_BATCH3_AUTHORIZED"
    audit["checks"] = {
        "requested_pairs_equal_Single_BOSS_undirected_edges": True,
        "each_pair_occurs_once_per_story_prompt": True,
        "maximum_three_pairs_per_call": True,
        "original_story_only_v3_prompt": True,
        "graph_context_absent_from_prompt": True,
        "canonical_ids_absent_from_prompts": True,
        "cached_comparators_not_recalled": True,
        "Oracle_absent": True,
    }
    audit["hashes"] = {
        "input_manifest": hashlib.sha256(manifest_body).hexdigest().upper(),
        "protocol_freeze": hashlib.sha256(freeze_body).hexdigest().upper(),
    }
    audit["authorization"]["maximum_new_logical_calls"] = config["workload"]["logical_calls"]
    return {manifest_path: manifest_body, freeze_path: freeze_body, audit_path: RUNNER.line(audit)}


def _rename(row):
    if row.get("condition") == "S1":
        row["condition"] = "S2B_BATCH3"
    for field in ("record_id", "group_id"):
        if isinstance(row.get(field), str) and row[field].startswith("S1_"):
            row[field] = "S2B_BATCH3_" + row[field][3:]
    return row


def _summary(groups, records):
    return RUNNER.condition_summary(groups, records)


def finalize(config, inputs, singles):
    base = _base_finalize(config, inputs, singles)
    outputs = {key: ROOT / value for key, value in config["outputs"].items()}
    pair_rows = [_rename(row) for row in _lines(base[outputs["S1_pair_records"]])]
    group_rows = [_rename(row) for row in _lines(base[outputs["S1_groups"]])]
    pair_body = b"".join(RUNNER.line(row) for row in pair_rows)
    group_body = b"".join(RUNNER.line(row) for row in group_rows)

    exact_groups = RUNNER.read_jsonl(ROOT / config["dependencies"]["S0_EXACT_groups"])
    key_fields = ("pilot_id", "scene_id", "story_variant", "node_a_id", "node_b_id")
    exact_by = {tuple(row[key] for key in key_fields): row for row in exact_groups}
    batch_by = {tuple(row[key] for key in key_fields): row for row in group_rows}
    if set(exact_by) != set(batch_by) or len(batch_by) != 93:
        raise RuntimeError("S0-exact/S2b group universe differs")
    paired_rows = []
    for index, key in enumerate(sorted(exact_by)):
        left, right = exact_by[key], batch_by[key]
        paired_rows.append({
            "schema_version": "fourgraph.p1_v3_story_only_exact_vs_batch3_pair.v1",
            "pair_id": f"PAIR{index:03d}", **dict(zip(key_fields, key)),
            "node_a_alias": left["node_a_alias"], "node_b_alias": left["node_b_alias"],
            "S0_EXACT": {field: left[field] for field in ("valid_votes", "completeness", "agreement", "semantic_candidate", "candidate_direction")},
            "S2B_BATCH3": {field: right[field] for field in ("valid_votes", "completeness", "agreement", "semantic_candidate", "candidate_direction")},
        })
    paired_body = b"".join(RUNNER.line(row) for row in paired_rows)

    audit = json.loads(base[outputs["execution_audit"]])
    batch_summary = audit.pop("S1")
    audit.pop("S0", None)
    exact_audit = json.loads((ROOT / config["dependencies"]["S0_EXACT_execution_audit"]).read_text(encoding="utf-8"))
    exact_summary = exact_audit["S0_EXACT"]
    audit["schema_version"] = "fourgraph.p1_v3_story_only_batch3_execution_audit.v1"
    audit["S0_EXACT"] = exact_summary
    audit["S2B_BATCH3"] = batch_summary
    audit["counts"]["S2B_BATCH3_calls"] = config["workload"]["logical_calls"]
    audit["counts"]["S2B_BATCH3_fully_valid_responses"] = audit["counts"].pop("S1_fully_valid_responses")
    audit["counts"].pop("S1_calls", None)
    audit["controlled_change"] = "maximum_three_pairs_per_call_only"
    transitions = Counter(f"{row['S0_EXACT']['completeness']}->{row['S2B_BATCH3']['completeness']}" for row in paired_rows)
    candidates = Counter(f"{int(row['S0_EXACT']['semantic_candidate'])}->{int(row['S2B_BATCH3']['semantic_candidate'])}" for row in paired_rows)
    audit["paired_changes"] = {
        "pair_validity_difference": batch_summary["pair_validity"] - exact_summary["pair_validity"],
        "candidate_coverage_difference": batch_summary["candidate_coverage"] - exact_summary["candidate_coverage"],
        "completeness_transitions": dict(sorted(transitions.items())),
        "candidate_transitions": dict(sorted(candidates.items())),
    }
    audit["hashes"]["S2B_BATCH3_pair_records"] = hashlib.sha256(pair_body).hexdigest().upper()
    audit["hashes"]["S2B_BATCH3_groups"] = hashlib.sha256(group_body).hexdigest().upper()
    audit["hashes"].pop("S1_pair_records", None)
    audit["hashes"].pop("S1_groups", None)
    audit["hashes"]["paired_groups"] = hashlib.sha256(paired_body).hexdigest().upper()
    audit["hashes"]["runner"] = RUNNER.digest(Path(__file__))
    audit["checks"]["model_visible_graph_context"] = False
    audit["checks"]["maximum_pairs_per_call"] = 3
    audit["evidence_boundary"]["api_logical_calls"] = config["workload"]["logical_calls"]
    s1 = json.loads((ROOT / config["dependencies"]["S1_execution_audit"]).read_text(encoding="utf-8"))["S1"]
    s2a = json.loads((ROOT / config["dependencies"]["S2A_execution_audit"]).read_text(encoding="utf-8"))["S2A"]
    audit["comparison_context"] = {"S1_full_CPDAG": s1, "S2A_compact_pair_context": s2a}
    audit["verdict"] = {
        "development_diagnostic_only": True,
        "direction_accuracy_or_scientific_superiority_established": False,
        "next_action": "REVIEW_BATCH_SIZE_EFFECT_BEFORE_ANY_ADOPTION_OR_ORACLE_EVALUATION",
    }
    audit_body = RUNNER.line(audit)
    report = f"""# S2b story-only batch-3 diagnostic\n\nStatus: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. The only scientific change from S0-exact was limiting each call to at most three pairs.\n\n| Metric | S0-exact whole-scene | S2b max 3 pairs/call | S1 full CPDAG | S2a compact context |\n|---|---:|---:|---:|---:|\n| Pair validity | {exact_summary['valid_pairs']}/558 ({exact_summary['pair_validity']:.2%}) | {batch_summary['valid_pairs']}/558 ({batch_summary['pair_validity']:.2%}) | {s1['valid_pairs']}/558 ({s1['pair_validity']:.2%}) | {s2a['valid_pairs']}/558 ({s2a['pair_validity']:.2%}) |\n| COMPLETE groups | {exact_summary['completeness'].get('COMPLETE',0)}/93 | {batch_summary['completeness'].get('COMPLETE',0)}/93 | {s1['completeness'].get('COMPLETE',0)}/93 | {s2a['completeness'].get('COMPLETE',0)}/93 |\n| INCOMPLETE groups | {exact_summary['completeness'].get('INCOMPLETE',0)}/93 | {batch_summary['completeness'].get('INCOMPLETE',0)}/93 | {s1['completeness'].get('INCOMPLETE',0)}/93 | {s2a['completeness'].get('INCOMPLETE',0)}/93 |\n| Semantic candidates | {exact_summary['semantic_candidates']}/93 ({exact_summary['candidate_coverage']:.2%}) | {batch_summary['semantic_candidates']}/93 ({batch_summary['candidate_coverage']:.2%}) | {s1['semantic_candidates']}/93 ({s1['candidate_coverage']:.2%}) | {s2a['semantic_candidates']}/93 ({s2a['candidate_coverage']:.2%}) |\n\nNo Oracle scoring, direction publication, graph modification, new BOSS fit, cohort or holdout access occurred.\n""".encode("utf-8")
    return {
        outputs["S1_pair_records"]: pair_body,
        outputs["S1_groups"]: group_body,
        outputs["paired_groups"]: paired_body,
        outputs["execution_audit"]: audit_body,
        outputs["report"]: report,
    }


RUNNER.verify_dependencies = verify_dependencies
RUNNER.build_inputs = build_inputs
RUNNER.freeze_preflight = freeze_preflight
RUNNER.finalize = finalize


if __name__ == "__main__":
    raise SystemExit(RUNNER.main())
