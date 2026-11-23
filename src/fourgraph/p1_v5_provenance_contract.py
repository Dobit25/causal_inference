"""Production-shaped provenance checks; enabled for offline fixtures only."""
from .p1_v5_scoring_replay import _index, digest

AUDIT_SEED = "P1V5_AUDIT_SAMPLE_SEED_20261121"
AUDIT_QUOTAS = {
    ("A", "negation"): 35, ("A", "hypothesis"): 35, ("A", "association"): 35,
    ("A", "multisentence"): 15, ("A", "conflict"): 15, ("A", "direct"): 8,
    ("B", "injected_direct"): 7,
}


def validate_prior_runs(requests, outputs, runs, trusted):
    if (requests.keys() != outputs.keys() or requests.keys() != runs.keys()
            or requests.keys() != trusted["job_inputs"].keys()):
        raise ValueError("prior run grid mismatch")
    identities = set()
    for key, req in requests.items():
        run, out = runs[key], outputs[key]
        expected_id = digest(dict(request=digest(req), engine=trusted["engine_sha256"],
                                  input=trusted["job_inputs"][key]))
        if run["run_id"] in identities:
            raise ValueError("duplicate prior run identity")
        identities.add(run["run_id"])
        if (run["run_id"] != expected_id or run["engine_sha256"] != trusted["engine_sha256"]
                or run["input_sha256"] != trusted["job_inputs"][key]
                or run["request_sha256"] != digest(req)):
            raise ValueError("prior run configuration mismatch")
        if out["run_id"] != expected_id or run["output_sha256"] != digest(out):
            raise ValueError("prior run/output mismatch")


def select_audit_blocks(frame, quotas=AUDIT_QUOTAS):
    """Candidate serialization for the registered seed/quotas, pending Amendment 0."""
    keys = _index(frame, ("cell", "scene", "block_id"))
    selected = {}
    for (cell, stratum), n in quotas.items():
        group = {k:v for k,v in keys.items() if k[0] == cell and v["stratum"] == stratum}
        if len(group) < n:
            raise ValueError("audit stratum under quota")
        ordered = sorted(group, key=lambda k: (digest([AUDIT_SEED, *k]), k))
        selected.update({k:digest(group[k]) for k in ordered[:n]})
    return selected


def validate_audit_lineage(selected, submissions, decisions, roster, allowed_labels):
    if len(roster) != 2 or len(set(roster)) != 2 or not all(roster):
        raise ValueError("invalid two-rater roster")
    key_fields = ("cell", "scene", "block_id")
    votes = _index(submissions, (*key_fields, "rater"))
    resolved = _index(decisions, key_fields)
    if votes.keys() != {(*k, r) for k in selected for r in roster} or resolved.keys() != selected.keys():
        raise ValueError("audit lineage grid mismatch")
    for key, block_hash in selected.items():
        a, b = [votes[(*key,r)] for r in roster]
        decision = resolved[key]
        if (any(v["block_sha256"] != block_hash or v["label"] not in allowed_labels for v in (a,b))
                or decision["vote_sha256"] != sorted([digest(a),digest(b)])
                or decision["block_sha256"] != block_hash or decision["label"] not in allowed_labels):
            raise ValueError("audit adjudication binding mismatch")
        if a["label"] == b["label"]:
            if decision["mode"] != "agreement" or decision["label"] != a["label"]:
                raise ValueError("audit agreement mismatch")
        elif (decision["mode"] == "discussion" and sorted(decision["participants"]) == sorted(roster)):
            continue
        elif (decision["mode"] == "third_human" and len(decision["participants"]) == 1
              and decision["participants"][0] and decision["participants"][0] not in roster):
            continue
        else:
            raise ValueError("audit adjudication provenance mismatch")
    return resolved
