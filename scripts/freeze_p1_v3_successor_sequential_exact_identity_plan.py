"""Freeze successor sequential identities, batches and diagnostic subsets offline."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_successor_sequential_exact_identity_plan.yaml"
COMPONENTS = ("graph_candidates", "edge_weights", "observations", "query_order", "story_template", "bootstrap_boss")


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def file_hash(path: Path) -> str:
    return digest(path.read_bytes())


def seed64(master: int, identity: str, component: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{master}|{identity}|{component}".encode()).digest()[:8], "big")


def exact_assignment(ids: list[str], targets: dict[Any, int], master: int, label: str) -> dict[str, Any]:
    ordered = sorted(ids, key=lambda x: (digest(f"{master}|{label}|{x}".encode()), x))
    values: list[Any] = []
    for key, count in targets.items():
        values.extend([key] * int(count))
    if len(values) != len(ids):
        raise RuntimeError(f"target sum mismatch: {label}")
    return dict(zip(ordered, values, strict=True))


def prefix_balance(records: list[dict[str, Any]], master: int) -> list[dict[str, Any]]:
    fields = ("node_count", "assigned_primary_motif", "noise_family", "query_target_stratum")
    categories = {
        field: sorted({item[field] for item in records}, key=str) for field in fields
    }
    remaining = list(records)
    selected: list[dict[str, Any]] = []
    counts = {field: Counter() for field in fields}
    joint = Counter()
    while remaining:
        def score(row: dict[str, Any]) -> tuple[Any, ...]:
            imbalances = []
            square_sum = 0
            for field in fields:
                prospective = counts[field].copy()
                prospective[row[field]] += 1
                vals = [prospective[value] for value in categories[field]]
                imbalances.append(max(vals) - min(vals))
                square_sum += sum(value * value for value in vals)
            key = tuple(row[field] for field in fields)
            tie = digest(f"{master}|prefix|{len(selected)}|{row['study_id']}".encode())
            return (max(imbalances), sum(imbalances), joint[key], square_sum, tie, row["study_id"])
        chosen = min(remaining, key=score)
        remaining.remove(chosen)
        selected.append(chosen)
        for field in fields:
            counts[field][chosen[field]] += 1
        joint[tuple(chosen[field] for field in fields)] += 1
    return selected


def allocate_role(role: str, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    ids = [f"{cfg['namespace']}{index:03d}" for index in range(cfg["scene_count"])]
    dimensions = {
        "node_count": exact_assignment(ids, {int(k): v for k, v in cfg["targets"]["node_count"].items()}, cfg["master_seed"], "node"),
        "assigned_primary_motif": exact_assignment(ids, cfg["targets"]["primary_motif"], cfg["master_seed"], "motif"),
        "noise_family": exact_assignment(ids, cfg["targets"]["noise_family"], cfg["master_seed"], "noise"),
        "query_target_stratum": exact_assignment(ids, cfg["targets"]["query_stratum"], cfg["master_seed"], "query"),
    }
    base = []
    for ordinal, study_id in enumerate(ids):
        row = {
            "schema_version": "fourgraph.p1_v3_successor_sequential_identity.v1",
            "role": role,
            "ordinal": ordinal,
            "study_id": study_id,
            "contract_scene_id": f"scene_{cfg['scene_number_start'] + ordinal:06d}",
            "master_seed": cfg["master_seed"],
            **{field: mapping[study_id] for field, mapping in dimensions.items()},
            "story_template_instance_id": f"{study_id}:story-template-instance",
            "component_seeds": {component: seed64(cfg["master_seed"], study_id, component) for component in COMPONENTS},
            "scene_materialized": False,
        }
        base.append(row)
    ordered = prefix_balance(base, cfg["master_seed"])
    looks = cfg["registered_looks"]
    previous = 0
    for sequence_index, row in enumerate(ordered):
        first_look = next(look for look in looks if sequence_index < look)
        batch_start = previous
        for look in looks:
            if sequence_index < look:
                break
            batch_start = look
        row.update({
            "sequence_index": sequence_index,
            "first_registered_look": first_look,
            "batch_id": f"{role}:000-{first_look:03d}" if batch_start == 0 else f"{role}:{batch_start:03d}-{first_look:03d}",
            "included_in_registered_looks": [look for look in looks if sequence_index < look],
            "diagnostic_memberships": [],
        })
        previous = batch_start
    return ordered


def mark_subsets(by_role: dict[str, list[dict[str, Any]]]) -> dict[str, list[str]]:
    subsets = {
        "a1_method_development": [row["study_id"] for row in by_role["method_development"]],
        "a1_threshold_validation": [row["study_id"] for row in by_role["threshold_validation"][:120]],
        "ambiguous_semantic_calibration": [row["study_id"] for row in by_role["semantic_calibration"][:120]],
        "ambiguous_threshold_validation": [row["study_id"] for row in by_role["threshold_validation"][:120]],
        "nonedge_semantic_calibration": [row["study_id"] for row in by_role["semantic_calibration"][:80]],
        "nonedge_threshold_validation": [row["study_id"] for row in by_role["threshold_validation"][:80]],
    }
    reverse: dict[str, list[str]] = {}
    for name, ids in subsets.items():
        for identity in ids:
            reverse.setdefault(identity, []).append(name)
    for rows in by_role.values():
        for row in rows:
            row["diagnostic_memberships"] = sorted(reverse.get(row["study_id"], []))
            unhashed = dict(row)
            row["identity_sha256"] = digest(canonical(unhashed))
    return subsets


def validate(config: dict[str, Any], rows: list[dict[str, Any]], subsets: dict[str, list[str]]) -> dict[str, Any]:
    if len(rows) != 950:
        raise RuntimeError("identity count mismatch")
    ids = [row["study_id"] for row in rows]
    scenes = [row["contract_scene_id"] for row in rows]
    seeds = [seed for row in rows for seed in row["component_seeds"].values()]
    if len(set(ids)) != 950 or len(set(scenes)) != 950 or len(set(seeds)) != 5700:
        raise RuntimeError("identity/scene/seed collision")
    by_role = {role: [row for row in rows if row["role"] == role] for role in config["roles"]}
    for role, cfg in config["roles"].items():
        role_rows = by_role[role]
        if len(role_rows) != cfg["scene_count"]:
            raise RuntimeError(f"role count mismatch: {role}")
        for look in cfg["registered_looks"]:
            if sum(look in row["included_in_registered_looks"] for row in role_rows) != look:
                raise RuntimeError(f"look nesting mismatch: {role}/{look}")
        for source, field in (("node_count", "node_count"), ("primary_motif", "assigned_primary_motif"), ("noise_family", "noise_family"), ("query_stratum", "query_target_stratum")):
            observed = Counter(row[field] for row in role_rows)
            expected = {int(k) if source == "node_count" else k: v for k, v in cfg["targets"][source].items()}
            if dict(observed) != expected:
                raise RuntimeError(f"marginal mismatch: {role}/{source}")
    expected_subsets = {"a1_method_development": 30, "a1_threshold_validation": 120, "ambiguous_semantic_calibration": 120, "ambiguous_threshold_validation": 120, "nonedge_semantic_calibration": 80, "nonedge_threshold_validation": 80}
    if {key: len(value) for key, value in subsets.items()} != expected_subsets:
        raise RuntimeError("diagnostic subset mismatch")
    if not set(subsets["nonedge_semantic_calibration"]) <= set(subsets["ambiguous_semantic_calibration"]):
        raise RuntimeError("calibration nonedge containment failed")
    if not set(subsets["nonedge_threshold_validation"]) <= set(subsets["ambiguous_threshold_validation"]):
        raise RuntimeError("validation nonedge containment failed")
    if subsets["a1_threshold_validation"] != subsets["ambiguous_threshold_validation"]:
        raise RuntimeError("validation A1/ambiguous identity lock failed")
    return {"identities": 950, "unique_component_seeds": 5700, "registered_looks": 19, "diagnostic_memberships": sum(map(len, subsets.values()))}


def build() -> tuple[bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for key in ("protocol", "audit"):
        path = ROOT / config["parent"][key]
        if file_hash(path) != config["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent {key} drifted")
    protocol = json.loads((ROOT / config["parent"]["protocol"]).read_text(encoding="utf-8"))
    if protocol["status"] != config["parent"]["required_status"] or protocol["authorization_after_freeze"]["next_action"] != config["parent"]["required_next_action"]:
        raise RuntimeError("parent protocol did not authorize identity freeze")
    by_role = {role: allocate_role(role, cfg) for role, cfg in config["roles"].items()}
    subsets = mark_subsets(by_role)
    rows = [row for role in config["roles"] for row in by_role[role]]
    checks = validate(config, rows, subsets)
    identity_bytes = b"".join(canonical(row) + b"\n" for row in rows)
    plan = {
        "schema_version": "fourgraph.p1_v3_successor_sequential_exact_identity_plan.v1",
        "task": config["task"], "status": "FROZEN_OFFLINE_EXACT_IDENTITIES",
        "total_identities": 950,
        "roles": {role: {"scene_count": len(role_rows), "registered_looks": config["roles"][role]["registered_looks"], "batches": dict(Counter(row["batch_id"] for row in role_rows)), "ordered_scene_ids": [row["study_id"] for row in role_rows]} for role, role_rows in by_role.items()},
        "diagnostic_subsets": subsets,
        "existing_final_holdout": {"scenes": 80, "status": "sealed_unchanged", "accessed": False},
        "execution_boundary": config["evidence_boundary"],
        "authorization_after_freeze": config["authorization_after_pass"],
    }
    plan_bytes = canonical(plan) + b"\n"
    report = f"""# P1-v3 successor sequential exact identity plan\n\nThis offline checkpoint freezes **950** future identities: 30 method-development, 440 semantic-calibration and 480 threshold-validation scenes. It fixes every study ID, contract scene ID, component seed, sequential batch, first registered look and diagnostic membership before any scene exists.\n\nCalibration looks are 120, 160, ..., 440; validation looks are 160, 200, ..., 480. Ambiguous subsets contain 120 scenes per inferential phase, non-edge subsets contain 80 and are nested inside them, and the 120-scene validation A1 subset is identical to the validation Ambiguous subset. All diagnostics are therefore available at the first registered look without data-dependent selection.\n\nThe audit passed {checks['identities']} identity checks with {checks['unique_component_seeds']} unique component seeds. This step generated **zero** SCMs, graphs, observations or stories, ran zero BOSS fits and made zero API calls. The existing 80-scene final holdout remained sealed.\n""".encode("utf-8")
    outputs = config["outputs"]
    audit = {
        "schema_version": "fourgraph.p1_v3_successor_sequential_exact_identity_plan_audit.v1",
        "task": config["task"], "status": "PASS_OFFLINE_EXACT_IDENTITY_FREEZE", "checks": checks,
        "dependencies": [{"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": file_hash(CONFIG)}, {"path": "scripts/freeze_p1_v3_successor_sequential_exact_identity_plan.py", "sha256": file_hash(Path(__file__))}, {"path": config["parent"]["protocol"], "sha256": file_hash(ROOT / config["parent"]["protocol"])}, {"path": config["parent"]["audit"], "sha256": file_hash(ROOT / config["parent"]["audit"])}],
        "outputs": [{"path": outputs["identities"], "sha256": digest(identity_bytes), "bytes": len(identity_bytes)}, {"path": outputs["plan"], "sha256": digest(plan_bytes), "bytes": len(plan_bytes)}, {"path": outputs["report"], "sha256": digest(report), "bytes": len(report)}],
        "evidence_boundary": config["evidence_boundary"], "authorization": config["authorization_after_pass"],
        "verdict": {"exact_identity_plan_frozen": True, "registered_look_membership_frozen": True, "diagnostic_subsets_frozen": True, "scene_materialization_authorized": False, "boss_execution_authorized": False, "semantic_api_calls_authorized": False},
    }
    return identity_bytes, plan_bytes, canonical(audit) + b"\n", report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    built = build()
    paths = [ROOT / config["outputs"][key] for key in ("identities", "plan", "audit", "report")]
    for path, content in zip(paths, built, strict=True):
        if args.check:
            if not path.exists() or path.read_bytes() != content:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    print(json.dumps({"status": "PASS", "identities": 950, "api_calls": 0, "scenes_materialized": 0, "check": args.check}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
