"""Select and hash-pin a 12-file CausalArena expansion tranche without fits or reference reads."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402


CONFIG = ROOT / "configs/p1_v4_causalarena_expanded_tranche12_offline_freeze.yaml"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def file_sha(path: Path) -> str:
    return sha(path.read_bytes())


def canonical(obj: dict) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def source_path(row: dict) -> Path:
    folder = "obs_only_rep000" if row["repeat"] == 0 else "obs_only_repeats_001_004"
    return ROOT / "data/raw/benchmark_portfolio/causalarena" / folder / Path(row["source_relative_path"]).name


def build() -> tuple[bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "DESIGN_ONLY_NO_LIVE_AUTHORIZATION" or any(cfg["boundary"].values()):
        raise ValueError("Tranche freeze cannot grant live, API or reference access")
    for name in ("source_manifest", "predecessor_smoke_audit", "matched_baseline_parent", "input_adapter"):
        pin = cfg[name]
        if file_sha(ROOT / pin["path"]) != pin["sha256"]:
            raise ValueError(f"Pinned dependency changed: {name}")
    baseline = yaml.safe_load((ROOT / cfg["matched_baseline_parent"]["path"]).read_text(encoding="utf-8"))
    if (baseline["study_slice"]["exact_identity_manifest_sha256"] != cfg["source_manifest"]["sha256"]
            or baseline["execution"]["baseline_fits_authorized"]
            or baseline["execution"]["reference_graph_reads_authorized"]):
        raise ValueError("Matched baseline parent contract drift")
    source_rows = [json.loads(line) for line in
                   (ROOT / cfg["source_manifest"]["path"]).read_text(encoding="utf-8").splitlines() if line]
    if len(source_rows) != 250 or len({(row["scm_id"], row["repeat"]) for row in source_rows}) != 250:
        raise ValueError("Exact source universe is not 250 unique files")
    smoke = json.loads((ROOT / cfg["predecessor_smoke_audit"]["path"]).read_text(encoding="utf-8"))
    if smoke["status"] != "PASS_STATISTICAL_ONLY_SMOKE" or smoke["planned_jobs"] != 618:
        raise ValueError("Three-file smoke audit did not pass")
    smoke_scenarios = {row["source_identity"].rsplit("__rep", 1)[0] for row in smoke["ensemble_masks"]}
    if len(smoke_scenarios) != 3:
        raise ValueError("Prior smoke scenario identity mismatch")
    rep_zero = {row["scm_id"]: row for row in source_rows if row["repeat"] == 0}
    if len(rep_zero) != 50:
        raise ValueError("Expected 50 distinct scenario prototypes")
    selection = cfg["selection"]
    if (selection["distinct_scenarios"] != 12 or selection["per_node_bin"] != 3
            or selection["repeat_assignment_in_selection_order"] != [1, 2, 3, 4] * 3
            or not selection["exclude_predecessor_smoke_scenarios"]):
        raise ValueError("Unregistered selection rule")
    chosen = []
    domains: set[str] = set()
    for node_bin in selection["node_bins"]:
        candidates = [row for row in rep_zero.values()
                      if row["scm_id"] not in smoke_scenarios
                      and node_bin["minimum"] <= row["exported_nodes"] <= node_bin["maximum"]]
        for _ in range(selection["per_node_bin"]):
            unused = [row for row in candidates if row["domain"] not in domains]
            pool = unused or candidates
            if not pool:
                raise ValueError(f"Insufficient candidates in node bin {node_bin['label']}")
            row = min(pool, key=lambda item: (
                sha(f"{selection['salt']}|{item['scm_id']}".encode("utf-8")), item["scm_id"]))
            chosen.append((row, node_bin["label"]))
            domains.add(row["domain"])
            candidates.remove(row)
    lookup = {(row["scm_id"], row["repeat"]): row for row in source_rows}
    selected = []
    for index, (prototype, bin_label) in enumerate(chosen):
        repeat = selection["repeat_assignment_in_selection_order"][index]
        row = lookup[(prototype["scm_id"], repeat)]
        path = source_path(row)
        if not path.is_file() or file_sha(path) != row["source_sha256"] or path.stat().st_size != row["source_bytes"]:
            raise ValueError(f"Pinned source missing or changed: {row['source_relative_path']}")
        table, node_ids = exported_observation_view(path)
        if (table.shape != (1000, row["exported_nodes"])
                or sha(table.tobytes(order="C")) != row["projected_data_sha256"]
                or sha("\n".join(node_ids).encode("utf-8")) != row["observed_node_order_sha256"]
                or np.any(np.std(table, axis=0) <= 0)):
            raise ValueError(f"Observation projection/hash/column check failed: {row['scm_id']}")
        selected.append({"tranche_index": index, "source_identity": f"{row['scm_id']}__rep{repeat:03d}",
                         "scm_id": row["scm_id"], "repeat": repeat, "domain": row["domain"],
                         "node_bin": bin_label, "exported_nodes": row["exported_nodes"],
                         "candidate_pairs": row["candidate_pairs"],
                         "source_relative_path": row["source_relative_path"],
                         "local_source_path": path.relative_to(ROOT).as_posix(),
                         "source_bytes": row["source_bytes"], "source_sha256": row["source_sha256"],
                         "projected_data_sha256": row["projected_data_sha256"],
                         "observed_node_order_sha256": row["observed_node_order_sha256"]})
    if (len(selected) != 12 or len({row["scm_id"] for row in selected}) != 12
            or Counter(row["repeat"] for row in selected) != Counter({1: 3, 2: 3, 3: 3, 4: 3})
            or any(row["scm_id"] in smoke_scenarios for row in selected)):
        raise ValueError("Tranche stratification/overlap check failed")
    manifest_bytes = b"".join(canonical(row) for row in selected)
    worker_seconds = sum(row["wall_seconds"]["sum"] for row in smoke["by_scene"].values())
    smoke_runtime = ROOT / "results/raw/p1_v4_causalarena_statistical_smoke_dispatch"
    smoke_bytes = sum(path.stat().st_size for path in smoke_runtime.rglob("*.json"))
    if smoke_bytes <= 0:
        raise ValueError("Smoke artifacts unavailable for disk projection")
    estimated_worker_seconds = worker_seconds / 3 * 12
    projection = {"measured_three_file_worker_seconds": worker_seconds,
                  "planning_12_file_worker_seconds": round(estimated_worker_seconds, 1),
                  "planning_12_file_worker_hours": round(estimated_worker_seconds / 3600, 3),
                  "measured_three_file_artifact_bytes": smoke_bytes,
                  "planning_12_file_artifact_bytes": round(smoke_bytes / 3 * 12),
                  "planning_only_not_a_runtime_or_disk_guarantee": True}
    audit = {"schema_version": "fourgraph.p1_v4_causalarena_expanded_tranche12_offline_audit.v1",
             "checkpoint": cfg["checkpoint"], "status": "PASS_DESIGN_FREEZE_EXECUTION_NOT_AUTHORIZED",
             "config_sha256": file_sha(CONFIG), "selected_manifest_sha256": sha(manifest_bytes),
             "selected_count": 12, "distinct_scenarios": 12, "distinct_domains": len(domains),
             "node_bin_counts": dict(sorted(Counter(row["node_bin"] for row in selected).items())),
             "repeat_counts": {str(key): value for key, value in sorted(Counter(row["repeat"] for row in selected).items())},
             "overlap_with_prior_smoke_scenarios": 0,
             "planned_statistical_fits": cfg["statistical_scope"]["planned_fits"],
             "planning_projection": projection,
             "execution_runner_replicates_001_004_ready": False,
             "baseline_environment_hashes_verified": False,
             "live_authorization": False, "actual_statistical_fits": 0,
             "baseline_fits": 0, "reference_graph_reads": 0, "semantic_api_calls": 0,
             "p1v4_validation_oracle_access": 0, "p1v4_holdout_access": 0}
    if cfg["statistical_scope"]["planned_fits"] != len(selected) * cfg["statistical_scope"]["fits_per_file"]:
        raise ValueError("Declared statistical workload does not equal exact selection")
    return manifest_bytes, canonical(audit)


def main() -> None:
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--freeze", action="store_true")
    modes.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    manifest_bytes, audit_bytes = build()
    manifest_path = ROOT / cfg["outputs"]["selected_manifest"]
    audit_path = ROOT / cfg["outputs"]["audit"]
    if args.freeze:
        if manifest_path.exists() or audit_path.exists():
            raise SystemExit("Tranche freeze artifacts already exist; use --check")
        manifest_path.write_bytes(manifest_bytes)
        audit_path.write_bytes(audit_bytes)
    elif manifest_path.read_bytes() != manifest_bytes or audit_path.read_bytes() != audit_bytes:
        raise SystemExit("Tranche exact manifest/audit byte replay failed")
    result = json.loads(audit_bytes)
    print(json.dumps({"status": result["status"], "files": result["selected_count"],
                      "domains": result["distinct_domains"], "fits": result["planned_statistical_fits"],
                      "manifest_sha256": result["selected_manifest_sha256"]}))


if __name__ == "__main__":
    main()
