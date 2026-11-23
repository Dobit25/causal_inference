"""Hand-derived endpoints, independent of the shared scoring implementation."""
from fourgraph.p1_v5_scoring_replay import (
    canonical, digest, score_simulation_fixture, score_test_fixture,
)


def replay(rq, *, llm_eligible=True, parser_eligible=True, **settings):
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
            if method in {"p1v5", "bootstrap"}:
                edges = supported[:2] if rq == 1 else supported
            elif method == "llm_only":
                edges = [extra_true, extra_false] if rq == 1 else (
                    [extra_true, unsupported] + supported[:int(llm_eligible)])
            else:
                edges = supported[:int(parser_eligible)]
            scores = [[1]] * len(edges) if rq == 1 else [[len(edges)-j] for j in range(len(edges))]
            contexts.append(context)
            predictions.append(dict(scene=scene, method=method, context_sha256=digest(context),
                                    published=edges, scores=scores))
            if method == "p1v5":
                priors.extend(dict(scene=scene, threshold=q, context_sha256=digest(context),
                                   required=[], published=[]) for q in range(1, 6))
    # Every scene has identical counts; the second pattern duplicates one scene
    # and omits another, without changing the hand-derived endpoint.
    draws = [list(range(80)), [0, 0, *range(2, 80)]] * 5000
    test = score_test_fixture(contexts, predictions, priors, draws, digest([predictions, priors]), **settings)
    sim = score_simulation_fixture([dict(context=c, prediction=p)
                                    for c, p in reversed(list(zip(contexts, predictions)))], priors, draws, **settings)
    assert canonical(test) == canonical(sim)
    return test


def test_report_replay_preserves_primary_decisions():
    x = replay(2, report=True, seed=None)
    assert x["contrasts"] == replay(2)
    assert x["descriptive"]["rq1"]["llm_only"] == dict(
        published=240, errors=80, scm_count=400, coverage="3/5", risk="1/3")
    assert x["descriptive"]["rq2"]["rq2_llm_only"]["llm_only"]["matched_supported_precision"] == "1"
    assert x["bootstrap"]["contrasts"]["rq2_llm_only"] == dict(
        estimable_draws=10000, empty_draws=0, nonpositive_fraction="0",
        empty_reasons={k: dict(count=0,rate="0") for k in
                       ("zero_match","empty_non_supported","both")})
    assert [t["status"] for t in x["descriptive"]["prior"]] == ["undefined_risk"] + ["duplicate"]*4
    print("report SHA-256:", digest(x))


def test_rq1_llm_only_hand_calculated_partial_aurc():
    result = replay(1)
    # P1V5 publishes 160 correct. LLM-only publishes 80 correct (outside
    # parent) and 80 false (absent from SCM), all tied: each prefix risk = 1/2.
    assert result["rq1_llm_only"] == dict(
        shared_count=160, guaranteed_scenes=80, scm_count=400, effect="1/2",
        lower="1/2", favorable=True, na=None, empty_draws=0, alpha="1/60")
    print("RQ1 LLM-only SHA-256:", digest(result))


def test_rq2_llm_only_hand_calculated_delta_and_fixed_alpha():
    base = None
    for llm in (True, False):
        for parser in (True, False):
            result = replay(2, llm_eligible=llm, parser_eligible=parser)
            actual = result["rq2_llm_only"]
            # P1V5 yield 320; floor 80. LLM's extra true edge isn't queried.
            # When eligible, all 80 unsupported outputs precede 80 correct
            # queried outputs: matched UDR = 80/80 vs 0/80.
            assert actual == dict(
                primary_yield=320, baseline_yield=80 if llm else 0,
                matched_yield=80 if llm else 0, supported_pairs=320, non_supported_pairs=80,
                effect="1" if llm else None, lower="1" if llm else None, favorable=llm,
                na=None if llm else "NA_LOW_COVERAGE_COMPARATOR",
                empty_draws=0 if llm else 10000, alpha="1/40")
            assert result["rq2_parser"]["na"] == (None if parser else "NA_LOW_COVERAGE_COMPARATOR")
            if llm and parser:
                base = actual
            if llm:
                assert actual == base
            print(f"RQ2 LLM-only SHA-256 ({llm=}, {parser=}):", digest(result))
