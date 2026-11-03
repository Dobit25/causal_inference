"""Synthetic, Oracle-free conformance for the corrected validation scorer."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from fourgraph.partial_graph import PartialGraph
from replay_p1_v4_independent_calibration_look120_overlay_oracle import scene_output
from score_p1_v4_validation_look160_overlay_corrected import verify_new_authorization


def group(direction: str | None = None) -> dict:
    return {"automatic_candidate": direction is not None, "agreement": "VERY_HIGH" if direction else "UNCERTAIN", "candidate_direction": direction, "completeness": "COMPLETE"}


def test_unconfirmed_compelled_is_unresolved_overlay_not_parent_mutation() -> None:
    parent = PartialGraph.build(("A", "B", "C"), {("A", "C"), ("B", "C")}, set())
    before = parent.to_dict()
    records, overlay = scene_output(parent, {"p1": ("A", "C"), "p2": ("B", "C")}, {"p1": group(), "p2": group("A_TO_B")}, {("A", "C"), ("B", "C")}, scene_id="FIXTURE", condition="Constrained-BOSS", variant="partial", automatic={"VERY_HIGH", "HIGH"})
    assert parent.to_dict() == before
    assert overlay["parent_immutable"] is True
    assert overlay["parent_cpdag"] == before
    assert {r["publication_state"] for r in records} == {"parent_compelled_unconfirmed", "certified_compelled"}
    assert sum(r["published"] for r in records) == 1


def test_semantic_direction_only_on_parent_undirected_edge() -> None:
    parent = PartialGraph.build(("A", "B"), set(), {("A", "B")})
    records, overlay = scene_output(parent, {"p1": ("A", "B")}, {"p1": group("A_TO_B")}, {("A", "B")}, scene_id="FIXTURE", condition="Constrained-BOSS", variant="full", automatic={"VERY_HIGH", "HIGH"})
    assert overlay["semantic_overlay_valid"] is True
    assert records[0]["source"] == "semantic_selected"
    assert records[0]["published_direction"] == ["A", "B"]


def test_global_semantic_conflict_suppresses_semantic_only() -> None:
    parent = PartialGraph.build(("A", "B", "C"), set(), {("A", "B"), ("B", "C"), ("A", "C")})
    pairs = {"p1": ("A", "B"), "p2": ("B", "C"), "p3": ("A", "C")}
    groups = {"p1": group("A_TO_B"), "p2": group("A_TO_B"), "p3": group("B_TO_A")}
    records, overlay = scene_output(parent, pairs, groups, {("A", "B"), ("B", "C"), ("A", "C")}, scene_id="FIXTURE", condition="Constrained-BOSS", variant="full", automatic={"VERY_HIGH", "HIGH"})
    assert overlay["semantic_overlay_valid"] is False
    assert all(not r["published"] for r in records)
    assert parent.to_dict() == overlay["parent_cpdag"]


def test_old_authorization_cannot_unlock_corrected_oracle(tmp_path: Path) -> None:
    path = tmp_path / "old_authorization.json"
    path.write_text(json.dumps({"status": "AUTHORIZED_VALIDATION_LOOK160_ORACLE_SCORING", "explicit_user_authorization": True}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="explicit corrected Oracle replay authorization missing"):
        verify_new_authorization(path, {"scorer_sha256": "irrelevant"}, ["FIXTURE"])


def test_missing_authorization_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="authorization missing"):
        verify_new_authorization(tmp_path / "absent.json", {}, ["FIXTURE"])
