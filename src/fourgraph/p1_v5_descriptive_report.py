"""Descriptive aggregation of already joined, reference-scored pair records."""
from collections import Counter
from fractions import Fraction

AXIS_A = ("paraphrase", "multi_sentence", "negation", "hypothesis",
          "association", "conflict", "absent")
INSERTION = ("GT-i", "GT-ii", "GT-iii")
OUTCOME = ("Est-compelled", "Est-reversible-conflict",
           "Est-reversible-compatible", "Not-queried")


def cell_a_point_report(contexts, predictions):
    """Score supplied frozen publications; do not invent a missing baseline."""
    from .p1_v5_scoring_replay import _normalize, _index
    _normalize(contexts, predictions)
    ctx, pred = (_index(rows, ("scene","method")) for rows in (contexts,predictions))
    scenes = sorted({s for s,m in ctx})
    methods = ("p1v5","bootstrap","naive_hybrid")
    ledger, totals = [], {m: Counter() for m in methods}
    for s in scenes:
        primary = ctx[s,"p1v5"]
        truth = {tuple(e) for e in primary["scm_edges"]}
        pool = {tuple(sorted(e)) for e in primary["parent_pairs"]}
        for m in methods:
            c, p = ctx[s,m], pred[s,m]
            if {tuple(e) for e in c["scm_edges"]} != truth or {tuple(sorted(e)) for e in c["parent_pairs"]} != pool:
                raise ValueError("incomparable Cell A source")
            accepted = {tuple(sorted(e)):tuple(e) for e in p["published"]}
            if m == "naive_hybrid" and set(accepted) != pool:
                raise ValueError("naive hybrid cannot abstain")
            for pair in sorted(pool):
                direction = accepted.get(pair)
                ledger.append(dict(scene=s,method=m,pair=pair,accepted=direction,
                                   scm_correct=None if direction is None else direction in truth))
            totals[m].update(scm=len(truth), published=len(accepted),
                             errors=sum(e not in truth for e in accepted.values()))
    points = {m:dict(c, coverage=str(Fraction(c["published"],c["scm"])) if c["scm"] else None,
                     risk=str(Fraction(c["errors"],c["published"])) if c["published"] else None)
              for m,c in totals.items()}
    delta = (str(Fraction(points["p1v5"]["coverage"])-Fraction(points["bootstrap"]["coverage"]))
             if totals["p1v5"]["scm"] else None)
    return dict(points=points, delta_cmax_p1v5_minus_bootstrap=delta, publications=ledger)


def parent_direction_report(rows, scene_ids, draws):
    """Descriptive micro accuracy on published parent-reversible directions."""
    ids = tuple(sorted(scene_ids))
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("invalid scene inventory")
    per_scene = {scene: Counter() for scene in ids}
    strata = {name: Counter() for name in ("compelled", "reversible")}
    seen = set()
    for row in rows:
        s, pair = row["scene"], tuple(sorted(row["pair"]))
        key = (s, pair)
        if key in seen or s not in per_scene or len(pair) != 2 or pair[0] == pair[1]:
            raise ValueError("invalid parent-pair identity")
        seen.add(key)
        kind = row["parent_state"]
        p, c = row["published"], row["correct"]
        if type(p) is not bool or type(c) is not bool or (c and not p):
            raise ValueError("invalid publication flags")
        strata[kind].update(eligible=1, published=int(p), correct=int(c))
        if kind == "reversible":
            per_scene[s].update(published=int(p), correct=int(c))
    draws_used, estimates = 0, []
    for draw in draws:
        if len(draw) != len(ids) or any(type(i) is not int or not 0 <= i < len(ids) for i in draw):
            raise ValueError("invalid scene bootstrap draw")
        draws_used += 1
        n = sum(per_scene[ids[i]]["published"] for i in draw)
        if n:
            estimates.append(Fraction(sum(per_scene[ids[i]]["correct"] for i in draw), n))
    if not draws_used:
        raise ValueError("missing bootstrap draws")
    estimates.sort()
    def tail(k):
        return estimates[(k * len(estimates) + 39) // 40 - 1]
    def ratio(c, n):
        return str(Fraction(c, n)) if n else None
    rev = strata["reversible"]
    return dict(
        scope="descriptive_only", chance="1/2", scene_count=len(ids),
        strata={k: dict(eligible=v["eligible"], published=v["published"], correct=v["correct"],
                        precision=ratio(v["correct"], v["published"]),
                        coverage=ratio(v["published"], v["eligible"])) for k, v in strata.items()},
        accuracy=ratio(rev["correct"], rev["published"]),
        accuracy_minus_chance=(str(Fraction(rev["correct"], rev["published"]) - Fraction(1, 2))
                               if rev["published"] else None),
        ci95=[str(tail(1)), str(tail(39))] if estimates else None,
        bootstrap_draws=draws_used, undefined_draws=draws_used - len(estimates),
        ci_rule="percentile_on_defined_draws")


def descriptive_tables(axis_a, axis_b):
    """One record per declared method/scene/pair, supplied by the caller."""
    counts = {s: Counter() for s in AXIS_A}
    seen = set()
    methods = set()
    for row in axis_a:
        methods.add(row["method"])
        if len(methods) > 1:
            raise ValueError("Axis A tables must be computed per method")
        key = (row["method"], row["scene"], tuple(sorted(row["pair"])))
        if key in seen:
            raise ValueError("duplicate Axis A identity")
        seen.add(key)
        c = counts[row["stratum"]]
        p, correct, supported = (row[k] for k in ("published", "correct", "supported"))
        if any(type(x) is not bool for x in (p, correct, supported)) or (correct and not p):
            raise ValueError("invalid Axis A publication flags")
        c.update(dict(pairs=1, published=int(p), correct=int(correct),
                      supported=int(supported), correct_supported=int(correct and supported),
                      non_supported=int(not supported), published_non_supported=int(p and not supported)))
    def ratio(n, d):
        return str(Fraction(n, d)) if d else None
    a = {s: dict(counts={k:c[k] for k in (
        "pairs", "published", "correct", "supported", "correct_supported",
        "non_supported", "published_non_supported")},
        precision=ratio(c["correct"], c["published"]),
        abstention=ratio(c["pairs"]-c["published"], c["pairs"]),
        supported_recall=ratio(c["correct_supported"], c["supported"]),
        udr=ratio(c["published_non_supported"], c["non_supported"])) for s,c in counts.items()}
    b = {i: dict.fromkeys(OUTCOME, 0) for i in INSERTION}
    seen.clear()
    for row in axis_b:
        key = (row["scene"], tuple(sorted(row["pair"])))
        if key in seen:
            raise ValueError("duplicate Axis B identity")
        seen.add(key)
        b[row["insertion"]][row["outcome"]] += 1
    return dict(scope="descriptive_only", axis_a=a, axis_b=b)


def report_from_verified_pairs(contexts, predictions, metadata, metadata_sha256, draws):
    """Join frozen descriptive annotations to validated scorer inputs by identity."""
    from .p1_v5_scoring_replay import _index, _normalize, digest
    if digest(metadata) != metadata_sha256:
        raise ValueError("report metadata hash mismatch")
    _normalize(contexts, predictions)
    ctx = _index(contexts, ("scene", "method"))
    pred = _index(predictions, ("scene", "method"))
    annotations = _index(metadata["axis_a"], ("scene", "pair_key"))
    expected = {(s, "|".join(sorted(pair))) for (s, m), c in ctx.items()
                if m == "p1v5" for pair in c["queried_pairs"]}
    if set(annotations) != expected:
        raise ValueError("incorrect report pair inventory")
    sections = {}
    for method in sorted({m for _, m in ctx}):
        a, parent, scenes = [], [], []
        for (s, m), c in sorted(ctx.items()):
            if m != method:
                continue
            scenes.append(s)
            p = {tuple(sorted(e)): tuple(e) for e in pred[s, m]["published"]}
            scm = {tuple(e) for e in c["scm_edges"]}
            supported = {tuple(sorted(e)) for e in c["supported"]}
            for pair in sorted({tuple(sorted(e)) for e in c["queried_pairs"]}):
                annotation = annotations[s, "|".join(pair)]
                primary = ctx[s, "p1v5"]
                if annotation["context_sha256"] != digest(primary):
                    raise ValueError("report annotation context mismatch")
                row = dict(scene=s, pair=pair, method=m, published=pair in p,
                           correct=p.get(pair) in scm, supported=pair in supported)
                a.append(dict(row, stratum=annotation["stratum"]))
                parent.append(dict(row, parent_state=annotation["parent_state"]))
        sections[method] = dict(
            axis_a=descriptive_tables(a, [])["axis_a"],
            parent_direction=parent_direction_report(parent, scenes, draws))
    return dict(scope="descriptive_only", methods=sections,
                axis_b=verified_cell_b(metadata["axis_b"], require_graph_sources=True))


def verified_cell_b(bundle, *, require_graph_sources=False):
    """Fixture contract: separate inventory, reference and runtime artifacts."""
    from .p1_v5_scoring_replay import digest
    if not bundle:
        return descriptive_tables([], [])["axis_b"]
    if set(bundle) != {"inventory", "reference", "runtime", "hashes"}:
        raise ValueError("invalid Cell B artifact inventory")
    def index(name):
        rows = bundle[name]
        if digest(rows) != bundle["hashes"].get(name):
            raise ValueError("Cell B artifact hash mismatch")
        result = {}
        for row in rows:
            pair = tuple(sorted(row["pair"]))
            key = (row["cohort"], row["cell"], row["scene"], pair)
            if (row["cohort"] != "FIXTURE" or row["cell"] != "B"
                    or not row["scene"].startswith("FIXTURE_")
                    or len(pair) != 2 or pair[0] == pair[1] or key in result):
                raise ValueError("invalid or duplicate Cell B identity")
            result[key] = row
        return result
    inventory, reference, runtime = map(index, ("inventory", "reference", "runtime"))
    if not inventory or inventory.keys() != reference.keys() or inventory.keys() != runtime.keys():
        raise ValueError("missing or unexpected Cell B identity")
    joined = []
    for key, frozen in sorted(inventory.items()):
        ref, run = reference[key], runtime[key]
        if digest(ref) != frozen["reference_sha256"] or digest(run) != frozen["runtime_sha256"]:
            raise ValueError("Cell B source binding mismatch")
        parent, handling = run["parent_state"], run["handling"]
        outcome = {("absent", "not_queried"): "Not-queried",
                   ("compelled", "queried"): "Est-compelled",
                   ("reversible", "conflict"): "Est-reversible-conflict",
                   ("reversible", "compatible"): "Est-reversible-compatible"}.get((parent, handling))
        if outcome is None or ref["insertion"] not in INSERTION:
            raise ValueError("invalid Cell B classification evidence")
        if require_graph_sources or "graph" in ref or "graph" in run:
            if _insertion_from_graph(ref, key[3]) != ref["insertion"]:
                raise ValueError("Cell B insertion disagrees with graph")
            if _outcome_from_graph(run, key[3]) != outcome:
                raise ValueError("Cell B outcome disagrees with graph/query trace")
        joined.append(dict(scene=key[2], pair=key[3], insertion=ref["insertion"], outcome=outcome))
    return descriptive_tables([], joined)["axis_b"]


def _fixture_cpdag(data):
    from .partial_graph import PartialGraph, validate_cpdag
    graph = PartialGraph.build(data["nodes"], data["directed"], data["undirected"])
    if len(graph.nodes) < 8:
        validate_cpdag(graph)
    else:
        from .partial_graph import PartialGraph, unshielded_colliders
        if len(graph.nodes) > 20:
            raise ValueError("outside Cell B contract")
        colliders = unshielded_colliders(graph)
        forced = {(x,b) for a,b,c in colliders for x in (a,c)}
        base = PartialGraph.build(graph.nodes, forced, graph.skeleton - {tuple(sorted(e)) for e in forced})
        for a,b in graph.skeleton:
            directions = {e for e in ((a,b),(b,a)) if _can_extend(base, {e})}
            expected = {(a,b),(b,a)} if (a,b) in graph.undirected else graph.directed & {(a,b),(b,a)}
            if directions != expected:
                raise ValueError("not a completed CPDAG")
    return graph


def _can_extend(graph, extra):
    from .partial_graph import PartialGraph, consistent_extension, unshielded_colliders
    try:
        p = PartialGraph.build(graph.nodes, graph.directed | extra,
                               graph.undirected - {tuple(sorted(e)) for e in extra})
        return unshielded_colliders(consistent_extension(p)) == unshielded_colliders(graph)
    except ValueError:
        return False


def _insertion_from_graph(row, pair):
    from .partial_graph import PartialGraph, consistent_extension, dag_to_cpdag_exact, unshielded_colliders
    if not {"graph", "truth", "injected", "covered"} <= row.keys():
        raise ValueError("missing Cell B reference graph evidence")
    graph = _fixture_cpdag(row["graph"])
    truth = PartialGraph.build(graph.nodes, row["truth"])
    if (truth.skeleton != graph.skeleton or not graph.directed <= truth.directed
            or unshielded_colliders(truth) != unshielded_colliders(graph)):
        raise ValueError("Cell B truth and reference CPDAG disagree")
    injected = tuple(row["injected"])
    covered = {tuple(e) for e in row["covered"]}
    if (tuple(sorted(injected)) != pair or injected[::-1] not in truth.directed
            or not covered <= truth.directed or injected[::-1] in covered
            or any(not set(pair).intersection(e) for e in covered)):
        raise ValueError("invalid Cell B injection or neighbor evidence")
    if injected[::-1] in graph.directed:
        return "GT-i"
    def fits(edges):
        try:
            forced = PartialGraph.build(graph.nodes, graph.directed | edges,
                                        graph.undirected - {tuple(sorted(e)) for e in edges})
            return unshielded_colliders(consistent_extension(forced)) == unshielded_colliders(graph)
        except ValueError:
            return False
    if not fits({injected}):
        raise ValueError("invalid reversal of reversible edge")
    return "GT-iii" if fits(covered | {injected}) else "GT-ii"


def _outcome_from_graph(row, pair):
    if not {"graph", "queried_pairs", "trace"} <= row.keys():
        raise ValueError("missing Cell B runtime graph evidence")
    graph = _fixture_cpdag(row["graph"])
    queries = [tuple(sorted(e)) for e in row["queried_pairs"]]
    if len(set(queries)) != len(queries) or not set(queries) <= graph.skeleton:
        raise ValueError("invalid Cell B query inventory")
    trace = row["trace"]
    if pair not in queries:
        if pair in graph.skeleton:
            raise ValueError("missing parent pair in query pool")
        if trace is not None:
            raise ValueError("unexpected Cell B processing trace")
        return "Not-queried"
    if not isinstance(trace, dict) or tuple(sorted(trace.get("pair", []))) != pair:
        raise ValueError("missing or wrong Cell B processing trace")
    if pair not in graph.undirected:
        if trace.get("handling") != "queried":
            raise ValueError("invalid compelled handling")
        return "Est-compelled"
    if len(graph.nodes) >= 8 or "steps" in trace:
        accepted = set()
        seen = set()
        steps = trace.get("steps", [])
        if not steps or tuple(sorted(steps[-1]["proposal"])) != pair:
            raise ValueError("missing ordered proposal prefix")
        for i, step in enumerate(steps):
            edge = tuple(step["proposal"])
            key = tuple(sorted(edge))
            if step["index"] != i or key in seen or key not in queries or key not in graph.undirected:
                raise ValueError("invalid proposal order or identity")
            seen.add(key)
            compatible = _can_extend(graph, accepted | {edge})
            handling = "compatible" if compatible else "conflict"
            if step["handling"] != handling:
                raise ValueError("trace conflicts with extension replay")
            if compatible:
                accepted.add(edge)
        if trace["handling"] != handling:
            raise ValueError("incorrect final handling")
    return {"conflict": "Est-reversible-conflict",
            "compatible": "Est-reversible-compatible"}.get(trace.get("handling"))
