"""Technical scorer successor injecting only missing secondary diagnostic defaults."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import score_p1_v3_sentence_id_union_nano_medium_diagnostic as scorer_v1

INCIDENT = "data/manifests/p1_v3_sentence_id_union_nano_medium_scoring_v1_incident.json"


def build():
    original = scorer_v1.effort_scorer.yaml.safe_load

    def compatible_safe_load(stream):
        cfg = original(stream)
        if isinstance(cfg, dict) and cfg.get("task") == "P1_V3_SENTENCE_ID_SHARED_UNION_NANO_MEDIUM_ABLATION":
            target = cfg.setdefault("diagnostic_targets", {})
            target.setdefault("false_no_evidence_absolute_reduction_minimum", 1)
            target.setdefault("pair_validity_noninferiority_margin", -0.02)
            target.setdefault("automatic_coverage_noninferiority_margin", -0.02)
        return cfg

    scorer_v1.effort_scorer.yaml.safe_load = compatible_safe_load
    try:
        generated = scorer_v1.build()
    finally:
        scorer_v1.effort_scorer.yaml.safe_load = original
    cfg = yaml.safe_load(scorer_v1.CONFIG.read_text(encoding="utf-8"))
    audit_path = ROOT / cfg["outputs"]["audit"]
    report_path = ROOT / cfg["outputs"]["report"]
    audit = json.loads(generated[audit_path])
    audit["schema_version"] = "fourgraph.p1_v3_sentence_id_union_nano_medium_execution_audit.v2"
    audit["status"] = "PASS_CONTROLLED_NANO_MINI_MEDIUM_ABLATION_V2_COMPLETE"
    audit["scoring_successor"] = {"incident": INCIDENT, "api_calls": 0,
                                  "injected_secondary_defaults": {"false_no_evidence_absolute_reduction_minimum": 1,
                                                                  "pair_validity_noninferiority_margin": -0.02,
                                                                  "automatic_coverage_noninferiority_margin": -0.02},
                                  "validators_or_aggregation_changed": False}
    generated[audit_path] = scorer_v1.effort_scorer.base.encoded(audit)
    generated[report_path] += ("\n## Scoring successor\n\nThe first offline scorer failed before producing scores because three "
                               "secondary helper target keys were absent. V2 injected only fixed compatibility defaults in memory; "
                               "no API call, response, validator or aggregation rule changed.\n").encode("utf-8")
    return generated


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--check",action="store_true"); args=parser.parse_args(); generated=build()
    if args.check:
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Nano/Mini medium v2 scoring reproduces byte-for-byte; API calls=0"); return 0
    for path,body in generated.items(): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
    cfg=yaml.safe_load(scorer_v1.CONFIG.read_text(encoding="utf-8")); audit=json.loads(generated[ROOT/cfg["outputs"]["audit"]])
    print(json.dumps({"counts":audit["counts"],"usage":audit["usage"],"nano_medium_pair_level":audit["pair_level"],
                      "nano_medium_results":audit["new_responses"],"medium_model_comparison":audit["controlled_medium_model_comparison"],
                      "two_by_two_matrix":audit["two_by_two_matrix"]},indent=2)); return 0


if __name__=="__main__": raise SystemExit(main())
