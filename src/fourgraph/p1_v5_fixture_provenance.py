"""Strict offline artifact envelope for Cell A fixtures, not a live loader."""
import hashlib
import json
from .p1_v5_provenance_contract import select_audit_blocks, validate_audit_lineage, validate_prior_runs

from .p1_v5_scoring_replay import (
    _index, canonical, digest, score_simulation_fixture, score_test_fixture,
)

DIRECT = {"A_TO_B_DIRECT", "B_TO_A_DIRECT"}
LABELS = DIRECT | {"NEGATED", "HYPOTHETICAL_UNCERTAIN",
                   "ASSOCIATION_OR_INDIRECT", "CONFLICT_OR_ABSENT"}


AUDIT_ARTIFACTS = {"audit_blocks", "audit_consensus", "audit_frame", "audit_votes", "audit_decisions"}


def _audit_join(data, scenes, labels, roster):
    frame = _index(data["audit_frame"], ("cell", "scene", "block_id"))
    selected = select_audit_blocks(data["audit_frame"])
    decisions = validate_audit_lineage(selected, data["audit_votes"], data["audit_decisions"], roster, LABELS)
    fields = ("scene", "block_id")
    blocks = _index(data["audit_blocks"], fields)
    audits = _index(data["audit_consensus"], fields)
    if blocks.keys() != audits.keys():
        raise ValueError("audit block grid mismatch")
    expected = {(s, b) for cell, s, b in selected if cell == "A"}
    if blocks.keys() != expected:
        raise ValueError("Cell A audit selection mismatch")
    result = {}
    for key, b in sorted(blocks.items()):
        s = key[0]
        if (s,) not in scenes:
            raise ValueError("unknown audit scene")
        scene = scenes[s,]
        a = audits[key]
        if (frame[("A", *key)]["block_sha256"] != digest(b)
                or decisions[("A", *key)]["label"] != a["consensus_label"]):
            raise ValueError("audit consensus lineage mismatch")
        if b["scene_sha256"] != digest(scene) or a["block_sha256"] != digest(b):
            raise ValueError("audit block binding mismatch")
        start, end = b["span"]
        pair = tuple(b["pair"])
        if (len(pair) != 2 or pair[0] >= pair[1]
                or frozenset(pair) not in {frozenset(p) for p in scene["queried_pairs"]}
                or not 0 <= start < end <= len(scene["text"])):
            raise ValueError("invalid audit pair or span")
        if hashlib.sha256(scene["text"][start:end].encode()).hexdigest() != b["text_sha256"]:
            raise ValueError("audit text hash mismatch")
        old, new = b["construction_label"], a["consensus_label"]
        if old not in LABELS or new not in LABELS:
            raise ValueError("invalid categorical audit label")
        if (old in DIRECT) != (frozenset(pair) in {frozenset(p) for p in labels[s,]["supported"]}):
            raise ValueError("audit construction label mismatch")
        value = (new in DIRECT, old != new and {old, new} <= DIRECT, old != new)
        if (s, pair) in result:
            raise ValueError("duplicate audited pair")
        result[s, pair] = value
    return result

def _read(blob, expected):
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError("artifact byte hash mismatch")
    value = json.loads(blob)
    if canonical(value) != blob:
        raise ValueError("noncanonical artifact")
    return value


def replay_blobs(manifest_blob, manifest_sha256, blobs, draws, *, adapter, **settings):
    manifest = _read(manifest_blob, manifest_sha256)
    if manifest["scope"] != ["FIXTURE", "A"]:
        raise ValueError("not a Cell A fixture")
    names = {"scenes", "labels", "parents", "predictions", "prior_requests", "prior_outputs"}
    if "prior_runs" in manifest["artifacts"]:
        names.add("prior_runs")
    if AUDIT_ARTIFACTS & set(manifest["artifacts"]):
        names |= AUDIT_ARTIFACTS
    if "audits" in settings:
        raise ValueError("artifact replay requires pinned audit records")
    if set(blobs) != names or set(manifest["artifacts"]) != names:
        raise ValueError("artifact inventory mismatch")
    data = {name: _read(blobs[name], manifest["artifacts"][name]) for name in names}
    for name, rows in data.items():
        if name in {"audit_frame", "audit_votes", "audit_decisions"}:
            if any(r["scope"] != ["FIXTURE", r["cell"]] or r["cell"] not in {"A", "B"}
                   or not r["scene"].startswith("FIXTURE_") for r in rows):
                raise ValueError("audit lineage scope mismatch")
            continue
        if any(row["scope"] != manifest["scope"] or not row["scene"].startswith("FIXTURE_") for row in rows):
            raise ValueError("row scope mismatch")
    scenes = _index(data["scenes"], ("scene",))
    labels = _index(data["labels"], ("scene",))
    parents = _index(data["parents"], ("scene", "method"))
    preds = _index(data["predictions"], ("scene", "method"))
    requests = _index(data["prior_requests"], ("scene", "threshold"))
    outputs = _index(data["prior_outputs"], ("scene", "threshold"))
    methods = ("p1v5", "bootstrap", "llm_only", "parser")
    grid = {(s, m) for s, in scenes for m in methods}
    fits = {(s, q) for s, in scenes for q in range(1, 6)}
    if scenes.keys() != labels.keys() or parents.keys() != grid or preds.keys() != grid:
        raise ValueError("scene/method grid mismatch")
    if requests.keys() != fits or outputs.keys() != fits:
        raise ValueError("prior fit grid mismatch")
    if "prior_runs" in data:
        trusted = manifest["prior_contract"]
        inputs = _index(trusted["job_inputs"], ("scene", "threshold"))
        validate_prior_runs(requests, outputs, _index(data["prior_runs"], ("scene", "threshold")),
                            dict(engine_sha256=trusted["engine_sha256"],
                                 job_inputs={k:v["input_sha256"] for k,v in inputs.items()}))
    contexts, predictions, priors = [], [], []
    for key in sorted(grid):
        s, method = key
        scene, label, parent, pred = scenes[s,], labels[s,], parents[key], preds[key]
        if (scene["text_sha256"] != hashlib.sha256(scene["text"].encode("utf-8")).hexdigest()
                or scene["pool_sha256"] != digest(scene["queried_pairs"])):
            raise ValueError("text or pool hash mismatch")
        if label["scene_sha256"] != digest(scene) or parent["scene_sha256"] != digest(scene):
            raise ValueError("label or parent scene binding mismatch")
        if pred["parent_sha256"] != digest(parent) or pred["scene_sha256"] != digest(scene):
            raise ValueError("prediction binding mismatch")
        if method == "llm_only":
            if parent["pairs"] is not None:
                raise ValueError("unexpected parent for LLM-only")
        elif parent["pairs"] != parents[s, "p1v5"]["pairs"]:
            raise ValueError("wrong designated parent")
        nodes = set(scene["nodes"])
        for pairs in (scene["queried_pairs"], label["scm_edges"], label["supported"], parent["pairs"] or []):
            if (any(len(e) != 2 or e[0] == e[1] or not set(e) <= nodes for e in pairs)
                    or len({frozenset(e) for e in pairs}) != len(pairs)):
                raise ValueError("invalid or duplicate scene pair")
        c = dict(scene=s, method=method, nodes=scene["nodes"], scm_edges=label["scm_edges"],
                 queried_pairs=scene["queried_pairs"], supported=label["supported"], parent_pairs=parent["pairs"])
        contexts.append(c)
        predictions.append(dict(scene=s, method=method, context_sha256=digest(c),
                                published=pred["published"], scores=pred["scores"]))
        if method == "p1v5":
            if not {frozenset(p) for p in scene["queried_pairs"]} <= {frozenset(p) for p in parent["pairs"]}:
                raise ValueError("query outside primary parent")
            for q in range(1, 6):
                req, out = requests[s, q], outputs[s, q]
                if req["scene_sha256"] != digest(scene) or out["request_sha256"] != digest(req):
                    raise ValueError("prior request/output binding mismatch")
                priors.append(dict(scene=s, threshold=q, context_sha256=digest(c),
                                   required=req["required"], published=out["published"]))
    if "audit_blocks" in data:
        settings["audits"] = _audit_join(data, scenes, labels, manifest["audit_roster"])
    if adapter == "test":
        return score_test_fixture(contexts, predictions, priors, draws, digest([predictions, priors]), **settings)
    if adapter == "simulation":
        records = [dict(context=c, prediction=p) for c, p in zip(contexts, predictions)]
        return score_simulation_fixture(records, priors, draws, **settings)
    raise ValueError("unknown fixture adapter")
