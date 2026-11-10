"""Read-only review of the separately authorized corrected look160 replay."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import score_p1_v4_validation_look160_overlay_corrected as scorer  # noqa: E402

AUTH = ROOT / "data/manifests/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization.json"
AUTH_AUDIT = ROOT / "data/manifests/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization_audit.json"
GAP_AUDIT = ROOT / "data/manifests/p1_v4_validation_look160_partial_gap_offline_audit.json"
OUTPUT = ROOT / "data/manifests/p1_v4_validation_look160_corrected_overlay_execution_review_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(path: Path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def audit() -> dict:
    cfg = yaml.safe_load(scorer.CONFIG.read_text(encoding="utf-8"))
    old_cfg = yaml.safe_load((ROOT / cfg["pinned_artifacts"]["historical_execution_config"]["path"]).read_text(encoding="utf-8"))
    old_results = ROOT / old_cfg["outputs"]["results"]
    assert sha(old_results) == cfg["pinned_artifacts"]["historical_validation_results"]["sha256"]
    new = {name: ROOT / path for name, path in cfg["outputs"].items()}
    assert all(path.is_file() for path in new.values())
    result = json.loads(new["results"].read_text(encoding="utf-8"))
    execution_audit = json.loads(new["audit"].read_text(encoding="utf-8"))
    prior = json.loads(old_results.read_text(encoding="utf-8"))
    gap = json.loads(GAP_AUDIT.read_text(encoding="utf-8"))
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    auth_audit = json.loads(AUTH_AUDIT.read_text(encoding="utf-8"))
    assert auth["status"] == scorer.EXPECTED_STATUS and auth["explicit_user_authorization"] is True
    assert auth_audit["status"] == "PASS_AUTHORIZATION_CHECKPOINT" and auth_audit["oracle_access_during_authorization"] == 0
    assert len(auth["exact_scene_ids"]) == len(set(auth["exact_scene_ids"])) == 160
    assert execution_audit["status"] == "PASS_CORRECTED_ORACLE_REPLAY" and execution_audit["oracle_scenes_accessed"] == 160
    assert execution_audit["semantic_api_calls"] == execution_audit["statistical_reruns"] == execution_audit["holdout_access"] == 0
    assert result["status"] in {"PASS_VALIDATION_CERTIFICATION", "CONTINUE_TO_REGISTERED_LOOK_200", "STOP_FOR_FUTILITY"}
    assert result["metric_dataset_sha256"] == execution_audit["metric_dataset_sha256"] == sha(new["metric_dataset"])
    assert result["overlay_outputs_sha256"] == execution_audit["overlay_outputs_sha256"] == sha(new["overlay_outputs"])
    rows = list(jsonl(new["metric_dataset"]))
    overlays = list(jsonl(new["overlay_outputs"]))
    assert len(rows) == execution_audit["metric_records"] == 5998
    assert len(overlays) == execution_audit["overlay_outputs"] == 880
    assert len({(r["scene_id"], r["condition"], r["variant"], r["pair_id"]) for r in rows}) == 5998
    assert len({(o["scene_id"], o["condition"], o["variant"]) for o in overlays}) == 880
    assert all(o["parent_immutable"] and o["closure"] == 0 for o in overlays)
    assert all(r["source"] in {"certified_compelled", "semantic_selected"} for r in rows)
    assert all(r["oracle_match"] is None for r in rows if not r["published"])

    summary = {}
    for condition, values in result["conditions"].items():
        for variant, metrics in values["variants"].items():
            subset = [r for r in rows if r["condition"] == condition and r["variant"] == variant]
            published = [r for r in subset if r["published"]]
            correct = sum(r["oracle_match"] is True for r in published)
            end = metrics["end_to_end_overlay"]
            assert (len(subset), len(published), correct) == (gap["official_validation_summary"][f"{condition}/{variant}"]["edges"], end["published"], end["correct"])
            assert all(r["oracle_relationship"] in {"MATCH", "REVERSED", "FALSE_ADJACENCY"} for r in published)
            diagnostic = gap["oracle_free_overlay_replay"]["condition_variant"][f"{condition}/{variant}"]
            assert len(published) == diagnostic["overlay_published"]
            assert abs(metrics["coverage"]["mean_coverage"] - diagnostic["overlay_scene_mean_coverage"]) < 1e-10
            assert metrics["graph_validity"]["pass"] is True
            old = prior["conditions"][condition]["variants"][variant]
            summary[f"{condition}/{variant}"] = {
                "edges": len(subset),
                "historical_published": old["end_to_end_overlay"]["published"],
                "corrected_published": len(published),
                "corrected_correct": correct,
                "historical_coverage_scene_mean": old["coverage"]["mean_coverage"],
                "corrected_coverage_scene_mean": metrics["coverage"]["mean_coverage"],
                "certified_compelled": metrics["certified_compelled"],
                "semantic_selected": metrics["semantic_selected"],
                "precision_gate_pass": metrics["precision_confidence_sequence"]["pass"],
                "coverage_gate_pass": metrics["coverage"]["pass"],
                "high_contributing_scenes": metrics["High_guardrail"]["contributing_scenes"],
                "high_gate_pass": metrics["High_guardrail"]["pass"],
                "semantic_conflicts_pre_suppression": metrics["graph_validity"]["pre_suppression_semantic_conflicts"],
            }
    assert len(summary) == 4
    return {
        "schema_version": "fourgraph.p1_v4_validation_look160_corrected_overlay_execution_review_audit.v1",
        "status": "PASS_CORRECTED_REPLAY_REVIEW",
        "decision": result["status"],
        "historical_decision": prior["status"],
        "exact_validation_scenes": 160,
        "metric_records": 5998,
        "overlay_outputs": 880,
        "authorization_sha256": sha(AUTH),
        "authorization_audit_sha256": sha(AUTH_AUDIT),
        "correction_config_sha256": sha(scorer.CONFIG),
        "correction_scorer_sha256": sha(Path(scorer.__file__)),
        "output_sha256": {name: sha(path) for name, path in sorted(new.items())},
        "historical_results_sha256": sha(old_results),
        "condition_variant": summary,
        "ambiguous_diagnostic": {name: values["ambiguous_abstention_diagnostic"] for name, values in result["conditions"].items()},
        "boundary": {"semantic_api_calls": 0, "statistical_reruns": 0, "new_scenes": 0, "holdout_access": 0, "old_metric_overwrites": 0},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["execute", "check"])
    args = parser.parse_args()
    blob = scorer.canonical(audit())
    if args.mode == "execute":
        if OUTPUT.exists():
            raise RuntimeError("execution review audit exists; use check")
        OUTPUT.write_bytes(blob)
    elif not OUTPUT.is_file() or OUTPUT.read_bytes() != blob:
        raise RuntimeError("execution review audit byte replay drift")
    result = json.loads(blob)
    print(json.dumps({"status": result["status"], "decision": result["decision"], "audit_sha256": sha(OUTPUT)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
