"""Freeze the sentence-ID protocol and run provider-free conformance."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import (
    aggregate_six_votes, number_story, validate_pair_judgment,
)
from fourgraph.semantic_sentence_id_contract_reference import (
    reference_aggregate, reference_validate,
)

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_diagnostic.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def cases() -> list[dict[str, object]]:
    a, b, c = "Amber index", "Beryl index", "Cobalt index"
    directed = f"Within this process, changes in {a} directly influence {b}."
    reverse = f"Within this process, changes in {b} directly influence {a}."
    ambiguous = f"{a} and {b} are directly connected in the process, but this description does not establish which one influences the other."
    header = f"This synthetic process contains the following measured quantities: {a}, {b}, {c}."
    noedge = f"{a} is recorded independently. {b} is recorded later."
    pair = StablePair("pair_001", a, b, "X000", "X001")
    fixtures = [
        ("forward", f"{header} {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":a,"effect":b,"evidence_sentence_ids":["S002"]}, "VALID"),
        ("reverse", f"{header} {reverse}", {"pair_id":"pair_001","status":"DIRECTED","cause":b,"effect":a,"evidence_sentence_ids":["S002"]}, "VALID"),
        ("ambiguous", f"{header} {ambiguous}", {"pair_id":"pair_001","status":"PROCESSING_UNCERTAIN","cause":None,"effect":None,"evidence_sentence_ids":["S002"]}, "VALID"),
        ("absent", f"{header} {noedge}", {"pair_id":"pair_001","status":"NO_DIRECT_DIRECTION_EVIDENCE","cause":None,"effect":None,"evidence_sentence_ids":[]}, "VALID"),
        ("multi_id", f"{header} {a} is the upstream quantity. {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":a,"effect":b,"evidence_sentence_ids":["S002","S003"]}, "VALID"),
        ("bad_unknown_id", f"{header} {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":a,"effect":b,"evidence_sentence_ids":["S999"]}, "INVALID_EVIDENCE_ID"),
        ("bad_mapping", f"{header} {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":a,"effect":c,"evidence_sentence_ids":["S002"]}, "INVALID_MAPPING"),
        ("bad_false_absent", f"{header} {directed}", {"pair_id":"pair_001","status":"NO_DIRECT_DIRECTION_EVIDENCE","cause":None,"effect":None,"evidence_sentence_ids":[]}, "INVALID_FALSE_NO_EVIDENCE"),
        ("bad_wrong_direction", f"{header} {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":b,"effect":a,"evidence_sentence_ids":["S002"]}, "INVALID_DIRECTION_EVIDENCE"),
        ("bad_duplicate", f"{header} {directed}", {"pair_id":"pair_001","status":"DIRECTED","cause":a,"effect":b,"evidence_sentence_ids":["S002","S002"]}, "INVALID_SCHEMA"),
    ]
    out = []
    for repeat in range(6):
        for name, story, row, expected in fixtures:
            prod = validate_pair_judgment(row, pair, story)
            ref = reference_validate(row, {"pair_id":pair.pair_id,"A":a,"B":b}, story)
            if prod["validator_status"] != expected or ref["validator_status"] != expected:
                raise RuntimeError(f"validator disagreement: {name}")
            out.append({"case_id":f"SID{repeat:02d}_{name}","kind":"pair_validation","story":story,
                        "numbered_sentences":[x.__dict__ for x in number_story(story)],"judgment":row,
                        "expected_validator_status":expected,"production_reference_agree":True})
    patterns = {
        "very_high": ["A_TO_B"] * 6,
        "high_missing": ["A_TO_B"] * 5 + [None],
        "medium_missing": ["A_TO_B"] * 4 + [None, None],
        "uncertain": ["A_TO_B"] * 3 + ["UNDETERMINED"] * 3,
        "conflict": ["A_TO_B"] * 5 + ["B_TO_A"],
    }
    for name, directions in patterns.items():
        votes=[]
        for index,direction in enumerate(directions,1):
            valid=direction is not None
            votes.append({"prompt_id":f"P{index}","pair_valid":valid,
                          "validator_status":"VALID" if valid else "INVALID_SCHEMA","direction":direction})
        prod,ref=aggregate_six_votes(votes),reference_aggregate(votes)
        for key in ("valid_votes","completeness","agreement","automatic_candidate","review_candidate","candidate_direction"):
            if prod[key]!=ref[key]: raise RuntimeError(f"aggregate disagreement: {name}:{key}")
        out.append({"case_id":f"SID_AGG_{name}","kind":"six_vote_aggregation","votes":votes,
                    "expected":{k:prod[k] for k in ("valid_votes","completeness","agreement","automatic_candidate","review_candidate","candidate_direction")},
                    "production_reference_agree":True})
    return out


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); output=cfg["outputs"]
    records=cases(); body=b"".join(encoded(row) for row in records)
    deps=[]
    for rel in (cfg["contract"]["prompt"],cfg["contract"]["response_schema"],cfg["contract"]["production_validator"],cfg["contract"]["reference_validator"]):
        deps.append({"path":rel,"sha256":sha(ROOT/rel),"bytes":(ROOT/rel).stat().st_size})
    freeze={"schema_version":"fourgraph.p1_v3_sentence_id_protocol_freeze.v1","task":cfg["task"],
            "status":"FROZEN_OFFLINE","config_sha256":sha(CONFIG),"decisions":{
            "semantic_pair_pool":cfg["design"]["semantic_pair_pool"],"call_granularity":cfg["design"]["call_granularity"],
            "evidence_sentence_ids_maximum":3,"cause_effect_responsibility":cfg["design"]["cause_effect_responsibility"],
            "automatic_candidate":cfg["agreement"]["automatic_candidate"],"review_required":cfg["agreement"]["review_required"],
            "abstain":cfg["agreement"]["abstain"],"semantic_model":cfg["model"]["model_snapshot"],
            "certified_auto_targets":cfg["targets"]["certified_auto"],"auto_plus_review_targets":cfg["targets"]["auto_plus_review"],
            "coverage_by_story_variant":True,"ambiguous_required_to_contribute_direction":False},
            "dependencies":deps,"authorization":{"live_calls":False,"next_action":"BUILD_AND_FREEZE_EXACT_108_INPUTS"},
            "evidence_boundary":{"api_calls":0,"boss_or_bootstrap_fits":0,"cohort_or_holdout_access":False}}
    freeze_body=encoded(freeze)
    audit={"schema_version":"fourgraph.p1_v3_sentence_id_conformance_audit.v1","task":cfg["task"],"status":"PASS_OFFLINE",
           "counts":{"cases":len(records),"pair_validation_cases":sum(r["kind"]=="pair_validation" for r in records),
                     "aggregation_cases":sum(r["kind"]=="six_vote_aggregation" for r in records),
                     "production_reference_agreements":len(records)},
           "hashes":{"config":sha(CONFIG),"protocol_freeze":hashlib.sha256(freeze_body).hexdigest().upper(),
                     "cases":hashlib.sha256(body).hexdigest().upper()},
           "evidence_boundary":{"api_calls":0,"experimental_responses_read":0,"oracle_access":False}}
    return {ROOT/output["protocol_freeze"]:freeze_body,ROOT/output["conformance_cases"]:body,
            ROOT/output["conformance_audit"]:encoded(audit)}


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args();generated=build()
    if args.check:
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("sentence-ID protocol/conformance reproduce byte-for-byte; API calls=0")
    else:
        for path,body in generated.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
        print(json.dumps(json.loads(generated[ROOT/yaml.safe_load(CONFIG.read_text(encoding='utf-8'))['outputs']['conformance_audit']]),indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
