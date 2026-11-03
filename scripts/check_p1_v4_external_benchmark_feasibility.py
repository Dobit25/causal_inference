"""Offline replay of the Sachs protocol/feasibility checkpoint; never downloads data."""

from __future__ import annotations

import hashlib
import itertools
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import (  # noqa: E402
    render_sentence_id_prompt,
    validate_pair_judgment,
)

CONFIG = ROOT / "configs/p1_v4_external_benchmark_protocol_and_feasibility.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_external_benchmark_feasibility_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def inspect() -> dict[str, object]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    pins = cfg["frozen_p1v4_anchors"]
    checks = {
        "anchor_hashes": all(sha(ROOT / item["path"]) == item["sha256"] for item in pins.values()),
        "source_metadata": cfg["source"]["observational_input"]["expected_rows"] == 853
        and len(cfg["source"]["observational_input"]["expected_columns"]) == 11
        and cfg["source"]["reference_network"]["expected_arcs"] == 17,
        "scale_exceeds_frozen_contract": cfg["scale_feasibility"]["all_unordered_pairs"] == 55
        and cfg["scale_feasibility"]["frozen_p1v4_max_pairs"] == 21,
        "boundary_zero": all(cfg["execution_gates"][key] == 0 for key in
                             ("api_calls", "statistical_fits", "holdout_access", "p1v4_cohort_changes")),
    }
    old_preflight = json.loads((ROOT / pins["last_provider_context_preflight"]["path"]).read_text(encoding="utf-8"))
    checks["old_preflight_only_21_pairs"] = old_preflight["status"] == "PASS" \
        and old_preflight["worst_case_nodes"] == 7 and old_preflight["worst_case_pairs"] == 21

    names = cfg["source"]["observational_input"]["expected_columns"]
    pairs = [StablePair(f"pair_{i:02d}", a, b, f"X{names.index(a):03d}", f"X{names.index(b):03d}")
             for i, (a, b) in enumerate(itertools.combinations(names, 2), 1)]
    rendered = render_sentence_id_prompt(prompt_id="P1", story="Eleven measured proteins are listed.", pairs=pairs)
    checks["exact_renderer_55_pairs_structural"] = len(pairs) == 55 and "pair_55" in rendered

    fixture_pair = StablePair("fixture_pair", "Raf", "Mek", "X000", "X001")
    fixture_story = "Raf activates Mek."
    directed = validate_pair_judgment({"pair_id": "fixture_pair", "status": "DIRECTED", "cause": "Raf",
                                       "effect": "Mek", "evidence_sentence_ids": ["S001"]},
                                      fixture_pair, fixture_story)
    no_evidence = validate_pair_judgment({"pair_id": "fixture_pair", "status": "NO_DIRECT_DIRECTION_EVIDENCE",
                                          "cause": None, "effect": None, "evidence_sentence_ids": []},
                                         fixture_pair, fixture_story)
    checks["real_prose_validator_blocker_reproduced"] = directed["validator_status"] == "INVALID_DIRECTION_EVIDENCE" \
        and no_evidence["pair_valid"] is True
    return {
        "checkpoint": cfg["checkpoint"],
        "status": "PROTOCOL_REGISTERED_EXECUTION_BLOCKED" if all(checks.values()) else "AUDIT_FAIL",
        "config_sha256": sha(CONFIG),
        "checks": checks,
        "synthetic_55_pair_render_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest().upper(),
        "synthetic_55_pair_render_characters": len(rendered),
        "provider_token_preflight": "NOT_RUN",
        "source_content_hashes": {
            "observational_gzip": cfg["source"]["observational_input"]["compressed_sha256"],
            "reference_bif_gzip": cfg["source"]["reference_network"]["compressed_sha256"],
        },
        "blocking_reasons": ["11_nodes_55_pairs_exceed_7_nodes_21_pairs_contract",
                             "real_text_validator_requires_registered_amendment",
                             "independent_literature_corpus_not_yet_frozen",
                             "naive_hybrid_rule_and_statistical_adapter_fixture_pending"],
        "study_statistical_fits": 0,
        "semantic_api_calls": 0,
        "oracle_access": 0,
        "holdout_access": 0,
    }


if __name__ == "__main__":
    result = inspect()
    if AUDIT.is_file():
        recorded = json.loads(AUDIT.read_text(encoding="utf-8"))
        if result != recorded:
            raise SystemExit("audit replay mismatch")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    raise SystemExit(0 if result["status"] == "PROTOCOL_REGISTERED_EXECUTION_BLOCKED" else 1)
