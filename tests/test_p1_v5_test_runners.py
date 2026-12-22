"""Offline tests for P1V5 v5.6 Tier 1 & Tier 2(b) TEST runners (0 external API calls)."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import subprocess
import sys

from fourgraph.p1_v5_scm_generator import NODE_STRATA
from fourgraph.p1_v5_test_runner_lib import (
    TIER2B_40_SEED,
    load_test_cohort_inputs,
    run_rule_baseline_on_test,
    select_tier2b_stratified_scenes,
)

ROOT = Path(__file__).resolve().parents[1]
STAT_PATH = ROOT / "data" / "manifests" / "p1_v5_test_statistical_parents" / "test_stat_parents.jsonl"
CELL_A_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_a_blocks.jsonl"
CELL_B_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_b_blocks.jsonl"


def _stratum_for_n(n: int) -> str:
    for sid, sizes in NODE_STRATA:
        if n in sizes:
            return sid
    raise AssertionError(n)


def test_tier2b_stratified_selection_and_oracle_isolation() -> None:
    cohort = load_test_cohort_inputs(stat_path=STAT_PATH, cell_a_path=CELL_A_PATH, cell_b_path=CELL_B_PATH)
    stats = cohort["scene_stats"]
    assert len(stats) == 80
    selected = select_tier2b_stratified_scenes(stats, seed=TIER2B_40_SEED, per_stratum=10)
    assert len(selected) == 40
    assert len(set(selected)) == 40
    assert all(sid.startswith("TEST_") for sid in selected)

    by_sid = {str(st["scene_id"]): st for st in stats}
    stratum_counts = Counter(_stratum_for_n(len(by_sid[sid]["nodes"])) for sid in selected)
    assert stratum_counts == {"8_10": 10, "11_13": 10, "14_16": 10, "17_20": 10}

    # Verify strict isolation between primary union-skeleton P1 and Skeleton_Oracle ground-truth skeleton
    diff_found = False
    for st in stats:
        sid = str(st["scene_id"])
        bundle = cohort["specs"][(sid, "A")]
        assert bundle["p1_spec"]["method"] == "P1"
        assert bundle["oracle_spec"]["method"] == "Skeleton_Oracle"
        p1_pairs = {tuple(sorted((r["canon_a"], r["canon_b"]))) for r in bundle["p1_spec"]["queried_pairs"]}
        or_pairs = {tuple(sorted((r["canon_a"], r["canon_b"]))) for r in bundle["oracle_spec"]["queried_pairs"]}
        true_pairs = {tuple(sorted((str(u), str(v)))) for u, v in st["true_directed"]}
        assert or_pairs == true_pairs
        if p1_pairs != or_pairs:
            diff_found = True
    assert diff_found


def test_rule_baseline_on_test_subset() -> None:
    cohort = load_test_cohort_inputs(stat_path=STAT_PATH, cell_a_path=CELL_A_PATH, cell_b_path=CELL_B_PATH)
    res = run_rule_baseline_on_test(cohort["scene_stats"][:5], cohort["scenes_obj"], cohort["blocks_by_cell"])
    assert set(res) == {"cell_A", "cell_B"}
    assert len(res["cell_A"]["per_scene"]) == 5
    assert res["cell_A"]["total_errors"] == 0


def test_runners_live_fail_closed_without_osf_confirmation() -> None:
    for script_name in ("run_p1_v5_tier1_test.py", "run_p1_v5_tier2b_test.py"):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script_name), "--live"],
            capture_output=True,
            text=True,
        )
        assert proc.returncode != 0
        assert "--confirm-osf-post-dev-amended" in proc.stderr


def test_runners_dry_run_zero_api() -> None:
    proc1 = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_p1_v5_tier1_test.py"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[TIER 1 DRY-RUN OK] test_scenes=80 samples=1 primary_calls=320 oracle_calls=160" in proc1.stdout

    proc2 = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_p1_v5_tier2b_test.py"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[TIER 2B DRY-RUN OK] scenes=40 samples=1 planned_calls=160 model=anthropic/claude-haiku-5.5 route=Google" in proc2.stdout

