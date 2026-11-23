import pytest

from fourgraph.p1_v5_scoring_replay import digest
from fourgraph.p1_v5_simulation_harness import (
    ALL, CELLS, CONFIG, PHASES, assess_counts, classify_study, rng_for, seed_for,
)


def test_registry_and_golden_seed_vectors():
    assert sum(c["studies"] for c in CELLS.values()) == 49000
    assert sum(c["kind"] == "inference" for c in CELLS.values()) == 9
    assert {k for c in CELLS.values() for k in c["positives"]} == set(ALL)
    assert digest(CONFIG) == "4c9492edd467c000474194b9f6a5ea94f5815b32b4c3f5885d77a630e8206206"
    assert [seed_for(p, "J0", 0, "draws") for p in PHASES] == [
        248847995380695322035608943866622036215,
        316096317649581387627031666489372389059,
        31448398209579347857126973228225083643,
        306419013982523134810856293642414519438,
    ]
    assert int(rng_for("TIME", "J0", 0, "draws").bit_generator.random_raw()) == 12222598006727758381


def test_null_boundary_family_union_and_logic_exclusion():
    out = assess_counts("J0", 5000, {"rq1":272, "rq2":273}, {})
    assert out["null"]["rq1"]["passed"] and not out["null"]["rq2"]["passed"]
    assert not out["passed"]
    decisions = {k:dict(na=None, favorable=True) for k in ALL}
    assert classify_study("P1", decisions)["null"] == dict(rq1=True, rq2=True)
    assert classify_study("F1", decisions) == dict(null={}, positive={})
    assert not assess_counts("F4", 500, {}, {}, logic_violations=1)["passed"]
    with pytest.raises(ValueError):
        assess_counts("F1", 500, {"rq1":0}, {})


def test_every_positive_at_threshold_and_na_not_detection():
    for scenario in ("P1", "P2", "P3"):
        c = CELLS[scenario]
        total = c["studies"]
        null = {} if scenario == "P3" else dict(rq1=0, rq2=0)
        counts = dict.fromkeys(c["positives"], 4*total//5)
        nas = dict.fromkeys(counts, 100)
        assert assess_counts(scenario, total, null, counts, positive_na=nas)["passed"]
        for k in counts:
            assert not assess_counts(scenario, total, null, {**counts, k:counts[k]-1}, positive_na=nas)["passed"]
        with pytest.raises(ValueError):
            assess_counts(scenario, total-1, null, counts)
        decisions = {k:dict(na="NA", favorable=False) for k in ALL}
        assert not any(classify_study(scenario, decisions)["positive"].values())
def test_paired_draws_and_cal_fixture():
    from fractions import Fraction
    from fourgraph.p1_v5_simulation_harness import paired_draws, select_cal_multipliers
    a = paired_draws("CAL", "J6", 0, scenes=3, draws=8)
    assert (a == paired_draws("CAL", "J6", 0, scenes=3, draws=8)).all()
    assert not (a == paired_draws("VERIFY", "J6", 0, scenes=3, draws=8)).all()
    flags = dict.fromkeys(("0.9", "0.8", "0.7", "0.6", "0.5"), False)
    assert select_cal_multipliers({"rq1"}, {"rq1": flags}) is None
    flags["0.8"] = flags["0.6"] = True
    assert select_cal_multipliers({"rq1"}, {"rq1": flags}) == {
        "rq1": Fraction(4, 5), "rq2": Fraction(1)}
def test_phase_replay():
    from fractions import Fraction
    from fourgraph.p1_v5_simulation_harness import (
        CELLS, RQ1, RQ2, paired_draws, run_fixture_phases, seed_for)
    from fourgraph.p1_v5_scoring_replay import canonical, digest

    def run(case):
        prepared, used = {}, []
        def prepare(phase):
            assert phase not in prepared
            item = (phase, object(), paired_draws(phase, "J6", 0, scenes=4, draws=8),
                    seed_for(phase, "J6", 0, "fixture_data"))
            assert all(item[3] != other[3] for other in prepared.values())
            assert all(not (item[2] == other[2]).all() for other in prepared.values())
            prepared[phase] = item
            return item

        def tally(frozen, m):
            phase = frozen[0]
            assert frozen is prepared[phase]
            used.append(phase)
            rows = {}
            for cell, cfg in CELLS.items():
                n = cfg["studies"]
                rows[cell] = dict(studies=n,
                    null={name: 0 for name, keys in (("rq1", RQ1), ("rq2", RQ2))
                          if set(keys) & set(cfg["nulls"])},
                    positive={k: n for k in cfg["positives"]}, positive_na=dict.fromkeys(cfg["positives"], 0))
            if case != "nominal" and phase == "NOMINAL":
                rows["J6"]["null"]["rq1"] = 273
            if phase == "CAL":
                assert m["rq2"] == 1
                if case == "cal_stop" or m["rq1"] > Fraction("0.8"):
                    rows["J6"]["null"]["rq1"] = 273
            if phase == "VERIFY":
                assert m == {"rq1": Fraction("0.8"), "rq2": 1}
                if case == "verify_stop":
                    rows["P3"]["positive"]["rq2_llm_only"] = 1599
            return rows
        result = run_fixture_phases(prepare, tally)
        assert used == {
            "nominal": ["NOMINAL"],
            "fallback": ["NOMINAL"] + ["CAL"]*5 + ["VERIFY"],
            "cal_stop": ["NOMINAL"] + ["CAL"]*5,
            "verify_stop": ["NOMINAL"] + ["CAL"]*5 + ["VERIFY"],
        }[case]
        return result

    cases = {"nominal": ("PASS", "NOMINAL"), "fallback": ("PASS", "VERIFY"),
             "cal_stop": ("STOP", "CAL_NO_CANDIDATE"), "verify_stop": ("STOP", "VERIFY_GATE")}
    outputs = {case: run(case) for case in cases}
    for case, expected in cases.items():
        assert (outputs[case]["status"], outputs[case]["reason"]) == expected
        assert outputs[case]["positive_decision_phase"] == {"nominal":"NOMINAL",
            "fallback":"VERIFY", "verify_stop":"VERIFY", "cal_stop":None}[case]
        assert canonical(outputs[case]) == canonical(run(case))
    print("Phase fixture replay SHA-256:", digest(outputs))
def test_scorer_bound_tally_replay():
    from fractions import Fraction as F
    import pytest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import fixture_study, score_fixture_tally
    from fourgraph.p1_v5_scoring_replay import canonical, digest

    def make(phase):
        records, priors = fixture_dgp("P3", phase=phase)
        for row in records:
            row["prediction"].update(published=[], scores=[])
        for row in priors:
            row.update(required=[], published=[])
        return fixture_study(phase, "P3", 0, records, priors)

    cal, verify = make("CAL"), make("VERIFY")
    def run(item, multiplier):
        return score_fixture_tally(item["identity"][0], "P3", [0], [item],
                                   dict(rq1=multiplier, rq2=F(1)))
    a, b, c = run(cal, F(9,10)), run(cal, F(4,5)), run(verify, F(4,5))
    assert all(r["studies"] == 1 and r["positive"] ==
               dict(rq1_llm_only=0, rq1_prior=0, rq2_llm_only=0) for r in (a,b,c))
    x,y,z = [r["rows"][0] for r in (a,b,c)]
    assert x["payload_sha256"] == y["payload_sha256"]
    assert x["payload_sha256"] != z["payload_sha256"]
    assert x["draws_sha256"] == y["draws_sha256"] != z["draws_sha256"]
    assert x["decisions"]["rq1_prior"]["alpha"] == "3/200"
    assert y["decisions"]["rq1_prior"]["alpha"] == "1/75"
    for fixtures in ([], [cal, cal], [verify]):
        with pytest.raises(ValueError, match="identity"):
            score_fixture_tally("CAL", "P3", [0], fixtures, dict(rq1=F(1), rq2=F(1)))
    assert canonical(a) == canonical(run(cal, F(9,10)))
    print("Scorer tally replay SHA-256:", digest([a,b,c]))
def test_nonzero_scorer_tally_enters_phase_gate():
    from fractions import Fraction as F
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        CELLS, _run_phases, _score_phase_fixture_tallies, fixture_study, score_fixture_tally)
    from fourgraph.p1_v5_scoring_replay import canonical, digest


    records, priors = fixture_dgp("P3", phase="NOMINAL")
    for row in records:
        ctx = row["context"]
        edges = ctx["supported"][:2]
        published = edges if ctx["method"] == "p1v5" else [e[::-1] for e in edges] if ctx["method"] == "llm_only" else []
        row["prediction"].update(published=published, scores=[[1] for _ in published])
    for row in priors:
        row.update(required=[], published=[])
    item = fixture_study("NOMINAL", "P3", 0, records, priors)
    result = score_fixture_tally("NOMINAL", "P3", [0], [item], dict(rq1=F(1), rq2=F(1)))
    decisions = result["rows"][0]["decisions"]
    assert decisions["rq1_llm_only"]["lower"] == "1"
    assert decisions["rq1_prior"]["na"] is not None
    assert result["positive"] == dict(rq1_llm_only=1, rq1_prior=0, rq2_llm_only=0)

    actual = _score_phase_fixture_tallies(("NOMINAL", {"P3": [item]}), dict(rq1=F(1), rq2=F(1)))
    assert actual["P3"]["positive"] == result["positive"]
    def replay(target):
        def tally(frozen, multipliers):
            assert frozen == ("NOMINAL", {"P3": [item]}) and multipliers == dict(rq1=F(1), rq2=F(1))
            return {**{cell: {} for cell in CELLS}, **actual}
        def fixture_gate(cell, **counts):
            return dict(null={}, logic_violations=0,
                        passed=cell != "P3" or counts["positive"][target] == counts["studies"])
        return _run_phases(lambda phase: (phase, {"P3": [item]}), tally, fixture_gate)
    outputs = [replay(k) for k in ("rq1_llm_only", "rq1_prior")]
    assert [r["status"] for r in outputs] == ["PASS", "STOP"]
    assert canonical(outputs) == canonical([replay(k) for k in ("rq1_llm_only", "rq1_prior")])
    print("Integrated fixture SHA-256:", digest([result, outputs]))
def test_draw_invariants_and_fail_closed(monkeypatch):
    from fractions import Fraction as F
    import numpy as np
    from fourgraph import p1_v5_simulation_harness as h
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_scoring_replay import canonical, digest

    draws = np.asarray([list(range(80))] * 9999 + [[79] * 80])
    monkeypatch.setattr(h, "paired_draws", lambda *key: draws)
    multipliers = dict(rq1=F(1), rq2=F(1))

    def run(cell, bad=False):
        records, priors = fixture_dgp(cell)
        for row in records:
            c, p = row["context"], row["prediction"]
            m = c["method"]
            edges = [] if c["scene"].endswith("79") else c["supported"][:1]
            if m not in ("p1v5", "parser") and not (cell == "F4" and m == "llm_only"):
                edges = []
            if bad and m == "parser" and edges:
                edges = [next(e for e in c["queried_pairs"] if e not in c["supported"]), *edges]
            p.update(published=edges, scores=[[2 if bad and m == "parser" and i == 0 and len(edges) == 2 else 1]
                                               for i in range(len(edges))])
        item = h.fixture_study("NOMINAL", cell, 0, records, priors)
        frozen = ("NOMINAL", {cell: [item]})
        scored = h.score_fixture_tally("NOMINAL", cell, [0], [item], multipliers)
        row = scored["rows"][0]
        from fourgraph.p1_v5_scoring_replay import score_simulation_fixture
        assert row["decisions"] == score_simulation_fixture(records, priors, draws.tolist())
        counts = h._score_phase_fixture_tallies(frozen, multipliers)[cell]
        def gate(scenario, **kwargs):
            return dict(null={}, logic_violations=kwargs.get("logic_violations", 0),
                        passed=not kwargs.get("logic_violations", 0))
        result = h._run_phases(lambda phase: frozen,
                               lambda f, m: {k: counts if k == cell else {} for k in h.CELLS}, gate)
        return counts, result

    good = {cell: run(cell) for cell in ("F1", "F2", "F3", "F4")}
    for counts, result in good.values():
        assert result["status"] == "PASS"
        assert counts["invariants"]["rq2_parser.matched_clone"] == dict(opportunities=9999, violations=0)
        assert counts["invariants"]["rq2_parser.empty_zero"] == dict(opportunities=1, violations=0)
    bad = run("F1", True)
    assert bad[0]["invariants"]["rq2_parser.matched_clone"]["violations"] == 9999
    assert bad[1]["reason"] == "NOMINAL_LOGIC"
    assert canonical(bad) == canonical(run("F1", True))
    print("F draw invariant replay SHA-256:", digest([good, bad]))
def test_positive_partition_ci():
    from math import expm1, log
    keys = CELLS["P3"]["positives"]
    def check(x, na):
        return assess_counts("P3", 2000, {}, dict.fromkeys(keys,x),
                             positive_na=dict.fromkeys(keys,na))["positive"][keys[0]]
    r = check(1600,100)
    assert (r["detected"],r["estimable_not_detected"],r["na"],r["detection_rate"],
            r["na_rate"],r["passed"]) == (1600,300,100,.8,.05,True)
    assert r["ci95"][0] < .8 < r["ci95"][1]
    assert not check(1599,100)["passed"]
    assert check(0,2000)["ci95"] == pytest.approx([0,-expm1(log(.025)/2000)])
    assert check(2000,0)["ci95"] == pytest.approx([.025**(1/2000),1])
    with pytest.raises(ValueError):
        check(1600,401)
