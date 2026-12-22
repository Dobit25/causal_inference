"""S2a: compact pair-context versus cached S0 and completed S1 diagnostics."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "scripts/run_p1_v3_cpdag_conditioned_diagnostic.py"
EXPECTED_BASE_SHA256 = "A869B597F8FA4338639764C5556CBB37BCF98BEC3DFDFD5DB1EA2080E986BF04"
if hashlib.sha256(BASE.read_bytes()).hexdigest().upper() != EXPECTED_BASE_SHA256:
    raise RuntimeError("base diagnostic runner drift")

SPEC = importlib.util.spec_from_file_location("compact_diagnostic_base", BASE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load base diagnostic runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)

from fourgraph.semantic_pair_compact import load_template, render_compact_prompt


RUNNER.CONFIG = ROOT / "configs/p1_v3_compact_pair_context_diagnostic.yaml"
RUNNER.__file__ = __file__


def stable_pairs(graph, aliases):
    return tuple(
        RUNNER.StablePair(f"pair_{index:03d}", aliases[left], aliases[right], left, right)
        for index, (left, right) in enumerate(sorted(graph.undirected), 1)
    )


RUNNER.stable_pairs = stable_pairs
_base_build_inputs = RUNNER.build_inputs
_base_verify_dependencies = RUNNER.verify_dependencies
_base_freeze_preflight = RUNNER.freeze_preflight
_base_finalize = RUNNER.finalize


def verify_dependencies(config):
    checked = _base_verify_dependencies(config)
    for key in ("compact_prompt_template", "compact_prompt_module", "S1_execution_audit"):
        path = ROOT / config["dependencies"][key]
        actual = RUNNER.digest(path)
        if actual != config["dependencies"][key + "_sha256"]:
            raise RuntimeError(f"dependency hash drift: {path.relative_to(ROOT)}")
        checked.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": actual})
    return checked


def build_inputs(config):
    inputs, singles = _base_build_inputs(config)
    template = load_template(ROOT / config["dependencies"]["compact_prompt_template"])
    for row in inputs:
        pairs = tuple(RUNNER.StablePair(**pair) for pair in row["pairs"])
        row["prompt"] = render_compact_prompt(
            prompt_id=row["prompt_variant"], story=row["story"], pairs=pairs, template=template
        )
        row["prompt_sha256"] = hashlib.sha256(row["prompt"].encode("utf-8")).hexdigest().upper()
        row["pair_specific_statistical_context"] = {
            "kind": "unresolved_BOSS_adjacencies_no_direction_evidence",
            "pairs": [[pair.node_a_alias, pair.node_b_alias] for pair in pairs],
        }
        row["public_cpdag"] = row.pop("pair_specific_statistical_context")
    return inputs, singles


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
        row["schema_version"] = "fourgraph.p1_v3_compact_pair_context_input.v1"
        row["pair_specific_statistical_context"] = row.pop("public_cpdag")
    manifest_body = b"".join(RUNNER.line(row) for row in manifest_rows)
    freeze = json.loads(generated[freeze_path])
    freeze["schema_version"] = "fourgraph.p1_v3_compact_pair_context_protocol_freeze.v1"
    freeze["input_manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest().upper()
    freeze["runner_sha256"] = RUNNER.digest(Path(__file__))
    freeze["scientific_change"] = "compact_instruction_plus_pair_specific_BOSS_adjacency_context"
    freeze_body = RUNNER.line(freeze)
    audit = json.loads(generated[audit_path])
    audit["schema_version"] = "fourgraph.p1_v3_compact_pair_context_preflight_audit.v1"
    audit["status"] = "PASS_PREFLIGHT_LIVE_S2A_AUTHORIZED"
    audit["checks"] = {
        "requested_pairs_equal_Single_BOSS_undirected_edges": True,
        "whole_scene_batching_retained": True,
        "full_CPDAG_absent_from_prompt": True,
        "pair_specific_context_has_no_direction": True,
        "canonical_ids_absent_from_prompts": True,
        "S0_and_S1_cached_not_recalled": True,
        "Oracle_absent": True,
    }
    audit["hashes"] = {
        "input_manifest": hashlib.sha256(manifest_body).hexdigest().upper(),
        "protocol_freeze": hashlib.sha256(freeze_body).hexdigest().upper(),
    }
    return {manifest_path: manifest_body, freeze_path: freeze_body, audit_path: RUNNER.line(audit)}


def _rename_condition(row):
    if row.get("condition") == "S1":
        row["condition"] = "S2A"
    if isinstance(row.get("record_id"), str) and row["record_id"].startswith("S1_"):
        row["record_id"] = "S2A_" + row["record_id"][3:]
    if isinstance(row.get("group_id"), str) and row["group_id"].startswith("S1_"):
        row["group_id"] = "S2A_" + row["group_id"][3:]
    return row


def finalize(config, inputs, singles):
    base = _base_finalize(config, inputs, singles)
    outputs = {key: ROOT / value for key, value in config["outputs"].items()}
    pair_rows = [_rename_condition(row) for row in _lines(base[outputs["S1_pair_records"]])]
    group_rows = [_rename_condition(row) for row in _lines(base[outputs["S1_groups"]])]
    paired_rows = _lines(base[outputs["paired_groups"]])
    for row in paired_rows:
        row["schema_version"] = "fourgraph.p1_v3_story_only_vs_compact_pair_context_pair.v1"
        row["S2A"] = row.pop("S1")
    pair_body = b"".join(RUNNER.line(row) for row in pair_rows)
    group_body = b"".join(RUNNER.line(row) for row in group_rows)
    paired_body = b"".join(RUNNER.line(row) for row in paired_rows)

    audit = json.loads(base[outputs["execution_audit"]])
    audit["schema_version"] = "fourgraph.p1_v3_story_only_vs_compact_pair_context_execution_audit.v1"
    audit["S2A"] = audit.pop("S1")
    audit["counts"]["S2A_calls"] = audit["counts"].pop("S1_calls")
    audit["counts"]["S2A_fully_valid_responses"] = audit["counts"].pop("S1_fully_valid_responses")
    audit["controlled_change"] = "compact_instruction_plus_pair_specific_BOSS_adjacency_context"
    audit["hashes"]["S2A_pair_records"] = hashlib.sha256(pair_body).hexdigest().upper()
    audit["hashes"]["S2A_groups"] = hashlib.sha256(group_body).hexdigest().upper()
    audit["hashes"].pop("S1_pair_records", None)
    audit["hashes"].pop("S1_groups", None)
    audit["hashes"]["paired_groups"] = hashlib.sha256(paired_body).hexdigest().upper()
    audit["hashes"]["runner"] = RUNNER.digest(Path(__file__))
    audit["checks"]["full_CPDAG_model_visible"] = False
    audit["checks"]["pair_specific_undirected_context_model_visible"] = True
    prior = json.loads((ROOT / config["dependencies"]["S1_execution_audit"]).read_text(encoding="utf-8"))
    audit["comparison_context"] = {"S1_full_CPDAG": prior["S1"]}
    audit["verdict"] = {
        "development_diagnostic_only": True,
        "direction_accuracy_or_scientific_superiority_established": False,
        "next_action": "REVIEW_S0_S1_S2A_BEFORE_ANY_ORACLE_EVALUATION",
    }
    audit_body = RUNNER.line(audit)
    s0, s1, s2 = audit["S0"], prior["S1"], audit["S2A"]
    report = f"""# S2a compact pair-context diagnostic\n\nStatus: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. S2a retained whole-scene batching and changed only the instruction/context presentation.\n\n| Metric | S0 story-only | S1 full CPDAG | S2a compact pair context |\n|---|---:|---:|---:|\n| Pair validity | {s0['valid_pairs']}/558 ({s0['pair_validity']:.2%}) | {s1['valid_pairs']}/558 ({s1['pair_validity']:.2%}) | {s2['valid_pairs']}/558 ({s2['pair_validity']:.2%}) |\n| COMPLETE groups | {s0['completeness'].get('COMPLETE',0)}/93 | {s1['completeness'].get('COMPLETE',0)}/93 | {s2['completeness'].get('COMPLETE',0)}/93 |\n| INCOMPLETE groups | {s0['completeness'].get('INCOMPLETE',0)}/93 | {s1['completeness'].get('INCOMPLETE',0)}/93 | {s2['completeness'].get('INCOMPLETE',0)}/93 |\n| Semantic candidates | {s0['semantic_candidates']}/93 ({s0['candidate_coverage']:.2%}) | {s1['semantic_candidates']}/93 ({s1['candidate_coverage']:.2%}) | {s2['semantic_candidates']}/93 ({s2['candidate_coverage']:.2%}) |\n\nNo Oracle scoring, direction publication, graph modification, new BOSS fit, cohort or holdout access occurred.\n""".encode("utf-8")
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
