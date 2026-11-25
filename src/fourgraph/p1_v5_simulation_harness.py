"""Registered scenario inventory and fixture-only scorer/gate wiring."""
from hashlib import sha256
from fractions import Fraction

import numpy as np
from scipy.stats import beta

from .p1_v5_fixture_provenance import replay_blobs

RQ1 = ("rq1_bootstrap", "rq1_llm_only", "rq1_prior")
RQ2 = ("rq2_llm_only", "rq2_parser")
ALL = RQ1 + RQ2
PHASES = ("TIME", "NOMINAL", "CAL", "VERIFY")


def _cell(n, kind, h, r, bins, nulls=(), positives=()):
    return dict(studies=n, kind=kind, h=h, r=r, bins=bins, nulls=nulls, positives=positives)


CELLS = {
    "J0": _cell(5000, "inference", 0, 0, 10, ALL),
    "J1": _cell(5000, "inference", .15, .70, 10, ALL),
    "J2": _cell(5000, "inference", .15, .85, 2, ALL),
    "J3": _cell(5000, "inference", 0, .70, 10, ALL),
    "J4": _cell(5000, "inference", 0, .70, 10, ALL),
    "J5": _cell(5000, "inference", .15, .70, 10, ALL),
    "J6": _cell(5000, "inference", 0, .70, 10, ALL),
    "P1": _cell(5000, "inference", .15, .70, 10, RQ1[1:] + RQ2, RQ1[:1]),
    "P2": _cell(5000, "inference", .15, .70, 10, RQ1 + RQ2[:1], RQ2[1:]),
    "P3": _cell(2000, "positive", .15, .70, 10, (), RQ1[1:] + RQ2[:1]),
    **{f"F{i}": _cell(500, "logic", .15, .70, 20) for i in range(1, 5)},
}
CONFIG = dict(namespace="P1V5.4", phases=PHASES, inner_draws=10000,
              fallback=("0.9", "0.8", "0.7", "0.6", "0.5"), cells=CELLS)


def seed_for(phase, scenario, study, stream):
    if (phase not in PHASES or scenario not in CELLS or type(study) is not int
            or not 0 <= study < CELLS[scenario]["studies"] or not stream or "|" in stream):
        raise ValueError("invalid registered RNG key")
    key = f'{CONFIG["namespace"]}|{phase}|{scenario}|{study}|{stream}'
    return int.from_bytes(sha256(key.encode("utf-8")).digest()[:16], "big")


def rng_for(phase, scenario, study, stream):
    return np.random.Generator(np.random.PCG64(seed_for(phase, scenario, study, stream)))


def paired_draws(phase, scenario, study, *, scenes=80, draws=10000):
    """One index matrix shared by all methods and candidate tails."""
    if scenes < 1 or draws < 1:
        raise ValueError("empty bootstrap dimensions")
    return rng_for(phase, scenario, study, "draws").integers(
        0, scenes, size=(draws, scenes), dtype=np.int64)


def select_cal_multipliers(affected, cal_results):
    """Select from precomputed family-null gate flags, not positive gates."""
    families = {"rq1", "rq2"}
    if not affected <= families or set(cal_results) != affected:
        raise ValueError("invalid CAL family inventory")
    selected = dict.fromkeys(families, Fraction(1))
    for family in sorted(affected):
        candidates = cal_results[family]
        if set(candidates) != set(CONFIG["fallback"]):
            raise ValueError("incomplete CAL candidate inventory")
        winner = next((x for x in CONFIG["fallback"] if candidates[x] is True), None)
        if winner is None:
            return None
        selected[family] = Fraction(winner)
    return selected


def score_fixture(manifest_blob, manifest_sha256, artifacts, draws, **settings):
    return replay_blobs(manifest_blob, manifest_sha256, artifacts, draws,
                        adapter="simulation", **settings)


def classify_study(scenario, decisions):
    """Consume scorer flags only; never recompute a scientific decision."""
    if set(decisions) != set(ALL):
        raise ValueError("missing scorer contrast")
    cell = CELLS[scenario]
    def claim(k):
        return decisions[k]["na"] is None and decisions[k]["favorable"] is True
    return dict(null={name: any(claim(k) for k in cell["nulls"] if k in family)
                      for name, family in (("rq1", RQ1), ("rq2", RQ2))
                      if set(family) & set(cell["nulls"])},
                positive={k: claim(k) for k in cell["positives"]})


def fixture_study(phase, scenario, study, records, priors):
    from .p1_v5_scoring_replay import digest
    seed_for(phase, scenario, study, "draws")
    return dict(identity=(phase, scenario, study), records=records, priors=priors,
                payload_sha256=digest([records, priors]))


def paired_fixture_study(phase, scenario, study, rq1, rq2):
    from .p1_v5_scoring_replay import digest
    key = (phase, scenario, study)
    dh = digest(paired_draws(*key).tolist())
    parts = {}
    for role, (records, priors) in (("rq1", rq1), ("rq2", rq2)):
        part = dict(role=role, identity=key, draws_sha256=dh, records=records, priors=priors)
        parts[role] = part
    return dict(identity=key, parts=parts, payload_sha256=digest(parts),
                rq_hashes={role:digest(part) for role,part in parts.items()})


def _validate_parts(item, draws_hash):
    from .p1_v5_scoring_replay import digest
    parts = item["parts"]
    if (set(parts) != {"rq1", "rq2"} or digest(parts) != item["payload_sha256"]
            or item["rq_hashes"] != {k:digest(v) for k,v in parts.items()}):
        raise ValueError("incomplete or altered RQ payloads")
    grids = []
    for role, part in parts.items():
        if (part["role"] != role or part["identity"] != item["identity"]
                or part["draws_sha256"] != draws_hash):
            raise ValueError("RQ role, study or draws mismatch")
        grid = {}
        for record in part["records"]:
            c = record["context"]
            key = c["scene"], c["method"]
            if key in grid:
                raise ValueError("duplicate RQ scene/method")
            grid[key] = digest(c)
        scenes = {s for s,m in grid}
        if (len(scenes) != 80 or set(grid) != {(s,m) for s in scenes
                for m in ("p1v5","bootstrap","llm_only","parser")}):
            raise ValueError("incomplete RQ scene inventory")
        grids.append(grid)
    if grids[0] != grids[1]:
        raise ValueError("RQ scene contexts differ")


def _cutoff_counts(part, matched):
    """Observed pooled prefixes only; eligibility/dedup comes from the scorer."""
    from collections import Counter
    sizes = Counter(tuple(score) for row in part["records"] if row["context"]["method"] == "p1v5"
                    for score in row["prediction"]["scores"])
    ends, total = set(), 0
    for rank in sorted(sizes, reverse=True):
        total += sizes[rank]
        ends.add(total)
    counts = Counter()
    for fit in part["priors"]:
        counts[fit["threshold"]] += len(fit["published"])
    if any(not 0 < counts[q] <= total for q in matched):
        raise ValueError("invalid matched cutoff")
    return dict(eligible=len(matched), interior=sum(counts[q] not in ends for q in matched))


def _null_diagnostics(scenario, rows):
    n = len(rows)
    contrasts = {}
    for k in CELLS[scenario]["nulls"]:
        ds = [r["decisions"][k] for r in rows]
        eligible = sum(d["na"] is None for d in ds)
        rejected = sum(d["na"] is None and d["favorable"] for d in ds)
        contrasts[k] = dict(studies=n, eligible=eligible, na=n-eligible, rejected=rejected,
                            na_rate=(n-eligible)/n, rejection_rate=rejected/n,
                            rejection_given_eligible=rejected/eligible if eligible else None)
    report = dict(null_contrasts=contrasts)
    if scenario == "J6":
        cuts = [r["cutoffs"] for r in rows]
        interior = sum(c["interior"] for c in cuts)
        report["cutoffs"] = dict(studies=n, eligible=sum(c["eligible"] for c in cuts),
            interior=interior, studies_with_interior=sum(c["interior"]>0 for c in cuts),
            interpretation="INTERPRETABLE" if interior else "NOT_INTERPRETABLE_NO_INTERIOR")
    return report


def _score_fixture_tally_impl(phase, scenario, expected_studies, fixtures, multiplier_list):
    """Shared single-pass scorer over one or more multiplier pairs for frozen fixtures."""
    from .p1_v5_scoring_replay import digest, score_simulation_fixture
    allowed = {Fraction(1), *(Fraction(x) for x in CONFIG["fallback"])}
    if not multiplier_list:
        raise ValueError("invalid fixture tail configuration")
    for multipliers in multiplier_list:
        if set(multipliers) != {"rq1", "rq2"} or any(
                not isinstance(x, Fraction) or x not in allowed for x in multipliers.values()):
            raise ValueError("invalid fixture tail configuration")
    expected = {(phase, scenario, i) for i in expected_studies}
    if not expected or len(expected) != len(expected_studies):
        raise ValueError("invalid expected study inventory")
    indexed = {}
    draws_by_key = {}
    for item in fixtures:
        key = item["identity"]
        if key not in expected or key in indexed:
            raise ValueError("unexpected or duplicate fixture identity")
        if "parts" in item:
            draws_arr = paired_draws(*key)
            draws_hash = digest(draws_arr.tolist())
            _validate_parts(item, draws_hash)
            draws_by_key[key] = (draws_arr, draws_hash)
        elif digest([item["records"], item["priors"]]) != item["payload_sha256"]:
            raise ValueError("fixture payload hash mismatch")
        indexed[key] = item
    if set(indexed) != expected:
        raise ValueError("missing fixture identity")

    def to_tail_spec(m):
        return (m["rq1"], {k: m["rq2"] / 40 for k in RQ2})

    states = [dict(configuration={k: str(m[k]) for k in ("rq1", "rq2")},
                   null={}, positive={}, rows=[]) for m in multiplier_list]
    for key in sorted(indexed):
        item = indexed[key]
        if key in draws_by_key:
            draws_arr, draws_hash = draws_by_key[key]
        else:
            draws_arr = paired_draws(*key)
            draws_hash = digest(draws_arr.tolist())
        clones = (RQ2 if scenario == "F4" else ("rq2_parser",)
                  if scenario in ("F1", "F2", "F3") else ())
        audit = {k: {label: dict(opportunities=0, violations=0)
                     for label in ("empty_zero", "matched_clone")} for k in clones}
        if "parts" in item:
            rq1_tails = {i: to_tail_spec(m) for i, m in enumerate(multiplier_list)}
            rq2_tails = {i: to_tail_spec(m) for i, m in enumerate(multiplier_list)}
            if phase == "VERIFY":
                nom_spec = (Fraction(1), {k: Fraction(1, 40) for k in RQ2})
                if any(m["rq1"] != 1 for m in multiplier_list):
                    rq1_tails["nominal"] = nom_spec
                if any(m["rq2"] != 1 for m in multiplier_list):
                    rq2_tails["nominal"] = nom_spec
            first_all = score_simulation_fixture(
                item["parts"]["rq1"]["records"], item["parts"]["rq1"]["priors"], draws_arr,
                clone_audit=None, families=("rq1",), tail_sets=rq1_tails)
            second_all = score_simulation_fixture(
                item["parts"]["rq2"]["records"], item["parts"]["rq2"]["priors"], draws_arr,
                clone_audit=audit or None, families=("rq2",), tail_sets=rq2_tails)
            rq_hashes = dict(item["rq_hashes"])
        else:
            all_tails = {i: to_tail_spec(m) for i, m in enumerate(multiplier_list)}
            combined_all = score_simulation_fixture(
                item["records"], item["priors"], draws_arr,
                clone_audit=audit or None, tail_sets=all_tails)
            rq_hashes = None

        cutoffs_cache = {}
        for idx, m in enumerate(multiplier_list):
            if "parts" in item:
                decisions = {**{k: first_all[idx][k] for k in RQ1},
                             **{k: second_all[idx][k] for k in RQ2}}
                bound_report = {}
                if phase == "VERIFY":
                    base_rq1 = first_all["nominal"] if m["rq1"] != 1 else decisions
                    base_rq2 = second_all["nominal"] if m["rq2"] != 1 else decisions
                    for keys, base in ((RQ1, base_rq1), (RQ2, base_rq2)):
                        for k in keys:
                            bound_report[k] = {
                                label: {f: obj[k][f] for f in ("lower", "na", "alpha")}
                                for label, obj in (("nominal", base), ("selected", decisions))
                            }
            else:
                decisions = combined_all[idx]
                bound_report = {}
            st = states[idx]
            flags = classify_study(scenario, decisions)
            for group, counts in ((flags["null"], st["null"]), (flags["positive"], st["positive"])):
                for name, claim in group.items():
                    counts[name] = counts.get(name, 0) + int(claim)
            row_extra = {}
            if scenario == "J6":
                matched_key = tuple(decisions["rq1_prior"]["matched_thresholds"])
                if matched_key not in cutoffs_cache:
                    cutoffs_cache[matched_key] = _cutoff_counts(
                        item.get("parts", {}).get("rq1", item), list(matched_key))
                row_extra["cutoffs"] = dict(cutoffs_cache[matched_key])
            if bound_report:
                row_extra["bound_report"] = bound_report
            if rq_hashes is not None:
                row_extra["rq_hashes"] = dict(rq_hashes)
            if audit:
                row_extra["clone_audit"] = {
                    ak: {albl: dict(acnts) for albl, acnts in aval.items()}
                    for ak, aval in audit.items()
                }
            st["rows"].append(dict(
                identity=key, configuration=st["configuration"], decisions=decisions,
                **row_extra, payload_sha256=item["payload_sha256"], draws_sha256=draws_hash))
    return [dict(studies=len(st["rows"]), null=st["null"], positive=st["positive"],
                 positive_na={k: sum(r["decisions"][k]["na"] is not None for r in st["rows"])
                              for k in st["positive"]},
                 rows=st["rows"]) for st in states]


def score_fixture_tally(phase, scenario, expected_studies, fixtures, multipliers):
    """Reduced replay only: tally scorer decisions without applying gate thresholds."""
    return _score_fixture_tally_impl(phase, scenario, expected_studies, fixtures, [multipliers])[0]


def score_fixture_tally_grid(phase, scenario, expected_studies, fixtures, multiplier_list):
    """Score multiple multiplier pairs over frozen fixtures in a single draw pass per study."""
    return _score_fixture_tally_impl(phase, scenario, expected_studies, fixtures, list(multiplier_list))


def assess_counts(scenario, studies, null, positive, *, positive_na=None, logic_violations=0, invariants=None, bound_reports=None, diagnostics=None):
    """Apply fixed denominators; suitable for synthetic tally fixtures."""
    cell = CELLS[scenario]
    keys = {name for name, family in (("rq1", RQ1), ("rq2", RQ2))
            if set(family) & set(cell["nulls"])}
    if (studies != cell["studies"] or set(null) != keys or set(positive) != set(cell["positives"])
            or any(type(x) is not int or not 0 <= x <= studies for x in [*null.values(), *positive.values(), logic_violations])
            or (cell["kind"] != "logic" and logic_violations)):
        raise ValueError("invalid registered tallies")
    null_checks = {}
    for k, n in null.items():
        upper = float(beta.ppf(.95, n + 1, studies - n)) if n < studies else 1.0
        null_checks[k] = dict(count=n, upper=upper, passed=upper <= .06)
    if positive_na is None and not positive:
        positive_na = {}
    if positive_na is None or set(positive_na) != set(positive):
        raise ValueError("missing positive-control NA inventory")
    positive_checks = {}
    for k, n in positive.items():
        na = positive_na[k]
        if type(na) is not int or not 0 <= na <= studies - n:
            raise ValueError("inconsistent positive-control partition")
        positive_checks[k] = dict(count=n, detected=n, estimable_not_detected=studies-n-na,
            na=na, denominator=studies, detection_rate=n/studies, na_rate=na/studies,
            ci95=[float(beta.ppf(.025,n,studies-n+1)) if n else 0.,
                  float(beta.isf(.025,n+1,studies-n)) if n < studies else 1.],
            passed=5*n >= 4*studies)
    return dict(passed=not logic_violations and all(v["passed"] for v in
                [*null_checks.values(), *positive_checks.values()]), studies=studies,
                null=null_checks, positive=positive_checks, logic_violations=logic_violations,
                **({"diagnostics": diagnostics} if diagnostics is not None else {}),
                **({"bound_reports": bound_reports} if bound_reports else {}),
                **({"invariants": invariants} if invariants is not None else {}))


def run_fixture_phases(prepare, tally):
    """Offline orchestration: prepare once per phase; tally frozen fixtures."""
    return _run_phases(prepare, tally, assess_counts)


def _make_cal_cached_tally():
    """Reuse all 5 fallback evaluations within a single frozen CAL dataset only."""
    cal_state = {"frozen": None, "cache": {}}

    def tally_bound(frozen, multipliers):
        if frozen[0] != "CAL":
            return _score_phase_fixture_tallies(frozen, multipliers)
        if cal_state["frozen"] is not frozen:
            cal_state["frozen"] = frozen
            cal_state["cache"] = {}
        key = (str(multipliers["rq1"]), str(multipliers["rq2"]))
        if key not in cal_state["cache"]:
            nominal = Fraction(1)
            adjusted = [f for f in ("rq1", "rq2") if multipliers[f] != nominal]
            if len(adjusted) == 1:
                fam = adjusted[0]
                mult_list = [{**{"rq1": nominal, "rq2": nominal}, fam: Fraction(x)}
                             for x in CONFIG["fallback"]]
                outputs = _score_phase_fixture_tallies_grid(frozen, mult_list)
                for m, out in zip(mult_list, outputs):
                    cal_state["cache"][(str(m["rq1"]), str(m["rq2"]))] = out
            else:
                cal_state["cache"][key] = _score_phase_fixture_tallies(frozen, multipliers)
        return cal_state["cache"][key]

    return tally_bound


def run_registered_fixture_phases(prepare):
    """Strict inventory path. This entrypoint is for offline fixtures only."""
    def prepare_bound(phase):
        fixtures = prepare(phase)
        if set(fixtures) != set(CELLS):
            raise ValueError("incomplete scenario inventory")
        for scenario, items in fixtures.items():
            if any("parts" not in item for item in items):
                raise ValueError("registered study requires two RQ payloads")
            expected = {(phase, scenario, i) for i in range(CELLS[scenario]["studies"])}
            actual = [item["identity"] for item in items]
            if len(actual) != len(expected) or set(actual) != expected:
                raise ValueError("incorrect phase study inventory")
        return phase, fixtures

    return run_fixture_phases(prepare_bound, _make_cal_cached_tally())


def _format_phase_scenario_tally(phase, scenario, result, multipliers):
    violations = 0
    invariants = {}
    def log(name, opportunities, failures):
        counts = invariants.setdefault(name, dict(opportunities=0, violations=0))
        counts["opportunities"] += opportunities
        counts["violations"] += failures
    if CELLS[scenario]["kind"] == "logic":
        for row in result["rows"]:
            before = sum(x["violations"] for x in invariants.values())
            for k, audit in row["clone_audit"].items():
                for name, counts in audit.items():
                    log(f"{k}.{name}", counts["opportunities"], counts["violations"])
            for key, contrast in row["decisions"].items():
                if key not in RQ2:
                    continue
                undefined = not all(contrast[k] for k in (
                    "primary_yield", "supported_pairs", "non_supported_pairs"))
                expected = ("NA_UNDEFINED_YIELD_OR_STRATUM" if undefined else
                            "NA_LOW_COVERAGE_COMPARATOR"
                            if 4 * contrast["baseline_yield"] < contrast["primary_yield"]
                            else None)
                clone = key == "rq2_parser" or scenario == "F4"
                log(f"{key}.availability", 1, int(contrast["na"] != expected))
                log(f"{key}.fixed_tail", 1, int(Fraction(contrast["alpha"]) != multipliers["rq2"] / 40))
                if expected is not None:
                    log(f"{key}.no_na_claim", 1, int(contrast["favorable"]))
                if clone and expected is None:
                    log(f"{key}.observed_clone", 1, int(
                        contrast["effect"] is None
                        or abs(Fraction(contrast["effect"])) > Fraction(1, 10**12)))
            violations += int(sum(x["violations"] for x in invariants.values()) > before)
    entry = dict(studies=result["studies"], null=result["null"],
                 positive=result["positive"], positive_na=result["positive_na"],
                 logic_violations=violations)
    if invariants:
        entry["invariants"] = invariants
    entry["diagnostics"] = _null_diagnostics(scenario, result["rows"])
    if phase == "VERIFY":
        entry["bound_reports"] = [
            dict(identity=r["identity"], contrasts=r["bound_report"])
            for r in result["rows"] if "bound_report" in r]
    return entry


def _score_phase_fixture_tallies(frozen, multipliers):
    phase, fixtures = frozen
    output = {}
    for scenario, items in fixtures.items():
        result = score_fixture_tally(
            phase, scenario, tuple(item["identity"][2] for item in items), items, multipliers)
        output[scenario] = _format_phase_scenario_tally(phase, scenario, result, multipliers)
    return output


def _score_phase_fixture_tallies_grid(frozen, multiplier_list):
    phase, fixtures = frozen
    outputs = [{} for _ in multiplier_list]
    for scenario, items in fixtures.items():
        results = score_fixture_tally_grid(
            phase, scenario, tuple(item["identity"][2] for item in items), items, multiplier_list)
        for idx, (m, res) in enumerate(zip(multiplier_list, results)):
            outputs[idx][scenario] = _format_phase_scenario_tally(phase, scenario, res, m)
    return outputs


def _run_phases(prepare, tally, evaluate_counts):
    trace = []
    nominal = dict(rq1=Fraction(1), rq2=Fraction(1))

    def evaluate(phase, frozen, multipliers):
        raw = tally(frozen, dict(multipliers))
        if set(raw) != set(CELLS):
            raise ValueError("incomplete phase tally inventory")
        checks = {cell: evaluate_counts(cell, **raw[cell]) for cell in CELLS}
        trace.append(dict(phase=phase, multipliers={k: str(v) for k, v in multipliers.items()},
                          checks=checks))
        return checks

    def null_pass(checks, family):
        return all(row["null"][family]["passed"] for row in checks.values()
                   if family in row["null"])

    def finish(status, reason):
        phase = ("VERIFY" if reason.startswith("VERIFY") else "NOMINAL"
                 if reason in ("NOMINAL", "NOMINAL_POSITIVE") else None)
        last = trace[-1]["checks"]["J6"].get("diagnostics", {}).get("cutoffs")
        return dict(status=status, reason=reason, positive_decision_phase=phase, trace=trace,
                    **({"j6_cutoff_interpretation":last["interpretation"]} if last else {}))

    checks = evaluate("NOMINAL", prepare("NOMINAL"), nominal)
    if any(row["logic_violations"] for row in checks.values()):
        return finish("STOP", "NOMINAL_LOGIC")
    affected = {family for family in nominal if not null_pass(checks, family)}
    if not affected:
        return (finish("PASS", "NOMINAL") if all(row["passed"] for row in checks.values())
                else finish("STOP", "NOMINAL_POSITIVE"))
    frozen = prepare("CAL")
    flags = {}
    for family in sorted(affected):
        flags[family] = {}
        for candidate in CONFIG["fallback"]:
            multipliers = dict(nominal, **{family: Fraction(candidate)})
            checks = evaluate("CAL", frozen, multipliers)
            if any(row["logic_violations"] for row in checks.values()):
                return finish("STOP", "CAL_LOGIC")
            flags[family][candidate] = null_pass(checks, family)
    selected = select_cal_multipliers(affected, flags)
    if selected is None:
        return finish("STOP", "CAL_NO_CANDIDATE")
    checks = evaluate("VERIFY", prepare("VERIFY"), selected)
    return (finish("PASS", "VERIFY") if all(row["passed"] for row in checks.values())
            else finish("STOP", "VERIFY_GATE"))
