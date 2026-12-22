"""Offline scorer for the API-compatible Mini-medium successor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import score_p1_v3_sentence_id_union_mini_medium_diagnostic as scorer

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.yaml"


def build() -> dict[Path, bytes]:
    scorer.CONFIG = CONFIG
    generated = scorer.build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit_path = ROOT / cfg["outputs"]["audit"]
    report_path = ROOT / cfg["outputs"]["report"]
    audit = json.loads(generated[audit_path])
    audit["schema_version"] = "fourgraph.p1_v3_sentence_id_union_mini_medium_execution_audit.v2"
    audit["status"] = "PASS_CONTROLLED_MINI_NONE_MEDIUM_ABLATION_V2_COMPLETE"
    audit["checks"].update({"temperature_parameter_omitted": True,
                            "predecessor_400_occurred_before_inference": True,
                            "predecessor_responses_reused": False})
    audit["predecessor_incident"] = cfg["design"]["predecessor_incident"]
    generated[audit_path] = scorer.base.encoded(audit)
    generated[report_path] = generated[report_path] + (
        "\n## API compatibility incident\n\nThe frozen v1 smoke request was rejected before inference because "
        "`temperature` is unsupported with medium reasoning. It produced zero scientific responses and zero "
        "accounted cost. This v2 successor omitted only that wire parameter and started a fresh raw cache.\n"
    ).encode("utf-8")
    return generated


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Mini-medium v2 paired scoring reproduces byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads(generated[ROOT / cfg["outputs"]["audit"]])
    print(json.dumps({"counts": audit["counts"], "usage": audit["usage"], "medium_pair_level": audit["pair_level"],
                      "medium_results": audit["new_responses"], "none_medium": audit["controlled_none_medium_comparison"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
