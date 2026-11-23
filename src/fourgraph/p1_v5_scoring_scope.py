"""Publication scope checks for v5.6 Cell A primary contrasts."""

PARENT_BOUND = frozenset({"p1v5", "bootstrap", "parser", "naive_hybrid"})
UNBOUND = frozenset({"llm_only", "llm_as_prior"})


def classify_publication(method, edge, *, nodes, parent_pairs, scm_edges, queried_pairs):
    """Return (RQ1 error, in RQ2 query universe); callers join text labels separately."""
    if method not in PARENT_BOUND | UNBOUND:
        raise ValueError("unknown method")
    source, target = edge
    if source == target or source not in nodes or target not in nodes:
        raise ValueError("invalid scene endpoints")
    pair = frozenset(edge)
    if method in PARENT_BOUND:
        if parent_pairs is None or pair not in parent_pairs:
            raise ValueError("publication outside required parent")
    return edge not in scm_edges, pair in queried_pairs


def llm_only_acyclic(nodes, edges):
    """Graph feasibility for text-only predictions; no parent or MEC input."""
    successors = {node: set() for node in nodes}
    indegree = dict.fromkeys(successors, 0)
    for source, target in edges:
        if source not in successors or target not in successors or source == target:
            raise ValueError("invalid scene endpoints")
        if target not in successors[source]:
            successors[source].add(target)
            indegree[target] += 1
    ready = [node for node, degree in indegree.items() if degree == 0]
    visited = 0
    while ready:
        visited += 1
        for target in successors[ready.pop()]:
            indegree[target] -= 1
            if not indegree[target]:
                ready.append(target)
    return visited == len(indegree)
