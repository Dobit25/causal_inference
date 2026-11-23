import hashlib

import numpy as np
import pytest

from fourgraph.p1_v5_scoring_replay import (
    canonical, digest, fixture_simulation_adapter, fixture_test_adapter,
    paired_count_batches,
)


def fixture():
    contexts = [
        dict(scene="FIXTURE_01", method=m, nodes=["A", "B", "C"],
             scm_edges=[["A", "B"], ["B", "C"]], queried_pairs=[["A", "B"]],
             parent_pairs=[["A", "B"]] if m == "p1v5" else None)
        for m in ("p1v5", "llm_only")
    ]
    predictions = [
        dict(scene=c["scene"], method=c["method"], context_sha256=digest(c),
             published=edges)
        for c, edges in zip(contexts, [[["A", "B"]], [["A", "C"], ["B", "C"]]])
    ]
    return contexts, predictions


def test_replay_same_bytes_and_boundary():
    c, p = fixture()
    test = canonical(fixture_test_adapter(c, p, digest(p)))
    simulation = canonical(fixture_simulation_adapter(
        [{"context": x, "prediction": y} for x, y in zip(c, p)]
    ))
    expected = b'[{"edge":["A","C"],"method":"llm_only","rq1_error":true,"rq2_eligible":false,"scene":"FIXTURE_01"},{"edge":["B","C"],"method":"llm_only","rq1_error":false,"rq2_eligible":false,"scene":"FIXTURE_01"},{"edge":["A","B"],"method":"p1v5","rq1_error":false,"rq2_eligible":true,"scene":"FIXTURE_01"}]\n'
    assert test == simulation == expected
    assert hashlib.sha256(test).hexdigest() == hashlib.sha256(expected).hexdigest()


def test_fail_closed():
    c, p = fixture()
    with pytest.raises(ValueError, match="prediction hash"):
        fixture_test_adapter(c, p, "bad")
    with pytest.raises(ValueError, match="prediction identity"):
        fixture_test_adapter(c, p[:1], digest(p[:1]))
    with pytest.raises(ValueError, match="duplicate identity"):
        fixture_test_adapter(c, p + p, digest(p + p))
    p[0]["context_sha256"] = "bad"
    with pytest.raises(ValueError, match="context hash"):
        fixture_test_adapter(c, p, digest(p))
    p[0]["context_sha256"] = digest(c[0])
    p[0]["published"] = [["B", "C"]]
    with pytest.raises(ValueError, match="outside required parent"):
        fixture_test_adapter(c, p, digest(p))
    p[0]["published"] = []
    assert len(fixture_test_adapter(c, p, digest(p))) == 2


def test_repeated_scene_scalar_reference_and_batch_invariance():
    counts = np.array([[1, 7, 0], [4, 1, 3], [9, 0, 2]])
    draws = [[0, 0, 2], [2, 2, 2], [1, 0, 1]]
    scalar = [sum((counts[s] for s in draw)).tolist() for draw in draws]
    assert scalar[0] == [11, 14, 2]
    for size in (1, 2, 20):
        assert np.concatenate(list(paired_count_batches(counts, draws, size))).tolist() == scalar
