from fourgraph.p1_v5_scoring_core import score_cell_a


def test_whole_tie_prefix_floor_and_immutable_na():
    scenes = {}
    rows = []
    for i in range(80):
        s = f"FIXTURE_{i:02}"
        scenes[s] = dict(scm_count=2, supported_pairs=1, non_supported_pairs=1)
        for method, cutoff in (("p1v5", 80), ("parser", 20), ("llm_only", 19)):
            # Both publications form one tie group per scene; methods copy
            # a whole-group prefix. Observed primary yield = 80, floor = 20.
            if i < cutoff:
                for supported in (True, False):
                    rows.append(dict(scene=s, method=method, score=(80-i,), supported=supported,
                                     rq1_error=not supported, rq2_eligible=True))
    # Resampling only scene zero would turn both comparators eligible if
    # the observed NA were re-screened. Resampling only scene 79 yields no
    # comparator match, not a new NA for the observed eligible parser.
    draws = [[0]*80, [79]*80]*5000
    result = score_cell_a(rows, scenes, [], draws, report=True)
    parser = result["contrasts"]["rq2_parser"]
    llm = result["contrasts"]["rq2_llm_only"]
    assert parser["baseline_yield"] == 20 and parser["na"] is None
    assert parser["effect"] == parser["lower"] == "0"
    assert parser["empty_draws"] == 5000 and not parser["favorable"]
    reasons = result["bootstrap"]["contrasts"]["rq2_parser"]["empty_reasons"]
    assert reasons["zero_match"] == dict(count=5000,rate="1/2")
    assert reasons["both"]["count"] == reasons["empty_non_supported"]["count"] == 0
    assert llm["baseline_yield"] == 19 and llm["na"] == "NA_LOW_COVERAGE_COMPARATOR"
    assert parser["alpha"] == llm["alpha"] == "1/40"
    both = score_cell_a([r for r in rows if r["method"] != "parser"], scenes, [], draws)
    assert all(both[k]["na"] and not both[k]["favorable"] for k in ("rq2_parser", "rq2_llm_only"))
