"""Descriptive Cell A sensitivity using the same scorer and fixed draws."""
from fractions import Fraction as F

from .p1_v5_scoring_core import score_cell_a


def first_nonpositive(levels, lower_bound):
    for level in sorted(set(levels)):
        lower = lower_bound(level)
        if lower is not None and F(lower) <= 0:
            return str(level)
    return "not reached"


def sensitivity(rows, scenes, priors, draws, labels, audits, primary, **settings):
    """Audit values: (consensus supported, inverted[, categorical flip])."""
    if not set(audits) <= set(labels):
        raise ValueError("audit outside queried fixture pairs")

    def run(mapping, selected, prefix):
        info = {s: dict(v, supported_pairs=0, non_supported_pairs=0) for s, v in scenes.items()}
        for (s, _), sup in mapping.items():
            info[s]["supported_pairs" if sup else "non_supported_pairs"] += 1
        filtered = []
        for row in rows:
            key = row["scene"], tuple(sorted(row["edge"]))
            filtered.append(dict(row, rq2_eligible=key in mapping, supported=mapping.get(key, False)))
        call_settings = dict(settings)
        call_settings.setdefault("families", (prefix,))
        result = score_cell_a(filtered, info, priors, draws, selected=selected, **call_settings)
        return {k:v for k,v in result.items() if k.startswith(prefix)}

    audited = {s for s, _ in audits}
    inverted = {s for (s, _), v in audits.items() if v[1]}
    flipped = {s for (s, pair), v in audits.items()
               if v[1] or v[0] != labels[s, pair] or (len(v) == 3 and v[2])}
    corrected = {**labels, **{k:v[0] for k,v in audits.items()}}
    clean = audited - inverted
    def descriptive(mapping, selected, prefix):
        return dict(scenes=len(selected), contrasts=run(mapping, selected, prefix))
    out = dict(descriptive=True, audited_pairs=len(audits),
               direction_inversions=sum(v[1] for v in audits.values()),
               rq1_clean=descriptive(labels, clean, "rq1"),
               rq2_verified=descriptive({k:v[0] for k,v in audits.items()}, audited, "rq2"),
               rq2_corrected=descriptive(corrected, set(scenes), "rq2"),
               rq2_excluded=descriptive(labels, set(scenes)-flipped, "rq2"),
               tipping={})
    publication = {(r["method"], r["scene"], tuple(sorted(r["edge"]))) for r in rows}
    for method in ("llm_only", "parser"):
        contrast = "rq2_" + method
        if not primary[contrast]["favorable"]:
            out["tipping"][contrast] = {"status":"not applicable: primary not favorable"}
            continue
        positive = sorted((k for k in labels.keys()-audits.keys() if labels[k]),
                          key=lambda k: (not (("p1v5", *k) in publication and (method, *k) not in publication), k))
        negative = sorted((k for k in labels.keys()-audits.keys() if not labels[k]),
                          key=lambda k: (not ((method, *k) in publication and ("p1v5", *k) not in publication), k))
        levels = {F(0), F(1)}
        for group in (positive, negative):
            levels.update(F(i,len(group)) for i in range(1,len(group)+1))
        evaluated = []
        def bound(level):
            mapping = dict(labels)
            mapping.update(dict.fromkeys(positive[:int(level*len(positive))], False))
            mapping.update(dict.fromkeys(negative[:int(level*len(negative))], True))
            result = run(mapping, None, "rq2")[contrast]
            evaluated.append(dict(rho=str(level), lower=result["lower"], na=result["na"]))
            return result["lower"]
        out["tipping"][contrast] = dict(rho_star=first_nonpositive(levels, bound), evaluated=evaluated)
    return out
