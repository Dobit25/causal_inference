"""Comprehensive 1:1 equivalence suite for the P1V5 Amendment 1 candidate scorer."""
from fractions import Fraction
from itertools import permutations
import random

import numpy as np
import pytest

from fourgraph.p1_v5_scoring_core import _select_certified_lower, score_cell_a
from fourgraph.p1_v5_scoring_math import (
    expected_prefix_risks, expected_risk_at_rank, partial_aurc, partial_aurc_float64,
)
from fourgraph.p1_v5_scoring_replay import (
    canonical, digest, score_simulation_fixture, score_test_fixture,
)
from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
from fourgraph.p1_v5_simulation_harness import (
    ALL, CELLS, CONFIG, RQ1, RQ2, _cutoff_counts, _make_cal_cached_tally,
    _score_phase_fixture_tallies, _score_phase_fixture_tallies_grid,
    paired_draws, paired_fixture_study, score_fixture_tally, score_fixture_tally_grid,
)


AMENDMENT0_GOLDEN_TIME_DIGESTS = {
    "J0": "3eb0380b1c28a5f930d6699597046fcc5a32c4d8aee48da22261a10ec2422fa4",
    "J2": "0720dc4b67d03bc65b942285582c27c97e7aa0bdd3c0c5255e39395ba5685215",
    "J5": "d2c5db2fcca48c810b89a73e5fda69e9f88b40162a7ea757ff0c463e838b2029",
    "J6": "08c96bca66ac96eb4ad5cf0ccdbad71be64c5961e63b2acc0bd79bfdcf400067",
    "F1": "8bdacb829deb97b18733d87b735a607d5b469d0897bc1d0f2da7643b9ace2660",
}


def test_expected_risk_at_rank_and_partial_aurc_float64_exhaustive():
    for n in range(1, 7):
        for e in range(n + 1):
            groups = [(1, 0), (n, e), (3, 1)]
            total = n + 4
            expected_all = expected_prefix_risks(groups, total)
            for rank in range(1, total + 1):
                assert expected_risk_at_rank(groups, rank) == expected_all[rank - 1]
                exact_paurc = partial_aurc(groups, rank)
                approx_paurc = partial_aurc_float64(groups, rank)
                assert abs(approx_paurc - float(exact_paurc)) < 1e-12

    large_groups = [(35 - i // 2, (i * 3) % (35 - i // 2 + 1)) for i in range(60)]
    large_total = sum(n for n, _ in large_groups)
    for rank in (1, 17, large_total // 3, large_total // 2, large_total - 5, large_total):
        exact_all = expected_prefix_risks(large_groups, rank)
        assert expected_risk_at_rank(large_groups, rank) == exact_all[-1]
        assert abs(partial_aurc_float64(large_groups, rank) - float(partial_aurc(large_groups, rank))) < 1e-12

    for bad_groups, bad_rank in (([(0, 0)], 1), ([(2, 3)], 1), ([(2, 1)], 0), ([(2, 1)], 3)):
        with pytest.raises(ValueError):
            expected_risk_at_rank(bad_groups, bad_rank)
        with pytest.raises(ValueError):
            partial_aurc_float64(bad_groups, bad_rank)

    # Check direct combinatorial meaning against permutations for non-trivial prefix.
    perms = list(permutations([1, 1, 0, 0]))
    assert expected_risk_at_rank([(1, 0), (4, 2)], 3) == Fraction(sum(sum(p[:2]) for p in perms), len(perms) * 3)


def test_adversarial_float64_boundary_certification():
    # Exact Fractions packed tightly around 0 and around rank-r (sep ~ 1e-12)
    # with deliberate +/- 4e-10 approx corruption (< err_bound = 1e-9).
    rng = random.Random(20261124)
    n_patterns = 500
    exact_vals = []
    for i in range(n_patterns):
        if i < 20:
            exact_vals.append(Fraction(i - 10, 10**12))
        else:
            exact_vals.append(Fraction((i - 250), 10**9))
    rng.shuffle(exact_vals)
    mults = np.full(n_patterns, 20, dtype=np.int64)
    assert int(mults.sum()) == 10000
    approx = np.array([
        float(v) + rng.uniform(-4e-10, 4e-10) for v in exact_vals
    ], dtype=np.float64)
    is_empty = np.zeros(n_patterns, dtype=bool)
    order = np.argsort(approx, kind="mergesort")
    sorted_approx = approx[order]
    cum_mults = np.cumsum(mults[order])

    expanded = sorted(v for v in exact_vals for _ in range(20))
    for tail in (Fraction(1, 60), Fraction(1, 40), Fraction(1, 75), Fraction(1, 80)):
        r = -(-10000 * tail.numerator // tail.denominator) - 1
        got = _select_certified_lower(
            approx, mults, is_empty, lambda p: exact_vals[p],
            1e-9, order, sorted_approx, cum_mults, tail,
        )
        assert got == expanded[r]

    # End-to-end score_cell_a boundary test straddling 0 and tiny exact diffs.
    scenes = {f"FIXTURE_{i:02}": dict(scm_count=2, supported_pairs=1, non_supported_pairs=1) for i in range(80)}
    rows = []
    for i, s in enumerate(sorted(scenes)):
        # Give p1v5 & bootstrap almost identical risk profiles, varying only in scene 0..3.
        for m in ("p1v5", "bootstrap", "llm_only", "parser"):
            err_flag = (i % 5 == 0) if m == "p1v5" else ((i % 5 == 0) if i >= 2 else (i == 1))
            rows.append(dict(scene=s, method=m, score=(1 if i < 40 else 2,),
                             supported=not err_flag, rq1_error=err_flag, rq2_eligible=True))
    draws = [[0] * 80] * 165 + [[1] * 80] * 10 + [[2] * 80] * 9825
    fast = score_cell_a(rows, scenes, [], draws, report=True)
    ref = score_cell_a(rows, scenes, [], draws, reference=True, report=True)
    assert canonical(fast) == canonical(ref)


@pytest.mark.parametrize("cell", list(CELLS))
def test_all_14_cells_parity_against_exact_reference(cell):
    draws_25 = paired_draws("TIME", cell, 0)[:25]
    draws = np.tile(draws_25, (400, 1))
    draws_list = draws.tolist()
    report_mode = cell in ("J5", "J6", "P3", "F1")

    for rq in (1, 2):
        records, priors = fixture_dgp(cell, rq=rq, index=0, phase="TIME")
        ref_full = score_simulation_fixture(records, priors, draws_list, reference=True, report=report_mode)
        fast_full = score_simulation_fixture(records, priors, draws, reference=False, report=report_mode)
        assert canonical(fast_full) == canonical(ref_full)

        fam = ("rq1",) if rq == 1 else ("rq2",)
        fam_keys = RQ1 if rq == 1 else RQ2
        if rq == 2 and cell.startswith("F"):
            keys = RQ2 if cell == "F4" else ("rq2_parser",)
            audit_fast = {k: {lbl: dict(opportunities=0, violations=0) for lbl in ("empty_zero", "matched_clone")} for k in keys}
            audit_ref = {k: {lbl: dict(opportunities=0, violations=0) for lbl in ("empty_zero", "matched_clone")} for k in keys}
            fast_fam = score_simulation_fixture(records, priors, draws, families=fam, clone_audit=audit_fast)
            ref_fam = score_simulation_fixture(records, priors, draws_list, reference=True, families=fam, clone_audit=audit_ref)
            assert canonical(fast_fam) == canonical(ref_fam)
            assert canonical(audit_fast) == canonical(audit_ref)
        else:
            fast_fam = score_simulation_fixture(records, priors, draws, families=fam)
            ref_slice = (ref_full["contrasts"] if report_mode else ref_full)
            assert canonical(fast_fam) == canonical({k: ref_slice[k] for k in fam_keys})


def test_five_amendment0_golden_full_10k_digests():
    for cell, expected_digest in AMENDMENT0_GOLDEN_TIME_DIGESTS.items():
        rq1 = fixture_dgp(cell, rq=1, index=0, phase="TIME")
        rq2 = fixture_dgp(cell, rq=2, index=0, phase="TIME")
        item = paired_fixture_study("TIME", cell, 0, rq1, rq2)
        tally = _score_phase_fixture_tallies(
            ("TIME", {cell: [item]}), {"rq1": Fraction(1), "rq2": Fraction(1)},
        )
        assert tally[cell]["logic_violations"] == 0
        if cell == "J6":
            cutoffs = tally[cell]["diagnostics"]["cutoffs"]
            assert cutoffs["eligible"] == 5 and cutoffs["interior"] == 4
            assert cutoffs["interpretation"] == "INTERPRETABLE"
        assert digest(tally[cell]) == expected_digest


def test_na_branches_rq1_rq2_and_empty_thresholds():
    # Cover every NA branch and assert they actually trigger:
    # - RQ1: 40 vs 39 guaranteed scenes (NA_INSUFFICIENT_SHARED_DOMAIN), 0 shared (NA_NO_SHARED_DOMAIN),
    #        166 vs 167 empty draws (NA_UNSTABLE_MATCHING), empty thresholds (NA_NO_MATCHED_PRIOR_POINT)
    # - RQ2: when primary_yield == 80 (floor == 20): (20,20) both eligible, (20,19) llm_only NA,
    #        (19,20) parser NA, (19,19) both NA; plus zero non_supported / zero primary (NA_UNDEFINED_YIELD_OR_STRATUM)
    cases = [
        # (n_primary, n_boot, n_parser, n_llm, non_sup, empty_tail, th_mode, exp_boot_na, exp_prior_na, exp_p_na, exp_l_na)
        (80, 40, 20, 20, 1, 166, "two", None, None, None, None),
        (80, 39, 20, 19, 1, 167, "two", "NA_INSUFFICIENT_SHARED_DOMAIN", "NA_UNSTABLE_MATCHING", None, "NA_LOW_COVERAGE_COMPARATOR"),
        (80, 39, 19, 20, 1, 167, "two", "NA_INSUFFICIENT_SHARED_DOMAIN", "NA_UNSTABLE_MATCHING", "NA_LOW_COVERAGE_COMPARATOR", None),
        (80, 39, 19, 19, 1, 167, "empty", "NA_INSUFFICIENT_SHARED_DOMAIN", "NA_NO_MATCHED_PRIOR_POINT", "NA_LOW_COVERAGE_COMPARATOR", "NA_LOW_COVERAGE_COMPARATOR"),
        (80, 0, 20, 20, 0, 167, "empty", "NA_NO_SHARED_DOMAIN", "NA_NO_MATCHED_PRIOR_POINT", "NA_UNDEFINED_YIELD_OR_STRATUM", "NA_UNDEFINED_YIELD_OR_STRATUM"),
        (0, 20, 20, 20, 1, 167, "empty", "NA_NO_SHARED_DOMAIN", "NA_NO_MATCHED_PRIOR_POINT", "NA_UNDEFINED_YIELD_OR_STRATUM", "NA_UNDEFINED_YIELD_OR_STRATUM"),
    ]
    for n_p, n_b, cutoff_p, cutoff_l, non_sup, empty_tail, th_mode, exp_b, exp_pr, exp_p, exp_l in cases:
        scenes, rows = {}, []
        d = [list(range(80))] * (10000 - empty_tail) + [[79] * 80] * empty_tail
        for i in range(80):
            s = f"FIXTURE_{i:02}"
            scenes[s] = dict(scm_count=1, supported_pairs=1, non_supported_pairs=non_sup if i < 79 else 0)
            sc = (2 if i < 40 else 1,)
            if i < n_p:
                rows.append(dict(scene=s, method="p1v5", score=sc, supported=True, rq1_error=False, rq2_eligible=True))
            if i < n_b:
                rows.append(dict(scene=s, method="bootstrap", score=sc, supported=False, rq1_error=True, rq2_eligible=True))
            if i < cutoff_l:
                rows.append(dict(scene=s, method="llm_only", score=(2,), supported=True, rq1_error=False, rq2_eligible=True))
            if i < cutoff_p:
                rows.append(dict(scene=s, method="parser", score=(2,), supported=True, rq1_error=False, rq2_eligible=True))
        if th_mode == "empty":
            thresholds = []
        else:
            c = {f"FIXTURE_{i:02}": () for i in range(80)}
            cnts = {f"FIXTURE_{i:02}": (int(i < 40), 0) for i in range(80)}
            thresholds = [(1, c, cnts), (2, c, cnts)]
        fast = score_cell_a(rows, scenes, thresholds, d, report=True)
        ref = score_cell_a(rows, scenes, thresholds, d, reference=True, report=True)
        assert canonical(fast) == canonical(ref)
        assert fast["contrasts"]["rq1_bootstrap"]["na"] == exp_b
        assert fast["contrasts"]["rq1_prior"]["na"] == exp_pr
        assert fast["contrasts"]["rq2_parser"]["na"] == exp_p
        assert fast["contrasts"]["rq2_llm_only"]["na"] == exp_l


def test_cal_grid_reuse_and_verify_bound_report_parity():
    for cell in ("J6", "F4"):
        rq1 = fixture_dgp(cell, rq=1, index=0, phase="CAL")
        rq2 = fixture_dgp(cell, rq=2, index=0, phase="CAL")
        item = paired_fixture_study("CAL", cell, 0, rq1, rq2)
        for fam in ("rq1", "rq2"):
            mult_list = [{**{"rq1": Fraction(1), "rq2": Fraction(1)}, fam: Fraction(x)} for x in CONFIG["fallback"]]
            grid_out = score_fixture_tally_grid("CAL", cell, [0], [item], mult_list)
            single_out = [score_fixture_tally("CAL", cell, [0], [item], m) for m in mult_list]
            assert canonical(grid_out) == canonical(single_out)

            # Check _score_phase_fixture_tallies_grid vs _score_phase_fixture_tallies
            frozen = ("CAL", {cell: [item]})
            phase_grid = _score_phase_fixture_tallies_grid(frozen, mult_list)
            phase_single = [_score_phase_fixture_tallies(frozen, m) for m in mult_list]
            assert canonical(phase_grid) == canonical(phase_single)

            # Check _make_cal_cached_tally caches within same frozen CAL object,
            # resets across distinct frozen objects, and never caches NOMINAL/VERIFY.
            cached_tally = _make_cal_cached_tally()
            out_a = [cached_tally(frozen, m) for m in mult_list]
            assert canonical(out_a) == canonical(phase_single)
            nom_item = paired_fixture_study(
                "NOMINAL", cell, 0,
                fixture_dgp(cell, rq=1, index=0, phase="NOMINAL"),
                fixture_dgp(cell, rq=2, index=0, phase="NOMINAL"),
            )
            frozen_nom = ("NOMINAL", {cell: [nom_item]})
            assert canonical(cached_tally(frozen_nom, {"rq1": Fraction(1), "rq2": Fraction(1)})) == canonical(
                _score_phase_fixture_tallies(frozen_nom, {"rq1": Fraction(1), "rq2": Fraction(1)}))
            frozen_2 = ("CAL", {cell: [item]})
            assert canonical(cached_tally(frozen_2, mult_list[1])) == canonical(phase_single[1])

    # VERIFY single-pass bound_report parity against separate nominal & selected runs
    v_rq1 = fixture_dgp("J6", rq=1, index=0, phase="VERIFY")
    v_rq2 = fixture_dgp("J6", rq=2, index=0, phase="VERIFY")
    v_item = paired_fixture_study("VERIFY", "J6", 0, v_rq1, v_rq2)
    selected = {"rq1": Fraction("0.8"), "rq2": Fraction("0.7")}
    nominal = {"rq1": Fraction(1), "rq2": Fraction(1)}
    ver = score_fixture_tally("VERIFY", "J6", [0], [v_item], selected)
    nom = score_fixture_tally("VERIFY", "J6", [0], [v_item], nominal)
    br = ver["rows"][0]["bound_report"]
    for k in ALL:
        assert br[k]["selected"] == {f: ver["rows"][0]["decisions"][k][f] for f in ("lower", "na", "alpha")}
        assert br[k]["nominal"] == {f: nom["rows"][0]["decisions"][k][f] for f in ("lower", "na", "alpha")}

    # Verify cached_tally bypasses cache on VERIFY as well as NOMINAL.
    cached_verify = _make_cal_cached_tally()
    frozen_ver = ("VERIFY", {"J6": [v_item]})
    assert canonical(cached_verify(frozen_ver, selected)) == canonical(
        _score_phase_fixture_tallies(frozen_ver, selected))


def test_test_adapter_report_and_sensitivity_parity():
    contexts, predictions, priors = [], [], []
    rng = random.Random(9001)
    for i in range(80):
        s = f"FIXTURE_{i:02}"
        for m in ("p1v5", "bootstrap", "llm_only", "parser"):
            c = dict(scene=s, method=m, nodes=["A", "B", "C"],
                     scm_edges=[["A", "B"]], queried_pairs=[["A", "B"], ["A", "C"]],
                     parent_pairs=None if m == "llm_only" else [["A", "B"], ["A", "C"]],
                     supported=[["A", "B"]])
            contexts.append(c)
            edges = [["B", "A"]] if m == "bootstrap" else [["A", "B"]]
            if m in ("llm_only", "parser") and i % 3 == 0:
                edges.insert(0, ["A", "C"])
            predictions.append(dict(scene=s, method=m, context_sha256=digest(c),
                                    published=edges if i < 60 else [],
                                    scores=[[2 - j] for j in range(len(edges))] if i < 60 else []))
            if m == "p1v5":
                for t in range(1, 6):
                    priors.append(dict(scene=s, threshold=t, context_sha256=digest(c),
                                       required=[], published=[["B", "A"]] if i < 60 else []))
    varied = [rng.choices(range(80), k=80) for _ in range(50)]
    draws = (varied * 200)[:10000]
    audits = {(f"FIXTURE_{i:02}", pair): (pair == ("A", "B"), False)
              for i in range(80) for pair in (("A", "B"), ("A", "C"))}
    audits["FIXTURE_01", ("A", "B")] = (False, True)
    payload_sha = digest([predictions, priors])
    fast = score_test_fixture(contexts, predictions, priors, draws, payload_sha, report=True, audits=audits)
    ref = score_test_fixture(contexts, predictions, priors, draws, payload_sha, report=True, audits=audits, reference=True)
    assert set(fast["primary"]["descriptive"]["rq1"]) == {"p1v5", "bootstrap", "llm_only", "parser"}
    assert canonical(fast) == canonical(ref)


def test_rq2_int64_overflow_fallback_parity():
    # non_supported_pairs = 10**15 fits int64 matmul (80 * 10**15 < 2**63)
    # while (max_c_all + 2)**2 * (max_no_all + 1) >= 2**60 forces safe_int64 = False.
    scenes = {f"FIXTURE_{i:02}": dict(scm_count=2, supported_pairs=1, non_supported_pairs=10**15) for i in range(80)}
    rows = []
    for i in range(80):
        s = f"FIXTURE_{i:02}"
        if i < 79:
            rows.append(dict(scene=s, method="p1v5", score=(2,), supported=True, rq1_error=False, rq2_eligible=True))
            rows.append(dict(scene=s, method="parser", score=(2,), supported=True, rq1_error=False, rq2_eligible=True))
            rows.append(dict(scene=s, method="llm_only", score=(3 if i == 0 else 2,),
                             supported=(i != 0), rq1_error=(i == 0), rq2_eligible=True))
    draws = [[0] * 80] * 300 + [[79] * 80] * 100 + [[1] * 80] * 9600
    audit_fast = {k: {lbl: dict(opportunities=0, violations=0) for lbl in ("empty_zero", "matched_clone")}
                  for k in ("rq2_parser", "rq2_llm_only")}
    audit_ref = {k: {lbl: dict(opportunities=0, violations=0) for lbl in ("empty_zero", "matched_clone")}
                 for k in ("rq2_parser", "rq2_llm_only")}
    fast = score_cell_a(rows, scenes, [], draws, report=True, clone_audit=audit_fast)
    ref = score_cell_a(rows, scenes, [], draws, reference=True, report=True, clone_audit=audit_ref)
    assert canonical(fast) == canonical(ref)
    assert canonical(audit_fast) == canonical(audit_ref)
    assert audit_fast["rq2_parser"]["empty_zero"]["opportunities"] == 100
    assert audit_fast["rq2_parser"]["matched_clone"]["violations"] == 0


def test_invalid_paired_draws_and_settings_rejected():
    scenes = {f"FIXTURE_{i:02}": dict(scm_count=1, supported_pairs=1, non_supported_pairs=1) for i in range(80)}
    rows = [dict(scene=s, method=m, score=(1,), supported=True, rq1_error=False, rq2_eligible=True)
            for s in sorted(scenes) for m in ("p1v5", "bootstrap", "llm_only", "parser")]
    valid_draws = [list(range(80))] * 10000

    bad_draws = [
        [list(range(80))] * 9999,
        [list(range(79))] * 10000,
        [list(range(80))] * 9999 + [list(range(79))],
        [[-1, *range(1, 80)]] + [list(range(80))] * 9999,
        [[80, *range(1, 80)]] + [list(range(80))] * 9999,
        [[0.5, *range(1, 80)]] + [list(range(80))] * 9999,
        [["0", *range(1, 80)]] + [list(range(80))] * 9999,
    ]
    for draws in bad_draws:
        for ref_flag in (False, True):
            with pytest.raises(ValueError):
                score_cell_a(rows, scenes, [], draws, reference=ref_flag)

    with pytest.raises(ValueError):
        score_cell_a(rows, scenes, [], [[True] * 80] * 10000, reference=False)

    for kwargs in (
        dict(batch_size=0),
        dict(families=()),
        dict(families=("rq3",)),
        dict(report=True, families=("rq1",)),
        dict(report=True, tail_sets={"a": (Fraction(1), {})}),
    ):
        with pytest.raises(ValueError):
            score_cell_a(rows, scenes, [], valid_draws, **kwargs)


def test_primary_report_golden_digest_and_parser_key():
    # Replicate the exact 4-method fixture producing Amendment 0's primary_report_sha256.
    contexts, predictions, priors = [], [], []
    supported = [["A", n] for n in "BCDE"]
    unsupported = ["B", "C"]
    extra_true = ["B", "D"]
    extra_false = ["C", "D"]
    for i in range(80):
        scene = f"FIXTURE_LLM_{i:02}"
        for method in ("p1v5", "bootstrap", "llm_only", "parser"):
            context = dict(scene=scene, method=method, nodes=list("ABCDE"),
                           scm_edges=supported + [extra_true], supported=supported,
                           queried_pairs=supported + [unsupported],
                           parent_pairs=None if method == "llm_only" else supported + [unsupported])
            edges = (supported if method in ("p1v5", "bootstrap") else
                     [extra_true, unsupported] + supported[:1] if method == "llm_only" else
                     supported[:1])
            scores = [[len(edges) - j] for j in range(len(edges))]
            contexts.append(context)
            predictions.append(dict(scene=scene, method=method, context_sha256=digest(context),
                                    published=edges, scores=scores))
            if method == "p1v5":
                priors.extend(dict(scene=scene, threshold=q, context_sha256=digest(context),
                                   required=[], published=[]) for q in range(1, 6))
    draws = [list(range(80)), [0, 0, *range(2, 80)]] * 5000
    payload_sha = digest([predictions, priors])
    fast = score_test_fixture(contexts, predictions, priors, draws, payload_sha, report=True, seed=None)
    ref = score_test_fixture(contexts, predictions, priors, draws, payload_sha, report=True, seed=None, reference=True)
    assert set(fast["descriptive"]["rq1"]) == {"p1v5", "bootstrap", "llm_only", "parser"}
    assert canonical(fast) == canonical(ref)
    assert digest(fast) == "1f579db5c6b82a90713dd9286ae42c143d58e3121e5c1a6986995b61b96df272"


