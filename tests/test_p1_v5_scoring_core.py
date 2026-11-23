from fractions import Fraction
from random import Random
from hashlib import sha256
import copy
import pytest

from fourgraph.p1_v5_fixture_provenance import replay_blobs
from fourgraph.p1_v5_simulation_harness import score_fixture
from fourgraph.p1_v5_provenance_contract import AUDIT_QUOTAS, select_audit_blocks

from fourgraph.p1_v5_scoring_core import _prior
from fourgraph.p1_v5_scoring_replay import (
    canonical, digest, score_simulation_fixture, score_test_fixture,
)


def run(n, empty, llm=True, parser=True, diverse=False, provenance=False, sensitivity_mode=None):
    contexts, predictions, priors = [], [], []
    for i in range(80):
        s = f"FIXTURE_{i:02}"
        for m in ("p1v5", "bootstrap", "llm_only", "parser"):
            c = dict(scene=s, method=m, nodes=["A", "B", "C"],
                     scm_edges=[["A", "B"]], queried_pairs=[["A", "B"], ["A", "C"]],
                     parent_pairs=[["A", "B"], ["A", "C"]], supported=[["A", "B"]])
            contexts.append(c)
            on = i < n and (m != "parser" or parser and i < (n+3)//4)
            on = on and (m != "llm_only" or llm)
            edges = [[ "B", "A"]] if m == "bootstrap" else [["A", "B"]]
            if m in ("parser", "llm_only"):
                edges.insert(0, ["A", "C"])
            predictions.append(dict(scene=s, method=m, context_sha256=digest(c),
                                    published=edges if on else [],
                                    scores=[[2-i] for i in range(len(edges))] if on else []))
            if m == "p1v5":
                for t in range(1, 6):
                    priors.append(dict(scene=s, threshold=t, context_sha256=digest(c),
                                       required=[], published=[["B", "A"]] if on else []))
    draws = [list(range(80))] * (10000-empty) + [[79]*80] * empty
    if diverse:
        rng = Random(5606)
        varied = [rng.choices(range(80), k=80) for _ in range(128)]
        assert len({tuple(sorted(d)) for d in varied}) == 128
        draws = (varied * 79)[:10000]
        for fit in priors:
            if fit["threshold"] == 2 and fit["scene"] == "FIXTURE_00":
                fit["required"] = [["A", "B"]]
                fit["published"] = [["A", "B"], ["A", "C"]]
    records = [dict(context=c, prediction=p) for c,p in zip(contexts,predictions)]
    a = score_test_fixture(contexts, predictions, priors, draws, digest([predictions, priors]), batch_size=7)
    b = score_simulation_fixture(records, priors, draws, batch_size=31)
    assert canonical(a) == canonical(b)
    assert canonical(a) == canonical(score_simulation_fixture(records, priors, draws, reference=True))
    if sensitivity_mode:
        audits = {(f"FIXTURE_{i:02}", pair): (pair == ("A", "B"), False)
                  for i in range(80) for pair in (("A", "B"), ("A", "C"))}
        audits["FIXTURE_01", ("A", "B")] = (False, True)
        if sensitivity_mode == "reached":
            del audits["FIXTURE_00", ("A", "C")]
        x = score_test_fixture(contexts, predictions, priors, draws, digest([predictions, priors]), audits=audits)
        y = score_simulation_fixture(records, priors, draws, audits=audits)
        assert canonical(x) == canonical(y)
        assert canonical(x["primary"]) == canonical(a)
        return x
    if provenance:
        data = {name: [] for name in ("scenes", "labels", "parents", "predictions", "prior_requests", "prior_outputs")}
        scope = ["FIXTURE", "A"]
        for c, p in zip(contexts, predictions):
            identity = dict(scope=scope, scene=c["scene"])
            text = c["scene"] + ": A causes B."
            scene = dict(**identity, nodes=c["nodes"], queried_pairs=c["queried_pairs"],
                         text=text, text_sha256=sha256(text.encode()).hexdigest(),
                         pool_sha256=digest(c["queried_pairs"]))
            link = dict(**identity, scene_sha256=digest(scene))
            parent = dict(**link, method=c["method"], pairs=None if c["method"] == "llm_only" else c["parent_pairs"])
            data["parents"].append(parent)
            data["predictions"].append(dict(**link, method=c["method"], parent_sha256=digest(parent),
                                            published=p["published"], scores=p["scores"]))
            if c["method"] == "p1v5":
                data["scenes"].append(scene)
                data["labels"].append(dict(**link, scm_edges=c["scm_edges"], supported=c["supported"]))
                for fit in (f for f in priors if f["scene"] == c["scene"]):
                    req = dict(**link, threshold=fit["threshold"], required=fit["required"])
                    data["prior_requests"].append(req)
                    data["prior_outputs"].append(dict(**identity, threshold=fit["threshold"],
                                                      request_sha256=digest(req), published=fit["published"]))

        def replay(data, mode="test", tamper=False):
            blobs = {k: canonical(v) for k, v in data.items()}
            manifest = canonical(dict(scope=scope, artifacts={k: sha256(v).hexdigest() for k,v in blobs.items()},
                                      prior_contract=prior_contract, audit_roster=["r1", "r2"]))
            if tamper:
                blobs["labels"] += b" "
            if mode == "simulation":
                return score_fixture(manifest, sha256(manifest).hexdigest(), blobs, draws)
            return replay_blobs(manifest, sha256(manifest).hexdigest(), blobs, draws, adapter=mode)

        prior_contract = dict(engine_sha256=digest({"engine":"fixture"}),
                              job_inputs=[])
        data["prior_runs"] = []
        for req, out in zip(data["prior_requests"], data["prior_outputs"]):
            job = dict(scene=req["scene"], threshold=req["threshold"])
            inp = digest(["synthetic", req["scene"]])
            prior_contract["job_inputs"].append(dict(**job, input_sha256=inp))
            run_id = digest(dict(request=digest(req), engine=prior_contract["engine_sha256"], input=inp))
            out["run_id"] = run_id
            data["prior_runs"].append(dict(**job, scope=scope, run_id=run_id, request_sha256=digest(req),
                                          engine_sha256=prior_contract["engine_sha256"], input_sha256=inp,
                                          output_sha256=digest(out)))
        assert canonical(replay(data)) == canonical(a)
        assert canonical(replay({k: v[::-1] for k,v in data.items()}, "simulation")) == canonical(a)
        with pytest.raises(ValueError, match="byte hash"):
            replay(data, tamper=True)
        for artifact, action, error in [
            ("labels", lambda v: v[0].update(scene_sha256=v[1]["scene_sha256"]), "scene binding"),
            ("prior_outputs", lambda v: v[0].update(request_sha256=v[1]["request_sha256"]), "run/output mismatch"),
            ("prior_outputs", lambda v: v[0].update(run_id=v[1]["run_id"]), "run/output mismatch"),
            ("prior_runs", lambda v: v[0].update(engine_sha256="wrong"), "configuration mismatch"),
            ("prior_runs", lambda v: v[1].update(run_id=v[0]["run_id"]), "duplicate prior run"),
            ("prior_outputs", lambda v: v.pop(), "prior fit grid"),
            ("predictions", lambda v: v.append(v[0]), "duplicate identity"),
            ("scenes", lambda v: v[0].update(text="other text"), "text or pool hash"),
        ]:
            bad = copy.deepcopy(data)
            action(bad[artifact])
            with pytest.raises(ValueError, match=error):
                replay(bad)
        data["audit_blocks"], data["audit_consensus"] = [], []
        for i, (pair, old, new) in enumerate([
            (["A","B"], "A_TO_B_DIRECT", "B_TO_A_DIRECT"),
            (["A","B"], "A_TO_B_DIRECT", "NEGATED"),
            (["A","C"], "HYPOTHETICAL_UNCERTAIN", "ASSOCIATION_OR_INDIRECT"),
        ]):
            s = data["scenes"][i]
            b = dict(scope=scope, scene=s["scene"], block_id="S001", pair=pair,
                     scene_sha256=digest(s), span=[0,len(s["text"])],
                     text_sha256=s["text_sha256"], construction_label=old)
            data["audit_blocks"].append(b)
            data["audit_consensus"].append(dict(scope=scope, scene=s["scene"], block_id="S001",
                                                block_sha256=digest(b), consensus_label=new))
        for i, s in enumerate(data["scenes"]):
            for pair, old in [(["A","B"], "A_TO_B_DIRECT"), (["A","C"], "NEGATED")]:
                if (i < 2 and pair == ["A","B"]) or (i == 2 and pair == ["A","C"]):
                    continue
                if len(data["audit_blocks"]) == 143:
                    break
                b = dict(scope=scope, scene=s["scene"], block_id="S002" if pair == ["A","B"] else "S003",
                         pair=pair, scene_sha256=digest(s), span=[0,len(s["text"])],
                         text_sha256=s["text_sha256"], construction_label=old)
                data["audit_blocks"].append(b)
                data["audit_consensus"].append(dict(scope=scope, scene=b["scene"], block_id=b["block_id"],
                                                    block_sha256=digest(b), consensus_label=old))
        strata = [s for (c,s), n in AUDIT_QUOTAS.items() if c == "A" for _ in range(n)]
        data["audit_frame"] = [dict(scope=scope, cell="A", scene=b["scene"], block_id=b["block_id"],
                                    block_sha256=digest(b), stratum=s)
                               for b,s in zip(data["audit_blocks"], strata)]
        data["audit_frame"] += [dict(scope=["FIXTURE","B"], cell="B", scene=f"FIXTURE_{i:02}",
                                     block_id="B001", stratum="injected_direct") for i in range(8)]
        sample = select_audit_blocks(data["audit_frame"])
        consensus_lookup = {(r["scene"], r["block_id"]): r["consensus_label"] for r in data["audit_consensus"]}
        data["audit_votes"], data["audit_decisions"] = [], []
        for (cell, scene, block), h in sample.items():
            label = consensus_lookup[(scene, block)] if cell == "A" else "NEGATED"
            key = dict(scope=["FIXTURE",cell], cell=cell, scene=scene, block_id=block, block_sha256=h)
            votes = [dict(**key, rater="r1", label=label),
                     dict(**key, rater="r2", label="NEGATED" if label != "NEGATED" else "A_TO_B_DIRECT")]
            data["audit_votes"].extend(votes)
            data["audit_decisions"].append(dict(**key, mode="discussion", participants=["r1","r2"],
                                               vote_sha256=sorted(map(digest,votes)), label=label))
        draws = [list(range(80))] * 9700 + [[79]*80] * 300
        unaudited = replay({k:v for k,v in data.items() if not k.startswith("audit_")})
        result = replay(data)
        assert canonical(result) == canonical(replay({k:v[::-1] for k,v in data.items()}, "simulation"))
        assert canonical(result["primary"]) == canonical(unaudited)
        sens = result["sensitivity"]
        assert sens["direction_inversions"] == 1
        assert sens["audited_pairs"] == 143
        assert sens["rq1_clean"]["scenes"] == len({b["scene"] for b in data["audit_blocks"]}) - 1
        assert sens["rq2_excluded"]["scenes"] == 77
        assert sens["rq2_corrected"]["contrasts"]["rq2_parser"]["non_supported_pairs"] == 81
        for action, error in [
            (lambda v: v[0].update(block_sha256=v[1]["block_sha256"]), "audit block binding"),
            (lambda v: v.pop(), "audit block grid"),
            (lambda v: v.append(v[0]), "duplicate identity"),
        ]:
            bad = copy.deepcopy(data)
            action(bad["audit_consensus"])
            with pytest.raises(ValueError, match=error):
                replay(bad)
        print("audit replay SHA-256:", digest(result))
        decoy = next(r for r in data["audit_frame"] if (r["cell"],r["scene"],r["block_id"]) not in sample)
        for artifact, action, error in [
            ("audit_votes", lambda v: v.append(dict(decoy, rater="r1")), "lineage grid"),
            ("audit_votes", lambda v: v.pop(), "lineage grid"),
            ("audit_decisions", lambda v: v[0].update(vote_sha256=v[1]["vote_sha256"]), "adjudication binding"),
            ("audit_consensus", lambda v: v[0].update(consensus_label="NEGATED"), "consensus lineage"),
        ]:
            bad = copy.deepcopy(data)
            action(bad[artifact])
            for adapter in ("test", "simulation"):
                with pytest.raises(ValueError, match=error):
                    replay(bad, adapter)
    return a


def test_many_distinct_weight_patterns():
    result = run(40, 0, diverse=True, provenance=True)
    assert len(result) == 5
    print("diverse fixture SHA-256:", digest(result))


def test_sensitivity_replay_and_known_tipping():
    for mode, expected in (("reached", "1"), ("not_reached", "not reached")):
        result = run(1, 0, sensitivity_mode=mode)
        s = result["sensitivity"]
        assert s["direction_inversions"] == 1 and s["rq1_clean"]["scenes"] == 79
        assert s["rq2_corrected"]["scenes"] == 80
        assert s["rq2_excluded"]["scenes"] == 79
        assert s["rq2_corrected"]["contrasts"]["rq2_parser"]["non_supported_pairs"] == 81
        assert s["rq2_excluded"]["contrasts"]["rq2_parser"]["non_supported_pairs"] == 79
        assert s["tipping"]["rq2_parser"]["rho_star"] == expected
        print("sensitivity SHA-256:", mode, digest(result))


def test_boundaries_and_replay():
    a = run(40, 166)
    assert a["rq1_bootstrap"]["guaranteed_scenes"] == 40
    assert a["rq1_bootstrap"]["lower"] == "1"
    assert a["rq1_prior"]["matched_thresholds"] == [1]
    assert a["rq1_prior"]["empty_draws"] == 166 and a["rq1_prior"]["favorable"]
    assert a["rq2_parser"]["baseline_yield"] == 10
    assert a["rq2_parser"]["na"] is None and a["rq2_parser"]["effect"] == "1/8"
    b = run(39, 167, llm=False, parser=False)
    assert b["rq1_bootstrap"]["na"] == "NA_INSUFFICIENT_SHARED_DOMAIN"
    assert b["rq1_prior"]["na"] == "NA_UNSTABLE_MATCHING"
    for name in ("rq2_llm_only", "rq2_parser"):
        assert b[name]["na"] == "NA_LOW_COVERAGE_COMPARATOR"
        assert not b[name]["favorable"] and b[name]["alpha"] == "1/40"
    print("fixture SHA-256:", digest(a), digest(b))


def test_prior_rededuplicates_and_rematches_on_resampled_scenes():
    rows = [(1, {"A": (), "B": ()}, {"A": (1, 1), "B": (1, 1)}),
            (2, {"A": (), "B": (("X", "Y"),)}, {"A": (1, 1), "B": (2, 0)})]
    assert _prior([(3, 0)], rows, {"A": 1, "B": 1}) == [(1, Fraction(1)), (2, Fraction(1, 3))]
    assert _prior([(2, 0)], rows, {"A": 2, "B": 0}) == [(1, Fraction(1))]
    assert _prior([(2, 0)], rows, {"A": 0, "B": 2}) == [(1, Fraction(1))]
