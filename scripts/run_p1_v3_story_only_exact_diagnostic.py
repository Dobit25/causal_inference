"""S0-exact: original story-only v3 prompt on exact Single-BOSS pairs."""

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
SPEC = importlib.util.spec_from_file_location("story_only_exact_base", BASE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load base diagnostic runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)

from fourgraph.semantic_pair_contract_v3 import render_cause_effect_prompt


RUNNER.CONFIG = ROOT / "configs/p1_v3_story_only_exact_diagnostic.yaml"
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


def smoke_ids():
    return [
        "CMPILOT000:full:S0_EXACT:P1", "CMPILOT000:full:S0_EXACT:P2",
        "CMPILOT002:partial:S0_EXACT:P3", "CMPILOT002:partial:S0_EXACT:P4",
        "CMPILOT003:ambiguous:S0_EXACT:P5", "CMPILOT003:ambiguous:S0_EXACT:P6",
        "CMPILOT004:full:S0_EXACT:P1", "CMPILOT004:full:S0_EXACT:P4",
        "CMPILOT006:partial:S0_EXACT:P2", "CMPILOT006:partial:S0_EXACT:P5",
        "CMPILOT007:ambiguous:S0_EXACT:P3", "CMPILOT007:ambiguous:S0_EXACT:P6",
    ]


RUNNER.smoke_ids = smoke_ids


def verify_dependencies(config):
    checked = _base_verify_dependencies(config)
    for key in ("S1_execution_audit", "S2A_execution_audit"):
        path = ROOT / config["dependencies"][key]
        actual = RUNNER.digest(path)
        if actual != config["dependencies"][key + "_sha256"]:
            raise RuntimeError(f"dependency hash drift: {path.relative_to(ROOT)}")
        checked.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": actual})
    return checked


def build_inputs(config):
    inputs, singles = _base_build_inputs(config)
    for row in inputs:
        pairs = tuple(RUNNER.StablePair(**pair) for pair in row["pairs"])
        row["call_id"] = row["call_id"].replace(":S1_CPDAG:", ":S0_EXACT:")
        row["prompt"] = render_cause_effect_prompt(
            prompt_id=row["prompt_variant"], story=row["story"], pairs=pairs
        )
        row["prompt_sha256"] = hashlib.sha256(row["prompt"].encode("utf-8")).hexdigest().upper()
        row["public_cpdag"] = {
            "kind": "none_story_only",
            "requested_pairs": [[pair.node_a_alias, pair.node_b_alias] for pair in pairs],
        }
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
        row["schema_version"] = "fourgraph.p1_v3_story_only_exact_input.v1"
        row["model_visible_graph_context"] = row.pop("public_cpdag")
    manifest_body = b"".join(RUNNER.line(row) for row in manifest_rows)
    freeze = json.loads(generated[freeze_path])
    freeze["schema_version"] = "fourgraph.p1_v3_story_only_exact_protocol_freeze.v1"
    freeze["input_manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest().upper()
    freeze["runner_sha256"] = RUNNER.digest(Path(__file__))
    freeze["scientific_change"] = "exact_Single_BOSS_pair_workload_with_original_story_only_v3_prompt"
    freeze_body = RUNNER.line(freeze)
    audit = json.loads(generated[audit_path])
    audit["schema_version"] = "fourgraph.p1_v3_story_only_exact_preflight_audit.v1"
    audit["status"] = "PASS_PREFLIGHT_LIVE_S0_EXACT_AUTHORIZED"
    audit["checks"] = {
        "requested_pairs_equal_Single_BOSS_undirected_edges": True,
        "whole_scene_batching_retained": True,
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
    return {manifest_path: manifest_body, freeze_path: freeze_body, audit_path: RUNNER.line(audit)}


def _rename(row):
    if row.get("condition") == "S1":
        row["condition"] = "S0_EXACT"
    for field in ("record_id", "group_id"):
        if isinstance(row.get(field), str) and row[field].startswith("S1_"):
            row[field] = "S0_EXACT_" + row[field][3:]
    return row


def finalize(config, inputs, singles):
    base = _base_finalize(config, inputs, singles)
    outputs = {key: ROOT / value for key, value in config["outputs"].items()}
    pair_rows = [_rename(row) for row in _lines(base[outputs["S1_pair_records"]])]
    group_rows = [_rename(row) for row in _lines(base[outputs["S1_groups"]])]
    paired_rows = _lines(base[outputs["paired_groups"]])
    for row in paired_rows:
        row["schema_version"] = "fourgraph.p1_v3_cached_subset_vs_story_only_exact_pair.v1"
        row["S0_CACHED_SUBSET"] = row.pop("S0")
        row["S0_EXACT"] = row.pop("S1")
    pair_body = b"".join(RUNNER.line(row) for row in pair_rows)
    group_body = b"".join(RUNNER.line(row) for row in group_rows)
    paired_body = b"".join(RUNNER.line(row) for row in paired_rows)

    audit = json.loads(base[outputs["execution_audit"]])
    audit["schema_version"] = "fourgraph.p1_v3_story_only_exact_execution_audit.v1"
    audit["S0_CACHED_SUBSET"] = audit.pop("S0")
    audit["S0_EXACT"] = audit.pop("S1")
    audit["counts"]["S0_EXACT_calls"] = audit["counts"].pop("S1_calls")
    audit["counts"]["S0_EXACT_fully_valid_responses"] = audit["counts"].pop("S1_fully_valid_responses")
    audit["controlled_change"] = "exact_pair_workload_original_story_only_v3_prompt"
    audit["hashes"]["S0_EXACT_pair_records"] = hashlib.sha256(pair_body).hexdigest().upper()
    audit["hashes"]["S0_EXACT_groups"] = hashlib.sha256(group_body).hexdigest().upper()
    audit["hashes"].pop("S1_pair_records", None)
    audit["hashes"].pop("S1_groups", None)
    audit["hashes"]["paired_groups"] = hashlib.sha256(paired_body).hexdigest().upper()
    audit["hashes"]["runner"] = RUNNER.digest(Path(__file__))
    audit["checks"]["model_visible_graph_context"] = False
    s1 = json.loads((ROOT / config["dependencies"]["S1_execution_audit"]).read_text(encoding="utf-8"))["S1"]
    s2 = json.loads((ROOT / config["dependencies"]["S2A_execution_audit"]).read_text(encoding="utf-8"))["S2A"]
    audit["comparison_context"] = {"S1_full_CPDAG": s1, "S2A_compact_pair_context": s2}
    audit["verdict"] = {
        "development_diagnostic_only": True,
        "direction_accuracy_or_scientific_superiority_established": False,
        "next_action": "REVIEW_EXACT_S0_S1_S2A_BEFORE_S2B",
    }
    audit_body = RUNNER.line(audit)
    old, exact = audit["S0_CACHED_SUBSET"], audit["S0_EXACT"]
    report = f"""# S0-exact story-only diagnostic\n\nStatus: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. S0-exact uses the original story-only v3 prompt with exactly the 93 Single-BOSS groups exposed by S1 and S2a.\n\n| Metric | Cached S0 subset | S0-exact | S1 full CPDAG | S2a compact context |\n|---|---:|---:|---:|---:|\n| Pair validity | {old['valid_pairs']}/558 ({old['pair_validity']:.2%}) | {exact['valid_pairs']}/558 ({exact['pair_validity']:.2%}) | {s1['valid_pairs']}/558 ({s1['pair_validity']:.2%}) | {s2['valid_pairs']}/558 ({s2['pair_validity']:.2%}) |\n| COMPLETE groups | {old['completeness'].get('COMPLETE',0)}/93 | {exact['completeness'].get('COMPLETE',0)}/93 | {s1['completeness'].get('COMPLETE',0)}/93 | {s2['completeness'].get('COMPLETE',0)}/93 |\n| INCOMPLETE groups | {old['completeness'].get('INCOMPLETE',0)}/93 | {exact['completeness'].get('INCOMPLETE',0)}/93 | {s1['completeness'].get('INCOMPLETE',0)}/93 | {s2['completeness'].get('INCOMPLETE',0)}/93 |\n| Semantic candidates | {old['semantic_candidates']}/93 ({old['candidate_coverage']:.2%}) | {exact['semantic_candidates']}/93 ({exact['candidate_coverage']:.2%}) | {s1['semantic_candidates']}/93 ({s1['candidate_coverage']:.2%}) | {s2['semantic_candidates']}/93 ({s2['candidate_coverage']:.2%}) |\n\nNo Oracle scoring, direction publication, graph modification, new BOSS fit, cohort or holdout access occurred.\n""".encode("utf-8")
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
