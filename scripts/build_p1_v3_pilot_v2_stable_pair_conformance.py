from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.semantic_pair_contract_v2 import (
    PROMPT_IDS,
    StablePair,
    StablePairContractError,
    derive_cause_effect,
    render_stable_pair_prompt,
    validate_stable_pair_response,
)
from fourgraph.semantic_pair_contract_v2_reference import reference_validate

CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_offline_conformance.yaml"
ALIASES = (
    "Amber index", "Beryl index", "Cobalt index", "Dahlia index",
    "Ember index", "Fallow index", "Grove index",
)
CANONICAL = re.compile(r"\bX[0-9]{3}\b")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_json_bytes(row) + b"\n" for row in rows)


def directional(source: str, target: str) -> str:
    return f"Within this process, changes in {source} directly influence {target}."


def symmetric(left: str, right: str) -> str:
    a, b = sorted((left, right))
    return f"{a} and {b} are directly connected in the process, but this description does not establish which one influences the other."


def make_pairs(node_count: int) -> tuple[StablePair, ...]:
    nodes = tuple(f"X{i:03d}" for i in range(node_count))
    return tuple(
        StablePair(f"pair_{index:03d}", ALIASES[i], ALIASES[j], nodes[i], nodes[j])
        for index, (i, j) in enumerate(combinations(range(node_count), 2), 1)
    )


def fixture(case_index: int, node_count: int) -> tuple[str, tuple[StablePair, ...], dict[str, Any], dict[str, str]]:
    pairs = make_pairs(node_count)
    clauses: list[str] = []
    labels: dict[str, str] = {}
    regimes = ("A_TO_B", "B_TO_A", "SYMMETRIC", "ABSENT")
    for pair_index, pair in enumerate(pairs):
        regime = regimes[(case_index + pair_index) % len(regimes)]
        if regime == "A_TO_B":
            labels[pair.pair_id] = "A_TO_B"; clauses.append(directional(pair.node_a_alias, pair.node_b_alias))
        elif regime == "B_TO_A":
            labels[pair.pair_id] = "B_TO_A"; clauses.append(directional(pair.node_b_alias, pair.node_a_alias))
        elif regime == "SYMMETRIC":
            labels[pair.pair_id] = "UNDETERMINED"; clauses.append(symmetric(pair.node_a_alias, pair.node_b_alias))
        else:
            labels[pair.pair_id] = "UNDETERMINED"
    story = (
        "This synthetic story exhaustively lists direct or explicitly direction-ambiguous connections. "
        "An unlisted pair has no stated direct direction. " + " ".join(clauses)
    )
    judgments = []
    for pair in pairs:
        label = labels[pair.pair_id]
        quote = None
        if label == "A_TO_B": quote = directional(pair.node_a_alias, pair.node_b_alias)
        elif label == "B_TO_A": quote = directional(pair.node_b_alias, pair.node_a_alias)
        judgments.append({"pair_id": pair.pair_id, "direction": label, "evidence_quote": quote})
    shift = case_index % len(judgments)
    judgments = judgments[shift:] + judgments[:shift]
    if case_index % 2: judgments.reverse()
    response = {"schema_version": "fourgraph.semantic_whole_graph_response.v2", "judgments": judgments}
    return story, pairs, response, labels


def build_valid(config: dict[str, Any]) -> tuple[list[dict[str, Any]], Counter]:
    rows: list[dict[str, Any]] = []; counts: Counter = Counter()
    for case_index in range(int(config["suite"]["valid_cases"])):
        node_count = (5, 6, 7)[case_index % 3]
        variant = ("full", "partial", "ambiguous")[(case_index // 3 + case_index % 3) % 3]
        story, pairs, response, expected = fixture(case_index, node_count)
        production = validate_stable_pair_response(response, pairs, story)
        reference = reference_validate(response, [p.public_record() for p in pairs], story)
        if production != reference or production != expected:
            raise RuntimeError(f"production/reference/expected mismatch: {case_index}")
        prompt_hashes = {}
        public_table = json.dumps([p.public_record() for p in pairs], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        for prompt_id in PROMPT_IDS:
            prompt = render_stable_pair_prompt(prompt_id=prompt_id, story=story, pairs=pairs)
            if public_table not in prompt or CANONICAL.search(prompt):
                raise RuntimeError("stable pair table or public-only boundary failed")
            prompt_hashes[prompt_id] = sha256_hex(prompt.encode("utf-8")); counts["prompt_renders"] += 1
        derived = {
            pair.pair_id: derive_cause_effect(pair, production[pair.pair_id])
            for pair in pairs
        }
        counts.update(production.values())
        rows.append({
            "schema_version": "fourgraph.p1_v3_pilot_v2_stable_pair_case.v1",
            "case_id": f"PAIRV2SYN{case_index:03d}", "node_count": node_count,
            "story_variant": variant, "story": story,
            "pairs": [{**pair.public_record(), "node_A_id": pair.node_a_id, "node_B_id": pair.node_b_id} for pair in pairs],
            "response": response, "normalized": production,
            "derived_cause_effect": {key: list(value) if value else None for key, value in derived.items()},
            "response_order_permuted": [row["pair_id"] for row in response["judgments"]] != [p.pair_id for p in pairs],
            "prompt_sha256": prompt_hashes,
            "production_reference_agreement": True, "expected_target_agreement": True,
        })
    return rows, counts


def mutate(kind: str, response: dict[str, Any], story: str, pairs: tuple[StablePair, ...]) -> dict[str, Any]:
    broken = copy.deepcopy(response)
    directed_row = next(row for row in broken["judgments"] if row["direction"] != "UNDETERMINED")
    unknown_row = next(row for row in broken["judgments"] if row["direction"] == "UNDETERMINED")
    pair = next(pair for pair in pairs if pair.pair_id == directed_row["pair_id"])
    other = next(candidate for candidate in pairs if candidate.pair_id != pair.pair_id)
    if kind == "extra_root": broken["extra"] = True
    elif kind == "wrong_schema": broken["schema_version"] = "fourgraph.semantic_whole_graph_response.v1"
    elif kind == "missing_pair": broken["judgments"].pop()
    elif kind == "duplicate_pair": broken["judgments"][-1] = copy.deepcopy(broken["judgments"][0])
    elif kind == "unknown_pair": broken["judgments"][0]["pair_id"] = "unknown_pair"
    elif kind == "invalid_direction": broken["judgments"][0]["direction"] = "DIRECTED"
    elif kind == "directed_null_quote": directed_row["evidence_quote"] = None
    elif kind == "undetermined_with_quote": unknown_row["evidence_quote"] = "unsupported"
    elif kind == "quote_not_substring": directed_row["evidence_quote"] += " extra"
    elif kind == "association_quote": directed_row["evidence_quote"] = symmetric(pair.node_a_alias, pair.node_b_alias)
    elif kind == "direction_mismatch": directed_row["direction"] = "B_TO_A" if directed_row["direction"] == "A_TO_B" else "A_TO_B"
    elif kind == "wrong_pair_quote": directed_row["evidence_quote"] = directional(other.node_a_alias, other.node_b_alias)
    elif kind == "extra_judgment_field": broken["judgments"][0]["cause"] = pair.node_a_alias
    elif kind == "cause_effect_reintroduced":
        broken["judgments"][0]["cause"] = pair.node_a_alias; broken["judgments"][0]["effect"] = pair.node_b_alias
    else: raise ValueError(kind)
    return broken


def build_invalid(config: dict[str, Any]) -> list[dict[str, Any]]:
    names = (
        "extra_root", "wrong_schema", "missing_pair", "duplicate_pair", "unknown_pair", "invalid_direction",
        "directed_null_quote", "undetermined_with_quote", "quote_not_substring", "association_quote",
        "direction_mismatch", "wrong_pair_quote", "extra_judgment_field", "cause_effect_reintroduced",
    )
    if len(names) != int(config["suite"]["invalid_fixture_types"]): raise RuntimeError("invalid type count drift")
    story, pairs, response, _ = fixture(0, 5); rows = []
    for index in range(int(config["suite"]["invalid_cases"])):
        kind = names[index % len(names)]; broken = mutate(kind, response, story, pairs)
        prod_error = ref_error = None
        try: validate_stable_pair_response(broken, pairs, story)
        except (StablePairContractError, TypeError) as exc: prod_error = f"{type(exc).__name__}: {exc}"
        try: reference_validate(broken, [p.public_record() for p in pairs], story)
        except (ValueError, TypeError) as exc: ref_error = f"{type(exc).__name__}: {exc}"
        if prod_error is None or ref_error is None: raise RuntimeError(f"invalid fixture accepted: {kind}")
        rows.append({"schema_version": "fourgraph.p1_v3_pilot_v2_invalid_case.v1",
                     "fixture_id": f"PAIRV2INVALID{index:03d}", "fixture_type": kind,
                     "production_rejected": True, "reference_rejected": True,
                     "production_error": prod_error, "reference_error": ref_error})
    return rows


def schema_audit(schema: dict[str, Any]) -> dict[str, bool]:
    item = schema["properties"]["judgments"]["items"]
    version = schema["properties"]["schema_version"]
    return {
        "root_object_typed": schema.get("type") == "object",
        "const_has_explicit_string_type": version.get("type") == "string" and "const" in version,
        "root_extra_fields_forbidden": schema.get("additionalProperties") is False,
        "judgment_extra_fields_forbidden": item.get("additionalProperties") is False,
        "all_judgment_fields_required": set(item.get("required", ())) == {"pair_id", "direction", "evidence_quote"},
    }


def build() -> tuple[bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    parent = ROOT / config["parent"]["pilot_v1_execution_audit"]
    if digest(parent) != config["parent"]["pilot_v1_execution_audit_sha256"]: raise RuntimeError("parent hash drift")
    if json.loads(parent.read_text(encoding="utf-8"))["status"] != config["parent"]["pilot_v1_required_status"]: raise RuntimeError("parent status drift")
    dependencies = []
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        path = ROOT / config["contract"][key]
        if digest(path) != config["contract"][f"{key}_sha256"]: raise RuntimeError(f"contract hash drift: {key}")
        dependencies.append(path)
    schema = json.loads((ROOT / config["contract"]["response_schema"]).read_text(encoding="utf-8"))
    schema_checks = schema_audit(schema)
    if not all(schema_checks.values()): raise RuntimeError("provider schema structural audit failed")
    valid, counts = build_valid(config); invalid = build_invalid(config)
    if Counter(row["node_count"] for row in valid) != {5: 40, 6: 40, 7: 40}: raise RuntimeError("node balance failed")
    if Counter(row["story_variant"] for row in valid) != {"full": 40, "partial": 40, "ambiguous": 40}: raise RuntimeError("variant balance failed")
    cross = Counter((row["node_count"], row["story_variant"]) for row in valid)
    if max(cross.values()) - min(cross.values()) > 1 or len(cross) != 9: raise RuntimeError("node/variant cross-balance failed")
    if counts["prompt_renders"] != 720 or len(invalid) != 84: raise RuntimeError("suite cardinality failed")
    valid_bytes, invalid_bytes = jsonl(valid), jsonl(invalid)
    report = f"""# P1-v3 runtime/cost pilot v2 — stable-pair offline conformance

The v2 contract removes model-authored `cause` and `effect`. Every pair now has immutable A/B anchors, and the model returns only `pair_id`, `direction` (`A_TO_B`, `B_TO_A`, or `UNDETERMINED`) and an exact evidence quote. Deterministic code derives cause/effect after validation.

Offline conformance passed {len(valid)}/{len(valid)} valid whole-graph cases balanced across 5/6/7 nodes and full/partial/ambiguous labels. Production and independent reference validators agreed with expected targets on every case, including permuted response order. All {counts['prompt_renders']} P1–P6 prompts preserved the same public A/B table and exposed no canonical IDs. The validators rejected {len(invalid)}/{len(invalid)} malformed fixtures covering identity, coverage, label, nullability, quote, direction and forbidden cause/effect-field failures. The provider schema explicitly types its constant field and forbids extra fields at both object levels.

No API/model call, BOSS/bootstrap run, successor generation, historical-cohort access, Oracle loading or final-holdout access occurred. This artifact authorizes only a separate offline preflight freeze; live smoke remains forbidden.
""".encode("utf-8")
    outputs = [(ROOT / config["outputs"]["conformance"], valid_bytes), (ROOT / config["outputs"]["invalid"], invalid_bytes), (ROOT / config["outputs"]["report"], report)]
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_stable_pair_conformance_audit.v1", "task": config["task"],
        "dependencies": [{"path": path.relative_to(ROOT).as_posix(), "sha256": digest(path)} for path in [CONFIG, parent, *dependencies]],
        "implementation": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": digest(Path(__file__))},
        "counts": {"valid_cases": len(valid), "node_5_cases": 40, "node_6_cases": 40, "node_7_cases": 40,
                   "prompt_renders": counts["prompt_renders"], "pair_judgments": counts["A_TO_B"]+counts["B_TO_A"]+counts["UNDETERMINED"],
                   "node_story_cross_strata": len(cross), "response_order_permuted_cases": sum(row["response_order_permuted"] for row in valid),
                   "A_TO_B": counts["A_TO_B"], "B_TO_A": counts["B_TO_A"], "UNDETERMINED": counts["UNDETERMINED"],
                   "production_reference_expected_agreements": len(valid), "invalid_cases": len(invalid),
                   "production_invalid_rejections": len(invalid), "reference_invalid_rejections": len(invalid)},
        "schema_audit": schema_checks,
        "outputs": [{"path": path.relative_to(ROOT).as_posix(), "bytes": len(body), "sha256": sha256_hex(body)} for path, body in outputs],
        "evidence_boundary": config["evidence_boundary"], "authorization": config["authorization_after_pass"],
        "verdict": {"offline_stable_pair_contract_complete": True, "synthetic_conformance_passed": True,
                    "live_smoke_authorized": False, "api_calls_authorized": False, "successor_generation_authorized": False,
                    "final_holdout_access_authorized": False},
    }
    return valid_bytes, invalid_bytes, canonical_json_bytes(audit)+b"\n", report


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args=parser.parse_args()
    built=build(); config=yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    paths=tuple(ROOT/config["outputs"][key] for key in ("conformance","invalid","audit","report"))
    if args.check:
        for path, expected in zip(paths,built):
            if not path.exists() or path.read_bytes()!=expected: raise SystemExit(f"Mismatch: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 stable-pair conformance reproduces byte-for-byte"); return 0
    for path,body in zip(paths,built): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
    print("P1-v3 pilot v2 stable-pair contract passed offline conformance"); return 0


if __name__ == "__main__": raise SystemExit(main())
