"""Read-only diagnostic of Partial coverage across frozen P1V4 cohorts.

This script never opens an Oracle, calls a provider, or changes official metrics.
It reconstructs publication flags from frozen parents/six-vote groups using the
registered evidence-annotated-overlay contract and compares them with the
already-frozen validation metric dataset.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.evidence_annotated_partial import validate_evidence_annotated_overlay
from fourgraph.partial_graph import PartialGraph, validate_cpdag

CHECKPOINT = ROOT / "data/manifests/p1_v4_validation_look160_oracle_scoring_authorization_checkpoint.json"
PLAN = ROOT / "data/manifests/p1_v4_validation_look160_mini_semantic_plan_v2.json"
GROUPS = ROOT / "data/manifests/p1_v4_validation_look160_six_vote_groups.jsonl"
VALIDATION = ROOT / "data/manifests/p1_v4_validation_look160_overlay_oracle_metric_dataset_v2.jsonl"
HISTORICAL = {
    "calibration_440": ROOT / "data/manifests/p1_v4_look440_cumulative_overlay_oracle_metric_dataset.jsonl",
    "supplemental_80": ROOT / "data/manifests/p1_v4_partial_high_supplemental80_overlay_oracle_metric_dataset.jsonl",
}
OLD_SCORER = ROOT / "scripts/score_p1_v4_independent_calibration_look120_oracle.py"
VALIDATION_SCORER = ROOT / "scripts/score_p1_v4_validation_look160_oracle.py"
CORRECT_SCORER = ROOT / "scripts/replay_p1_v4_independent_calibration_look120_overlay_oracle.py"
EXECUTION_CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_execution_v4.yaml"
OUTPUT = ROOT / "data/manifests/p1_v4_validation_look160_partial_gap_offline_audit.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def cohort_summary(path: Path) -> dict:
    totals = collections.defaultdict(lambda: {"edges": 0, "published": 0, "scenes": set(), "scene_coverage": collections.defaultdict(lambda: [0, 0]), "states": collections.Counter()})
    for row in rows(path):
        if row["variant"] not in ("full", "partial"):
            continue
        key = (row["condition"], row["variant"])
        part = totals[key]
        part["edges"] += 1
        part["published"] += int(row["published"])
        part["scenes"].add(row["scene_id"])
        part["scene_coverage"][row["scene_id"]][0] += int(row["published"])
        part["scene_coverage"][row["scene_id"]][1] += 1
        part["states"][row["publication_state"]] += 1
    return {
        f"{condition}/{variant}": {
            "scenes": len(part["scenes"]),
            "edges": part["edges"],
            "published": part["published"],
            "pooled_coverage": part["published"] / part["edges"],
            "scene_mean_coverage": round(sum(p / n for p, n in part["scene_coverage"].values()) / len(part["scenes"]), 12),
            "publication_states": dict(sorted(part["states"].items())),
        }
        for (condition, variant), part in sorted(totals.items())
    }


def candidate_direction(group: dict, pair: tuple[str, str]) -> tuple[str, str] | None:
    if not group["automatic_candidate"] or group["agreement"] not in {"VERY_HIGH", "HIGH"}:
        return None
    if group["candidate_direction"] == "A_TO_B":
        return pair
    if group["candidate_direction"] == "B_TO_A":
        return pair[::-1]
    raise ValueError("automatic group lacks direction")


def replay_without_oracle() -> dict:
    checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    scene_ids = checkpoint["exact_scene_ids"]
    assert len(scene_ids) == len(set(scene_ids)) == 160
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pools = {
        scene_id: {pair["pair_id"]: (pair["node_a_canonical"], pair["node_b_canonical"]) for pair in value["pairs"]}
        for scene_id, value in plan["pair_pools"].items()
    }
    assert set(pools) == set(scene_ids)
    groups = {(r["scene_id"], r["variant"], r["pair_id"]): r for r in rows(GROUPS)}
    assert len(groups) == 3042
    official = {(r["scene_id"], r["condition"], r["variant"], r["pair_id"]): r for r in rows(VALIDATION)}
    assert len(official) == 5998

    parents = {}
    graph_hashes = {}
    for item in checkpoint["parent_graph_inventory"]:
        path = ROOT / item["path"]
        actual = digest(path)
        assert actual == item["sha256"], f"parent hash drift: {path}"
        graph_hashes[item["path"]] = actual
        graph = json.loads(path.read_text(encoding="utf-8"))["graph"]
        parent = PartialGraph.build(graph["nodes"], map(tuple, graph["directed"]), map(tuple, graph["undirected"]))
        validate_cpdag(parent)
        key = (item["scene_id"], item["condition"])
        assert key not in parents
        parents[key] = parent
    assert len(parents) == 320

    output = {}
    compared = set()
    for (scene_id, condition), parent in sorted(parents.items()):
        pair_map = pools[scene_id]
        by_skeleton = {tuple(sorted(pair)): pair_id for pair_id, pair in pair_map.items()}
        assert len(by_skeleton) == len(pair_map)
        variants = ["full", "partial"] + (["ambiguous"] if scene_id in checkpoint["ambiguous_scene_ids"] else [])
        for variant in variants:
            key = f"{condition}/{variant}"
            part = output.setdefault(key, {
                "scenes": 0, "edges": 0, "official_published": 0, "overlay_published": 0,
                "official_fail_closed_scenes": 0, "official_fail_closed_edges": 0,
                "overlay_semantic_conflict_scenes": 0, "overlay_semantic_conflict_edges": 0,
                "rescued_edges": 0, "lost_edges": 0, "rescued_compelled": 0,
                "rescued_semantic": 0, "rescued_scenes": 0, "scene_coverage": [],
                "changed_scene_ids": [],
            })
            part["scenes"] += 1
            candidates = set()
            for edge in parent.undirected:
                pair_id = by_skeleton[edge]
                group = groups[(scene_id, variant, pair_id)]
                direction = candidate_direction(group, pair_map[pair_id])
                if direction:
                    candidates.add(direction)
            decision = validate_evidence_annotated_overlay(parent, candidates)
            if not decision.valid:
                part["overlay_semantic_conflict_scenes"] += 1
                part["overlay_semantic_conflict_edges"] += len(candidates)
            parent_edges = list(parent.directed) + list(parent.undirected)
            scene_official = 0
            scene_overlay = 0
            scene_rescued = 0
            for edge in parent_edges:
                pair_id = by_skeleton[tuple(sorted(edge))]
                group = groups[(scene_id, variant, pair_id)]
                direction = candidate_direction(group, pair_map[pair_id])
                proposed = direction == edge if edge in parent.directed else bool(decision.valid and direction in candidates)
                original = official[(scene_id, condition, variant, pair_id)]
                assert tuple(original["parent_edge"]) == edge or (edge in parent.undirected and tuple(sorted(original["parent_edge"])) == edge)
                old = bool(original["published"])
                identity = (scene_id, condition, variant, pair_id)
                assert identity not in compared
                compared.add(identity)
                part["edges"] += 1
                part["official_published"] += int(old)
                part["overlay_published"] += int(proposed)
                scene_official += int(old)
                scene_overlay += int(proposed)
                if original["publication_state"] == "fail_closed_output_inconsistent":
                    part["official_fail_closed_edges"] += 1
                if proposed and not old:
                    part["rescued_edges"] += 1
                    scene_rescued += 1
                    part["rescued_compelled" if edge in parent.directed else "rescued_semantic"] += 1
                elif old and not proposed:
                    part["lost_edges"] += 1
            if scene_rescued:
                part["rescued_scenes"] += 1
                part["changed_scene_ids"].append(scene_id)
            if any(official[(scene_id, condition, variant, by_skeleton[tuple(sorted(edge))])]["publication_state"] == "fail_closed_output_inconsistent" for edge in parent_edges):
                part["official_fail_closed_scenes"] += 1
            part["scene_coverage"].append((scene_official / len(parent_edges), scene_overlay / len(parent_edges)))
    assert len(compared) == len(official)
    for part in output.values():
        part["official_scene_mean_coverage"] = round(sum(a for a, _ in part["scene_coverage"]) / part["scenes"], 12)
        part["overlay_scene_mean_coverage"] = round(sum(b for _, b in part["scene_coverage"]) / part["scenes"], 12)
        part["overlay_minus_official_percentage_points"] = round(100 * (part["overlay_scene_mean_coverage"] - part["official_scene_mean_coverage"]), 10)
        del part["scene_coverage"]
        part["changed_scene_ids"].sort()
    return {"condition_variant": output, "parent_graphs_verified": len(parents), "parent_hashes_sha256": hashlib.sha256(json.dumps(graph_hashes, sort_keys=True).encode()).hexdigest().upper(), "compared_pair_edges": len(compared)}


def audit() -> dict:
    inputs = [CHECKPOINT, PLAN, GROUPS, VALIDATION, OLD_SCORER, VALIDATION_SCORER, CORRECT_SCORER, EXECUTION_CONFIG, *HISTORICAL.values()]
    code = VALIDATION_SCORER.read_text(encoding="utf-8")
    old = OLD_SCORER.read_text(encoding="utf-8")
    config = EXECUTION_CONFIG.read_text(encoding="utf-8")
    assert "import score_p1_v4_independent_calibration_look120_oracle as base" in code
    assert "base.output_for_scene_variant" in code
    assert "consistent_extension(partial)" in old and "fail_closed_output_inconsistent" in old
    assert "evidence_annotated_overlay_on_immutable_parent_cpdag" in config
    historical = {name: cohort_summary(path) for name, path in HISTORICAL.items()}
    official = cohort_summary(VALIDATION)
    replay = replay_without_oracle()
    for key, part in replay["condition_variant"].items():
        if key in official:
            assert part["official_published"] == official[key]["published"]
            assert part["edges"] == official[key]["edges"]
            assert abs(part["official_scene_mean_coverage"] - official[key]["scene_mean_coverage"]) < 1e-12
        # The registered overlay validator may suppress a semantic candidate
        # that the obsolete scorer published; retain both directions of drift.
    return {
        "schema_version": "fourgraph.p1_v4_validation_partial_gap_offline_audit.v1",
        "status": "PASS_DIAGNOSTIC_IMPLEMENTATION_CONTRACT_MISMATCH",
        "scope": "frozen calibration440, supplemental80, validation160; Oracle-free publication replay",
        "input_sha256": {str(path.relative_to(ROOT)).replace('\\', '/'): digest(path) for path in inputs},
        "historical_published_summary": historical,
        "official_validation_summary": official,
        "oracle_free_overlay_replay": replay,
        "finding": "Validation scorer imports old whole-output consistent-extension fail-close function although execution config requires evidence-annotated overlay; calibration/supplemental use overlay validator.",
        "boundary": {"new_oracle_access": 0, "new_api_calls": 0, "statistical_fits": 0, "new_scenes": 0, "official_metrics_overwritten": False},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["execute", "check", "diff"])
    args = parser.parse_args()
    payload = json.dumps(audit(), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    if args.mode == "execute":
        if OUTPUT.exists():
            raise RuntimeError("audit output exists; use check, do not overwrite")
        OUTPUT.write_bytes(payload.encode("utf-8"))
    elif OUTPUT.read_bytes() != payload.encode("utf-8"):
        if args.mode == "diff":
            expected = json.loads(OUTPUT.read_text(encoding="utf-8"))
            actual = json.loads(payload)
            for section in expected:
                if expected[section] != actual[section]:
                    if section == "oracle_free_overlay_replay":
                        for key, value in expected[section]["condition_variant"].items():
                            if value != actual[section]["condition_variant"][key]:
                                print(key, {field: [old, actual[section]["condition_variant"][key][field]] for field, old in value.items() if old != actual[section]["condition_variant"][key][field]})
                    else:
                        print("different section", section)
            return 1
        raise RuntimeError("audit replay differs byte-for-byte")
    result = json.loads(payload)
    print(json.dumps({"status": result["status"], "validation_partial": {k: v for k, v in result["oracle_free_overlay_replay"]["condition_variant"].items() if k.endswith("/partial")}, "output_sha256": digest(OUTPUT)}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
