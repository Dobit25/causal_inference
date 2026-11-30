"""Offline unit tests for P1V5 v5.6 Step 3.3 DEV selection, paired 1-SE rule, Gate 1, and CLI dry-run (0 API)."""
from __future__ import annotations

from fractions import Fraction
import subprocess
import sys
from pathlib import Path

from fourgraph.p1_v5_dev_selection import (
    build_boot_directional_scene_rows,
    build_llm_only_scene_rows,
    build_p1v5_scene_rows,
    evaluate_dev_selection,
    summarize_compelled_confirmation,
)


def _make_synthetic_stat(scene_id: str, extra_errors_on_boot: bool = True) -> dict:
    true_edges = [("X000", "X001"), ("X001", "X002"), ("X002", "X003")]
    boot_accepted = (
        [{"edge": ["X002", "X001"], "score": [0.75]}, {"edge": ["X003", "X002"], "score": [0.70]}]
        if extra_errors_on_boot
        else [{"edge": ["X001", "X002"], "score": [0.75]}, {"edge": ["X002", "X003"], "score": [0.70]}]
    )
    edge_stats = {
        "X000__X001": {"s_ij": 1.0, "counts": {"absent": 0, "a_to_b": 190, "b_to_a": 10}},
        "X001__X002": {
            "s_ij": 1.0,
            "counts": {"absent": 0, "a_to_b": 50 if extra_errors_on_boot else 150, "b_to_a": 150 if extra_errors_on_boot else 50},
        },
        "X002__X003": {
            "s_ij": 1.0,
            "counts": {"absent": 0, "a_to_b": 60 if extra_errors_on_boot else 140, "b_to_a": 140 if extra_errors_on_boot else 60},
        },
        "X000__X003": {"s_ij": 0.6, "counts": {"absent": 80, "a_to_b": 120, "b_to_a": 0}},
    }
    return {
        "scene_id": scene_id,
        "nodes": ["X000", "X001", "X002", "X003"],
        "bootstrap_b": 200,
        "true_directed": [list(e) for e in true_edges],
        "single_boss": {
            "directed": [["X000", "X001"]],
            "undirected": [["X001", "X002"], ["X002", "X003"]],
        },
        "constrained_boss": {
            "directed": [["X000", "X001"]],
            "undirected": [["X001", "X002"], ["X002", "X003"], ["X000", "X003"]],
        },
        "bootstrap_edge_stats": edge_stats,
        "bootstrap_directional_accepted": boot_accepted,
    }


def test_single_boss_filtering_and_1se_selection_passes_gate1() -> None:
    stats = [_make_synthetic_stat(f"DEV_{i:04d}", extra_errors_on_boot=True) for i in range(40)]
    p1_samples = {}
    lo_samples = {}
    for st in stats:
        sid = st["scene_id"]
        # P1 samples confirm compelled (X000->X001), orient undirected edges, and include off-Single-BOSS (X000->X003)
        good_p1 = [(("X000", "X001"), 5), (("X001", "X002"), 5), (("X002", "X003"), 5), (("X000", "X003"), 5)]
        p1_samples[sid] = [good_p1, good_p1, good_p1]
        # LLM-only makes reversed errors while P1V5 gets 100% right
        bad_lo = [(("X001", "X000"), 5), (("X002", "X001"), 5), (("X003", "X002"), 5)]
        lo_samples[sid] = [bad_lo, bad_lo, bad_lo]

    rows_m1 = build_p1v5_scene_rows(stats[0], p1_samples["DEV_0000"], m_star=1)
    assert all(r["edge"] != ("X000", "X003") for r in rows_m1)
    assert len(rows_m1) == 3 and sum(r["rq1_error"] for r in rows_m1) == 0
    assert {r["kind"] for r in rows_m1} == {"certified_compelled", "certified_semantic_orientation"}

    lo_rows = build_llm_only_scene_rows(stats[0], lo_samples["DEV_0000"], m_star=1)
    assert len(lo_rows) == 3 and sum(r["rq1_error"] for r in lo_rows) == 3

    boot_rows = build_boot_directional_scene_rows(stats[0])
    assert [(r["edge"], r["score"]) for r in boot_rows] == [
        (("X000", "X001"), (Fraction(190, 200),)),
        (("X002", "X001"), (Fraction(150, 200),)),
        (("X003", "X002"), (Fraction(140, 200),)),
    ]

    res = evaluate_dev_selection(stats, p1_samples, lo_samples, n_boot=500)
    assert res["selected_m_star"] == 1  # Zero-difference tie selects fewest-sample m*=1
    assert res["gate_1"]["pass"] is True
    assert res["status"] == "PASS_GATE_1"


def test_compelled_confirmation_withholds_unconfirmed_and_conflicting_edges() -> None:
    # Single-BOSS erroneously compels X001->X000 (wrong) and correctly compels X002->X003 (unconfirmed by text)
    st = {
        "scene_id": "DEV_TEST",
        "nodes": ["X000", "X001", "X002", "X003"],
        "bootstrap_b": 200,
        "true_directed": [["X000", "X001"], ["X002", "X003"]],
        "single_boss": {
            "directed": [["X001", "X000"], ["X002", "X003"]],
            "undirected": [["X001", "X002"]],
        },
        "constrained_boss": {
            "directed": [["X001", "X000"], ["X002", "X003"]],
            "undirected": [["X001", "X002"]],
        },
        "bootstrap_edge_stats": {
            "X000__X001": {"s_ij": 1.0, "counts": {"absent": 0, "a_to_b": 10, "b_to_a": 190}},
            "X001__X002": {"s_ij": 1.0, "counts": {"absent": 0, "a_to_b": 100, "b_to_a": 100}},
            "X002__X003": {"s_ij": 1.0, "counts": {"absent": 0, "a_to_b": 190, "b_to_a": 10}},
        },
    }
    # P1 opposes wrong compelled X001->X000 (predicts X000->X001), abstains on X002__X003, confirms X001->X002
    p1_samples = [[(("X000", "X001"), 5), (("X001", "X002"), 4)]]
    rows = build_p1v5_scene_rows(st, p1_samples, m_star=1)
    assert [(r["edge"], r["kind"]) for r in rows] == [(("X001", "X002"), "certified_semantic_orientation")]
    summary = summarize_compelled_confirmation([st], {"DEV_TEST": p1_samples}, m_star=1)
    assert summary == {
        "total_parent_compelled": 2,
        "certified_compelled": 0,
        "certified_compelled_correct": 0,
        "certified_compelled_errors": 0,
        "blocked_compelled_errors": 1,
        "withheld_true_compelled": 1,
        "compelled_text_conflicts": 1,
    }


def test_gate1_fails_when_p1v5_does_not_beat_bootstrap_directional() -> None:
    stats = [_make_synthetic_stat(f"DEV_{i:04d}", extra_errors_on_boot=False) for i in range(40)]
    p1_samples = {}
    lo_samples = {}
    for st in stats:
        sid = st["scene_id"]
        # P1V5 confirms X000->X001 and reverses X001->X002 while Bootstrap-BOSS directional gets everything right
        bad_p1 = [(("X000", "X001"), 5), (("X002", "X001"), 5), (("X002", "X003"), 5)]
        p1_samples[sid] = [bad_p1, bad_p1, bad_p1]
        good_lo = [(("X000", "X001"), 5), (("X001", "X002"), 5), (("X002", "X003"), 5)]
        lo_samples[sid] = [good_lo, good_lo, good_lo]

    res = evaluate_dev_selection(stats, p1_samples, lo_samples, n_boot=500)
    assert res["gate_1"]["pass"] is False
    assert res["status"] == "GATE_1_FAIL_BENCHMARK_PIVOT"


def test_step3_3_cli_dry_run_on_40_dev_scenes() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve().parents[1] / "scripts" / "run_p1_v5_step3_3_dev_selection.py"),
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[STEP 3.3 DRY-RUN OK] dev_scenes=40 samples=3 planned_calls=240" in proc.stdout

