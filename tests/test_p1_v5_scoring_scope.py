import pytest

from fourgraph.p1_v5_scoring_scope import classify_publication, llm_only_acyclic


def test_shared_rq_boundary():
    parent = {frozenset(("A", "B"))}
    context = dict(nodes={"A", "B", "C"}, parent_pairs=parent,
                   scm_edges={("A", "B"), ("B", "C")}, queried_pairs=parent)
    for method in ("llm_only", "llm_as_prior"):
        assert classify_publication(method, ("B", "C"), **context) == (False, False)
        assert classify_publication(method, ("A", "C"), **context) == (True, False)
        assert classify_publication(method, ("B", "A"), **context) == (True, True)
    for method in ("p1v5", "bootstrap", "parser", "naive_hybrid"):
        with pytest.raises(ValueError, match="outside required parent"):
            classify_publication(method, ("B", "C"), **context)
        assert classify_publication(method, ("A", "B"), **context) == (False, True)


def test_text_only_feasibility_needs_no_parent():
    nodes = {"A", "B", "C"}
    assert llm_only_acyclic(nodes, [("B", "C"), ("A", "B")])
    assert not llm_only_acyclic(nodes, [("B", "C"), ("A", "B"), ("C", "A")])
