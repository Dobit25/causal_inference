from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import (
    PROMPT_IDS, render_cause_effect_prompt, validate_response_by_pair,
)
from fourgraph.semantic_pair_contract_v3_reference import reference_validate

SUITE = ROOT / "data/manifests/p1_v3_cause_effect_conformance.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_cause_effect_conformance_audit.json"


def line(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def build() -> dict[Path, bytes]:
    rows = []
    prompt_renders = production_reference = 0
    invalid_checks = 0
    for index in range(96):
        group = index % 4
        a, b = f"Amber {index:03d}", f"Beryl {index:03d}"
        pair = StablePair(f"pair_{index:03d}", a, b, "X000", "X001")
        if group == 0:
            quote = f"Within this process, changes in {a} directly influence {b}."
            story = f"Measured quantities are {a} and {b}. {quote}"
            item = {"pair_id": pair.pair_id, "status": "DIRECTED", "cause": a, "effect": b, "evidence_quote": quote}
            expected = "A_TO_B"
        elif group == 1:
            quote = f"Within this process, changes in {b} directly influence {a}."
            story = f"Measured quantities are {a} and {b}. {quote}"
            item = {"pair_id": pair.pair_id, "status": "DIRECTED", "cause": b, "effect": a, "evidence_quote": quote}
            expected = "B_TO_A"
        elif group == 2:
            left, right = sorted((a, b))
            quote = f"{left} and {right} are directly connected in the process, but this description does not establish which one influences the other."
            story = f"Measured quantities are {a} and {b}. {quote}"
            item = {"pair_id": pair.pair_id, "status": "PROCESSING_UNCERTAIN", "cause": None, "effect": None, "evidence_quote": quote}
            expected = "UNDETERMINED"
        else:
            story = f"Measured quantities are {a}, {b}, and Cobalt {index:03d}. No direct connection for the requested pair is described."
            item = {"pair_id": pair.pair_id, "status": "NO_EVIDENCE", "cause": None, "effect": None, "evidence_quote": None}
            expected = "UNDETERMINED"
        response = {"schema_version": "fourgraph.semantic_whole_graph_response.v3", "judgments": [item]}
        result = validate_response_by_pair(response, [pair], story)
        reference = reference_validate(item, pair.public_record(), story)
        actual = result["pairs"][0]["direction"]
        if not result["response_valid"] or actual != expected or reference != expected:
            raise RuntimeError(f"production/reference mismatch at case {index}")
        production_reference += 1
        for prompt_id in PROMPT_IDS:
            rendered = render_cause_effect_prompt(prompt_id=prompt_id, story=story, pairs=[pair])
            if "X000" in rendered or "X001" in rendered:
                raise RuntimeError("canonical identifier leaked")
            prompt_renders += 1
        broken = dict(item)
        if group in (0, 1):
            broken.update({"cause": item["effect"], "effect": item["cause"]})
        elif group == 2:
            broken["evidence_quote"] = None
        else:
            broken["status"] = "DIRECTED"
        invalid = {"schema_version": "fourgraph.semantic_whole_graph_response.v3", "judgments": [broken]}
        if validate_response_by_pair(invalid, [pair], story)["response_valid"]:
            raise RuntimeError(f"invalid mutation accepted at case {index}")
        try:
            reference_validate(broken, pair.public_record(), story)
        except ValueError:
            pass
        else:
            raise RuntimeError(f"reference accepted invalid mutation at case {index}")
        invalid_checks += 1
        rows.append({
            "schema_version": "fourgraph.p1_v3_cause_effect_conformance_case.v1",
            "case_id": f"CE{index:03d}", "class": ["A_TO_B", "B_TO_A", "PROCESSING_UNCERTAIN", "NO_EVIDENCE"][group],
            "story": story, "pair": pair.public_record(), "expected_direction": expected, "valid_response": response,
        })
    suite = b"".join(line(row) for row in rows)
    audit = {
        "schema_version": "fourgraph.p1_v3_cause_effect_conformance_audit.v1",
        "task": "P1_V3_CAUSE_EFFECT_CONTRACT_OFFLINE_CONFORMANCE", "status": "PASS",
        "counts": {"cases": 96, "cases_per_class": 24, "prompt_renders": prompt_renders,
                   "production_reference_agreements": production_reference, "invalid_rejections_by_both": invalid_checks},
        "checks": ["evidence_extraction", "cause_effect", "reverse_A_B_mapping", "abstention_taxonomy", "invalid_rejection"],
        "evidence_boundary": {"api_or_model_calls": 0, "study_scenes_accessed": False,
                              "boss_or_bootstrap_runs": 0, "final_holdout_accessed": False},
        "suite_sha256": hashlib.sha256(suite).hexdigest().upper(),
        "verdict": {"offline_contract_ready": True, "live_execution_authorized": False},
    }
    return {SUITE: suite, AUDIT: line(audit)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("cause/effect conformance reproduces byte-for-byte; API calls=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        print(json.dumps(json.loads(generated[AUDIT]), indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
