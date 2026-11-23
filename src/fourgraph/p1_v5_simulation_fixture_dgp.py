"""Fixture-only generator for registered scenario mechanisms (no study runner)."""
from math import ceil, floor, sqrt

import numpy as np
from scipy.special import ndtr

from .p1_v5_scoring_replay import digest
from .p1_v5_simulation_harness import CELLS, rng_for


def prior_prefix(items, q, bins, split):
    """Items are (edge index, bin, independent tie key); never take errors as input."""
    if split:
        return sorted(items, key=lambda x: (-x[1], x[2], x[0]))[:ceil(q * len(items) / 5)]
    return [x for x in items if x[1] >= bins - ceil(q*bins/5)]


def fixture_dgp(cell, *, rq=1, index=0, phase="TIME"):
    if rq not in (1, 2):
        raise ValueError("unknown RQ")
    cfg = CELLS[cell]
    h, r, bins = (cfg[k] for k in ("h", "r", "bins"))
    rng = lambda key: rng_for(phase, cell, index, key)
    common, labels = rng("fixture_common"), rng("fixture_labels")
    ties = rng("fixture_prior_ties")
    streams = {m:rng("fixture_" + m) for m in ("p1v5","bootstrap","llm_only","parser","prior")}
    perturb = rng("fixture_extra_accept")
    records, priors = [], []
    pooled, contexts, directions = [], {}, {}
    for i in range(80):
        j = i // 20
        n = (8,16,24,35)[j] if cell == "J5" else 8+2*j
        s = f"FIXTURE_DGP_{i:02}"
        nodes = ["X", *[f"Y{k:02}" for k in range(n)]]
        edges = [["X", node] for node in nodes[1:]]
        k = floor(n/5) + int(labels.random() < n/5 % 1) if cell == "J5" else n//2
        sup = np.zeros(n, dtype=bool)
        sup[labels.permutation(n)[:k]] = True
        d = int(common.choice([-1,1]))
        z = common.standard_normal((3,n))
        u = {m:ndtr(sqrt(r)*z + sqrt(1-r)*g.standard_normal((3,n))) for m,g in streams.items()}
        state = {}
        for m, v in u.items():
            keep = v[0] < np.where(sup, .65-h*d, .35+h*d)
            score = (bins*v[2]).astype(int)
            if m == "prior":
                keep, score = state["p1v5"][:2]
            prob = .32-.025*score if cell in ("J3","J6") else .18+h*d
            if ((cell == "P1" and m == "bootstrap" and rq == 1)
                    or (cell == "P3" and rq == 1 and m in ("llm_only","prior"))):
                prob += .15
            if rq == 2 and ((cell == "P2" and m == "parser") or (cell == "P3" and m == "llm_only")):
                keep |= ~sup & (perturb.random(n) < .35)
            state[m] = keep, score, v[1] < prob
        if rq == 2 and cell.startswith("F"):
            cutoff = {"F1":4,"F2":5,"F3":6,"F4":1}[cell]
            keep, score, wrong = state["p1v5"]
            for m in (("parser","llm_only") if cell == "F4" else ("parser",)):
                state[m] = keep & (score >= bins-cutoff), score, wrong
        def oriented(idx, wrong):
            return edges[idx][::-1] if wrong[idx] else edges[idx]
        for m in streams:
            if m == "prior":
                continue
            keep, score, wrong = state[m]
            c = dict(scene=s, method=m, nodes=nodes, scm_edges=edges, queried_pairs=edges,
                     supported=[e for e,yes in zip(edges,sup) if yes], parent_pairs=None if m=="llm_only" else edges)
            p = dict(scene=s, method=m, context_sha256=digest(c),
                     published=[oriented(k,wrong) for k in range(n) if keep[k]],
                     scores=[[int(score[k])] for k in range(n) if keep[k]])
            records.append(dict(context=c,prediction=p))
            if m == "p1v5":
                primary = c
        keep, score, wrong = state["prior"]
        items = [(k, int(score[k]), float(key)) for k,key in enumerate(ties.random(n)) if keep[k]]
        if cell in ("J4", "J6"):
            contexts[s] = digest(primary)
            for k, rank, tie in items:
                key = (s, k)
                pooled.append((key, rank, tie))
                directions[key] = oriented(k, wrong)
            continue
        for q in range(1,6):
            picked = [oriented(k,wrong) for k,_,_ in prior_prefix(items,q,bins,False)]
            priors.append(dict(scene=s, threshold=q, context_sha256=digest(primary),
                               required=picked, published=picked))
    if contexts:
        by_threshold = {}
        for q in range(1, 6):
            picked = {s: [] for s in contexts}
            for key, _, _ in prior_prefix(pooled, q, bins, True):
                picked[key[0]].append(directions[key])
            by_threshold[q] = picked
        for s, context_sha256 in contexts.items():
            for q, picked in by_threshold.items():
                priors.append(dict(scene=s, threshold=q, context_sha256=context_sha256,
                                   required=picked[s], published=picked[s]))
    return records, priors
