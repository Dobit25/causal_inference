import pytest
from fourgraph.p1_v5_descriptive_report import descriptive_tables
from fourgraph.p1_v5_scoring_replay import canonical


def test_stratified_counts_and_replay():
    a = [dict(method="p1v5", scene="S", pair=("A", node), stratum="paraphrase",
              published=p, correct=c, supported=s)
         for node, p, c, s in (("B", True, True, True), ("C", False, False, True),
                               ("D", True, False, False))]
    b = [dict(scene="S", pair=("A", "B"), insertion="GT-i", outcome="Not-queried")]
    result = descriptive_tables(a, b)
    row = result["axis_a"]["paraphrase"]
    assert [row[k] for k in ("precision", "abstention", "supported_recall", "udr")] == [
        "1/2", "1/3", "1/2", "1"]
    assert result["axis_a"]["absent"]["precision"] is None
    assert result["axis_b"]["GT-i"]["Not-queried"] == 1
    assert canonical(result) == canonical(descriptive_tables(reversed(a), b))
    with pytest.raises(ValueError, match="duplicate"):
        descriptive_tables(a+a, b)
def test_joined_reversible_ci():
    from fourgraph.p1_v5_descriptive_report import report_from_verified_pairs
    from fourgraph.p1_v5_scoring_replay import digest
    contexts, predictions, labels = [], [], []
    for i in range(3):
        c = dict(scene=f"FIXTURE_{i}", method="p1v5", nodes=["A", "B"],
                 queried_pairs=[["A","B"]], parent_pairs=[["A","B"]],
                 scm_edges=[["A","B"]], supported=[["A","B"]])
        contexts.append(c)
        predictions.append(dict(scene=c["scene"], method="p1v5", context_sha256=digest(c),
                                published=[[ "A","B"]] if i == 0 else [["B","A"]] if i == 1 else []))
        labels.append(dict(scene=c["scene"], pair_key="A|B", context_sha256=digest(c),
                           stratum="paraphrase", parent_state="reversible"))
    metadata = dict(axis_a=labels, axis_b=[])
    draws = [[0,0,0], [1,1,1], [2,2,2], [0,1,2]]
    result = report_from_verified_pairs(contexts, predictions, metadata, digest(metadata), draws)
    ci = result["methods"]["p1v5"]["parent_direction"]
    assert (ci["accuracy"], ci["accuracy_minus_chance"], ci["ci95"], ci["undefined_draws"]) == (
        "1/2", "0", ["0","1"], 1)
    with pytest.raises(ValueError, match="hash"):
        report_from_verified_pairs(contexts, predictions, metadata, "0"*64, draws)
    print("Joined descriptive replay SHA-256:", digest(result))
def test_cell_b_source_binding_and_replay():
    from copy import deepcopy
    from fourgraph.p1_v5_descriptive_report import verified_cell_b
    from fourgraph.p1_v5_scoring_replay import digest
    ids = [dict(cohort="FIXTURE", cell="B", scene="FIXTURE_01", pair=["A", n]) for n in "BC"]
    ref = [dict(ids[0], insertion="GT-i"), dict(ids[1], insertion="GT-iii")]
    run = [dict(ids[0], parent_state="absent", handling="not_queried"),
           dict(ids[1], parent_state="reversible", handling="conflict")]
    inv = [dict(row, reference_sha256=digest(r), runtime_sha256=digest(t))
           for row, r, t in zip(ids, ref, run)]
    def seal(bundle):
        bundle["hashes"] = {k: digest(bundle[k]) for k in ("inventory", "reference", "runtime")}
        return bundle
    b = seal(dict(inventory=inv, reference=ref, runtime=run))
    out = verified_cell_b(b)
    assert out["GT-i"]["Not-queried"] == out["GT-iii"]["Est-reversible-conflict"] == 1
    assert sum(sum(row.values()) for row in out.values()) == 2
    assert canonical(out) == canonical(verified_cell_b(seal(
        {k: v[::-1] for k,v in b.items() if k != "hashes"})))
    for kind in ("swap", "missing", "duplicate", "edit"):
        tampered = deepcopy(b)
        if kind == "swap":
            tampered["reference"][0]["insertion"], tampered["reference"][1]["insertion"] = (
                tampered["reference"][1]["insertion"], tampered["reference"][0]["insertion"])
        elif kind == "missing":
            tampered["runtime"].pop()
        elif kind == "duplicate":
            tampered["runtime"].append(tampered["runtime"][0])
        else:
            tampered["runtime"][0].update(parent_state="compelled", handling="queried")
        with pytest.raises(ValueError):
            verified_cell_b(seal(tampered))
    print("Cell B fixture SHA-256:", digest(out))
@pytest.mark.parametrize("size", [3, 20])
def test_cell_b_graph_derivation(size):
    from copy import deepcopy
    from fourgraph.p1_v5_descriptive_report import verified_cell_b
    from fourgraph.p1_v5_scoring_replay import digest
    empty = dict(nodes=list("ABC") + [f"Z{i}" for i in range(size-3)], directed=[], undirected=[])
    chain = dict(empty, undirected=[["A","B"], ["B","C"]])
    collider = dict(empty, directed=[["A","B"], ["C","B"]])
    def build():
        b = dict(inventory=[], reference=[], runtime=[])
        for i, (insertion, graph, truth, injected, covered, parent, handling, queried) in enumerate([
            ("GT-i", collider, collider["directed"], ["B","C"], [], collider, "queried", True),
            ("GT-ii", chain, [["A","B"], ["B","C"]], ["C","B"], [["A","B"]], chain, "conflict", True),
            ("GT-iii", chain, [["A","B"], ["B","C"]], ["C","B"], [], chain, "compatible", True),
            ("GT-iii", chain, [["A","B"], ["B","C"]], ["C","B"], [], empty, "not_queried", False),
        ]):
            key = dict(cohort="FIXTURE", cell="B", scene=f"FIXTURE_{i}", pair=["B","C"])
            b["reference"].append(dict(key, insertion=insertion, graph=graph, truth=truth,
                                       injected=injected, covered=covered))
            b["runtime"].append(dict(key, graph=parent, queried_pairs=[key["pair"]] if queried else [],
                trace=dict(pair=key["pair"], handling=handling) if queried else None,
                parent_state=("compelled" if i == 0 else "reversible" if queried else "absent"),
                handling=handling))
            if size >= 8 and i in (1, 2):
                b["runtime"][-1]["queried_pairs"] = list(chain["undirected"])
                prefix = [dict(index=0, proposal=["A", "B"], handling="compatible")] if i == 1 else []
                b["runtime"][-1]["trace"]["steps"] = prefix + [
                    dict(index=len(prefix), proposal=injected, handling=handling)]
        for ref, run in zip(b["reference"], b["runtime"]):
            b["inventory"].append(dict({k:ref[k] for k in ("cohort","cell","scene","pair")},
                                       reference_sha256=digest(ref), runtime_sha256=digest(run)))
        return b
    def seal(b):
        b["hashes"] = {k:digest(b[k]) for k in ("inventory","reference","runtime")}
        return b
    b = seal(build())
    out = verified_cell_b(b, require_graph_sources=True)
    assert [out[r][c] for r,c in (("GT-i","Est-compelled"), ("GT-ii","Est-reversible-conflict"),
            ("GT-iii","Est-reversible-compatible"), ("GT-iii","Not-queried"))] == [1]*4
    assert sum(sum(v.values()) for v in out.values()) == 4
    assert canonical(out) == canonical(verified_cell_b(seal(
        {k:v[::-1] for k,v in b.items() if k != "hashes"})))
    for file, index, field, value, error in (
        ("reference", 1, "insertion", "GT-iii", "insertion disagrees"),
        ("runtime", 1, "trace", None, "missing or wrong"),
        ("runtime", 3, "handling", "compatible", "classification evidence"),
    ):
        bad = deepcopy(b)
        bad[file][index][field] = value
        bad["inventory"][index][file+"_sha256"] = digest(bad[file][index])
        with pytest.raises(ValueError, match=error):
            verified_cell_b(seal(bad), require_graph_sources=True)
    print("Cell B graph fixture SHA-256:", digest(out))
def test_large_cell_b_prefix():
    from copy import deepcopy
    from fourgraph.partial_graph import validate_cpdag
    from fourgraph.p1_v5_descriptive_report import _fixture_cpdag, _outcome_from_graph
    for n in range(8,21):
        nodes = [f"N{i:02}" for i in range(n)]
        path = list(zip(nodes, nodes[1:]))
        graph = dict(nodes=nodes, directed=[], undirected=path)
        parent = _fixture_cpdag(graph)
        if n == 8:
            validate_cpdag(parent)
        pair = path[1]
        steps = [dict(index=0, proposal=path[0], handling="compatible"),
                 dict(index=1, proposal=pair[::-1], handling="conflict")]
        row = dict(graph=graph, queried_pairs=path, trace=dict(pair=pair, steps=steps, handling="conflict"))
        assert _outcome_from_graph(row, pair) == "Est-reversible-conflict"
        for change in ("reorder", "rewrite", "missing"):
            bad = deepcopy(row)
            if change == "reorder":
                bad["trace"]["steps"].reverse()
            elif change == "rewrite":
                bad["trace"]["steps"][-1]["handling"] = bad["trace"]["handling"] = "compatible"
            else:
                bad["trace"] = None
            with pytest.raises(ValueError):
                _outcome_from_graph(bad, pair)
        row["trace"]["steps"] = [dict(index=0, proposal=pair[::-1], handling="compatible")]
        row["trace"]["handling"] = "compatible"
        assert _outcome_from_graph(row, pair) == "Est-reversible-compatible"
