"""Fixture-only integration; deliberately has no study-file execution path."""

import hashlib
import json

import numpy as np

from .p1_v5_scoring_scope import classify_publication, llm_only_acyclic
from .p1_v5_scoring_core import score_cell_a
from fractions import Fraction


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _index(rows, fields):
    result = {}
    for row in rows:
        key = tuple(row[f] for f in fields)
        if key in result:
            raise ValueError("duplicate identity")
        result[key] = row
    return result


def _check_fixture_id(scene):
    if not scene.startswith("FIXTURE_"):
        raise ValueError("only fixture scenes are enabled")


def _normalize(contexts, predictions):
    contexts = _index(contexts, ("scene", "method"))
    predictions = _index(predictions, ("scene", "method"))
    if not contexts or contexts.keys() != predictions.keys():
        raise ValueError("missing or unexpected prediction identity")
    rows = []
    for key, ctx in sorted(contexts.items()):
        _check_fixture_id(key[0])
        pred = predictions[key]
        if pred["context_sha256"] != digest(ctx):
            raise ValueError("context hash mismatch")
        edges = [tuple(edge) for edge in pred["published"]]
        if len({frozenset(edge) for edge in edges}) != len(edges):
            raise ValueError("duplicate publication pair")
        if key[1] == "llm_only" and not llm_only_acyclic(ctx["nodes"], edges):
            raise ValueError("cyclic LLM-only output")
        universe = {frozenset(p) for p in ctx["queried_pairs"]}
        parent = ctx["parent_pairs"]
        for edge in sorted(edges):
            err, eligible = classify_publication(
                key[1], edge, nodes=ctx["nodes"],
                parent_pairs=None if parent is None else {frozenset(p) for p in parent},
                scm_edges={tuple(e) for e in ctx["scm_edges"]}, queried_pairs=universe,
            )
            rows.append(dict(scene=key[0], method=key[1], edge=edge,
                             rq1_error=err, rq2_eligible=eligible))
    return rows


def fixture_test_adapter(contexts, predictions, expected_prediction_sha256):
    """Verify the frozen prediction payload before joining fixture contexts."""
    if digest(predictions) != expected_prediction_sha256:
        raise ValueError("prediction hash mismatch")
    return _normalize(contexts, predictions)


def fixture_simulation_adapter(records):
    """Adapt prewritten records only, not a simulation generator."""
    return _normalize([r["context"] for r in records], [r["prediction"] for r in records])


def _score_fixture(contexts, predictions, priors, draws, normalized, *, audits=None,
                   descriptive_metadata=None, descriptive_sha256=None, **settings):
    scene_info, metadata = {}, {}
    ctx_by = _index(contexts, ("scene", "method"))
    for c in contexts:
        s = c["scene"]
        labels = {frozenset(pair) for pair in c["supported"]}
        query = {frozenset(pair) for pair in c["queried_pairs"]}
        if not labels <= query:
            raise ValueError("supported labels outside query")
        fingerprint = digest({k: c[k] for k in ("nodes", "scm_edges", "supported", "queried_pairs")})
        info = dict(scm_count=len(c["scm_edges"]), supported_pairs=len(labels),
                    non_supported_pairs=len(query - labels), context=fingerprint)
        if scene_info.setdefault(s, info) != info:
            raise ValueError("inconsistent scene truth or query")
    if set(ctx_by) != {(s, m) for s in scene_info for m in
                       ("p1v5", "bootstrap", "llm_only", "parser")}:
        raise ValueError("incomplete primary method grid")
    for p in predictions:
        if len(p["scores"]) != len(p["published"]):
            raise ValueError("missing rank")
        for edge, score in zip(p["published"], p["scores"]):
            if not score or any(not isinstance(v, (int, str)) or isinstance(v, bool) for v in score):
                raise ValueError("invalid exact score")
            metadata[p["scene"], p["method"], tuple(edge)] = tuple(Fraction(v) for v in score)
    for row in normalized:
        key = row["scene"], row["method"]
        row["score"] = metadata[key + (row["edge"],)]
        row["supported"] = frozenset(row["edge"]) in {
            frozenset(p) for p in ctx_by[key]["supported"]}
    indexes = _index(priors, ("threshold", "scene"))
    if set(indexes) != {(t, s) for t in range(1, 6) for s in scene_info}:
        raise ValueError("incomplete prior fit grid")
    thresholds = []
    for t in range(1, 6):
        constraints, counts = {}, {}
        for s in scene_info:
            fit = indexes[t, s]
            c = ctx_by[s, "p1v5"]
            if fit["context_sha256"] != digest(c):
                raise ValueError("prior context hash mismatch")
            edges = [tuple(e) for e in fit["published"]]
            required = [tuple(e) for e in fit["required"]]
            if len({frozenset(e) for e in edges}) != len(edges):
                raise ValueError("duplicate prior output")
            if not llm_only_acyclic(c["nodes"], required):
                raise ValueError("invalid prior constraints")
            constraints[s] = tuple(sorted(set(required)))
            counts[s] = (len(edges), sum(classify_publication(
                "llm_as_prior", e, nodes=c["nodes"], parent_pairs=None,
                scm_edges={tuple(x) for x in c["scm_edges"]}, queried_pairs=set(),
            )[0] for e in edges))
        thresholds.append((t, constraints, counts))
    primary = score_cell_a(normalized, scene_info, thresholds, draws, **settings)
    output = {}
    if descriptive_metadata is not None or descriptive_sha256 is not None:
        from .p1_v5_descriptive_report import report_from_verified_pairs
        output["descriptive"] = report_from_verified_pairs(
            contexts, predictions, descriptive_metadata, descriptive_sha256, draws)
    if audits is None:
        return dict(primary=primary, **output) if output else primary
    from .p1_v5_scoring_sensitivity import sensitivity
    labels = {}
    for s in scene_info:
        ctx = ctx_by[s, "p1v5"]
        supported = {tuple(sorted(p)) for p in ctx["supported"]}
        labels.update({(s, tuple(sorted(p))): tuple(sorted(p)) in supported
                       for p in ctx["queried_pairs"]})
    sensitivity_settings = {k:v for k,v in settings.items() if k != "report"}
    return dict(primary=primary, **output, sensitivity=sensitivity(
        normalized, scene_info, thresholds, draws, labels, audits,
        primary["contrasts"] if settings.get("report") else primary, **sensitivity_settings))


def score_test_fixture(contexts, predictions, priors, draws, expected_payload_sha256, **settings):
    if digest([predictions, priors]) != expected_payload_sha256:
        raise ValueError("frozen payload hash mismatch")
    return _score_fixture(contexts, predictions, priors, draws, _normalize(contexts, predictions), **settings)


def score_simulation_fixture(records, priors, draws, **settings):
    return _score_fixture([r["context"] for r in records], [r["prediction"] for r in records],
                          priors, draws, fixture_simulation_adapter(records), **settings)


def paired_count_batches(scene_counts, draws, batch_size):
    """Aggregate integer sufficient counts via complete-scene multiplicities.

    Draws use canonical integer scene indices. All columns share a draw.
    This primitive does not calculate contrast-specific bootstrap bounds.
    """
    counts = np.asarray(scene_counts)
    draws = np.asarray(draws)
    if (counts.ndim != 2 or not len(counts) or counts.dtype.kind not in "iu"
            or np.any(counts < 0) or draws.ndim != 2 or draws.dtype.kind not in "iu"
            or draws.shape[1] != len(counts) or not len(draws)
            or np.any(draws < 0) or np.any(draws >= len(counts)) or batch_size < 1):
        raise ValueError("invalid bootstrap inputs")
    if int(counts.max(initial=0)) * len(counts) > np.iinfo(np.int64).max:
        raise ValueError("count overflow")
    for start in range(0, len(draws), batch_size):
        batch = draws[start:start + batch_size]
        weights = np.zeros((len(batch), len(counts)), dtype=np.int64)
        np.add.at(weights, (np.arange(len(batch))[:, None], batch), 1)
        yield weights @ counts.astype(np.int64, copy=False)
