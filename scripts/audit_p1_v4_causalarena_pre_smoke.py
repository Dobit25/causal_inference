"""Offline replay of all 250 sources and pre-smoke blockers; no scoring/fits."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402
from fourgraph.causalarena_cpdag_conversion import seeded_consistent_extension  # noqa: E402
from fourgraph.causalarena_cpdag_validator import validate_large_cpdag  # noqa: E402
from fourgraph.partial_graph import PartialGraph, validate_cpdag  # noqa: E402

CONFIG = ROOT / "configs/p1_v4_causalarena_pre_smoke_readiness_amendment.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_pre_smoke_readiness_audit.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for part in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest().upper()


def lines(rows: list[dict]) -> bytes:
    return b"".join((json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in rows)


def pretty(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def build() -> tuple[list[dict], dict]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for key in ("parent_protocol", "parent_identity_manifest", "remaining_source_hashes"):
        item = cfg[key]
        if sha(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"Pinned hash mismatch: {key}")
    identities = [json.loads(s) for s in (ROOT / cfg["parent_identity_manifest"]["path"]).read_text(encoding="utf-8").splitlines() if s]
    newly = [json.loads(s) for s in (ROOT / cfg["remaining_source_hashes"]["path"]).read_text(encoding="utf-8").splitlines() if s]
    hashes = {(r["scm_id"], r["repeat"]): r for r in newly}
    if len(identities) != 250 or len(newly) != 200 or len(hashes) != 200:
        raise ValueError("Exact 50×5 source cardinality failed")
    rows = []
    node_orders: dict[str, tuple[str, ...]] = {}
    for row in identities:
        key = (row["scm_id"], row["repeat"])
        if row["repeat"] == 0:
            path = ROOT / "data/raw/benchmark_portfolio/causalarena/obs_only_rep000" / Path(row["source_relative_path"]).name
            expected = row["sha256"]
        else:
            entry = hashes.get(key)
            if not entry or entry["source_relative_path"] != row["source_relative_path"]:
                raise ValueError(f"Missing/mismatched frozen repeat: {key}")
            path = ROOT / entry["local_path"]
            expected = entry["sha256"]
        if sha(path) != expected:
            raise ValueError(f"Source bytes changed: {key}")
        data, node_ids = exported_observation_view(path)
        if data.shape != (1000, len(node_ids)) or not 17 <= data.shape[1] <= 25:
            raise ValueError(f"Invalid projected input: {key}")
        previous = node_orders.setdefault(row["scm_id"], node_ids)
        if previous != node_ids:
            raise ValueError(f"Node ordering differs across repeats: {row['scm_id']}")
        rows.append({"scm_id": row["scm_id"], "domain": row["domain"], "repeat": row["repeat"],
                     "source_relative_path": row["source_relative_path"], "source_sha256": expected,
                     "source_bytes": path.stat().st_size, "exported_nodes": len(node_ids),
                     "observed_node_order_sha256": hashlib.sha256("\n".join(node_ids).encode()).hexdigest().upper(),
                     "projected_data_sha256": hashlib.sha256(data.tobytes(order="C")).hexdigest().upper(),
                     "candidate_pairs": len(node_ids) * (len(node_ids) - 1) // 2})
    if len(node_orders) != 50 or any(sum(r["scm_id"] == sid for r in rows) != 5 for sid in node_orders):
        raise ValueError("50 scenario × 5 repeat nesting failed")
    empty_25 = PartialGraph.build([f"N{i:03d}" for i in range(25)])
    try:
        validate_cpdag(empty_25)
    except ValueError as exc:
        validator_failure = str(exc)
    else:
        validator_failure = "NONE"
    chain_25 = PartialGraph.build([f"N{i:03d}" for i in range(25)],
                                  undirected=[(f"N{i:03d}", f"N{i+1:03d}") for i in range(24)])
    sample_identity = identities[0]
    dag, arbitrary, seed = seeded_consistent_extension(
        chain_25, sample_identity["source_revision"], sample_identity["source_relative_path"])
    if len(dag.directed) != 24 or len(arbitrary) != 24 or dag.skeleton != chain_25.skeleton:
        raise ValueError("25-node scoring-only conversion fixture failed")
    if validator_failure != "Exact CPDAG conversion limited to 8 nodes":
        raise ValueError("Expected current production CPDAG validator cap was not observed")
    jar = ROOT / "data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar"
    jvm = Path("D:/Coding/Anaconda/envs/cau/Library/lib/jvm/bin/server/jvm.dll")
    validated_extension = validate_large_cpdag(chain_25, jar, jvm)
    if validated_extension.skeleton != chain_25.skeleton:
        raise ValueError("Pinned Tetrad 25-node validator did not preserve skeleton")
    checks = {
        "all_250_source_hashes_verified": True,
        "all_250_exported_table_projections_pass": len(rows) == 250,
        "five_repeats_share_node_order": len(node_orders) == 50,
        "conversion_fixture_25_nodes_pass": len(arbitrary) == 24,
        "current_cpdag_validator_25_nodes_blocked": validator_failure == "Exact CPDAG conversion limited to 8 nodes",
        "new_tetrad_cpdag_validator_25_nodes_pass": validated_extension.skeleton == chain_25.skeleton,
        "official_wrapper_target_unverified": cfg["input_policy"]["official_wrapper_projection"] == "NOT_PUBLICLY_VERIFIED",
        "no_fits_or_api_or_holdout": all(cfg["execution_gate"][k] == 0 for k in ("statistical_fits", "semantic_api_calls", "p1v4_holdout_access")),
        "smoke_still_locked": cfg["execution_gate"]["statistical_smoke_authorized"] is False,
    }
    if not all(checks.values()):
        raise ValueError(f"Pre-smoke audit failed: {checks}")
    manifest_data = lines(rows)
    audit = {"checkpoint": cfg["checkpoint"], "status": "PASS_SOURCE_AND_CONVERSION_FREEZE_SMOKE_BLOCKED",
             "config_sha256": sha(CONFIG),
             "verified_250_manifest_sha256": hashlib.sha256(manifest_data).hexdigest().upper(),
             "remaining_200_manifest_sha256": cfg["remaining_source_hashes"]["sha256"],
             "conversion_implementation_sha256": sha(ROOT / cfg["output_conversion"]["implementation"]),
             "input_adapter_sha256": sha(ROOT / cfg["input_policy"]["adapter"]),
             "large_validator_sha256": sha(ROOT / cfg["resource_scope"]["new_large_cpdag_validator"]),
             "counts": {"scenarios": 50, "source_files": 250, "newly_acquired_files": 200,
                        "total_source_bytes": sum(row["source_bytes"] for row in rows),
                        "min_exported_nodes": min(row["exported_nodes"] for row in rows),
                        "max_exported_nodes": max(row["exported_nodes"] for row in rows),
                        "max_pairs": max(row["candidate_pairs"] for row in rows),
                        "expected_full_statistical_fits": cfg["resource_scope"]["expected_fits_for_250_inputs"]},
             "25_node_conversion_fixture_seed": seed,
             "25_node_current_validator_result": validator_failure,
             "checks": checks,
             "official_score_equivalence": "NOT_VERIFIED",
             "statistical_fits": 0, "semantic_api_calls": 0, "reference_graphs_decoded": 0,
             "p1v4_holdout_access": 0, "smoke_authorized": False}
    return rows, audit


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows, audit = build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    manifest = ROOT / cfg["verified_250_manifest"]
    if args.freeze:
        if manifest.exists() or AUDIT.exists():
            raise SystemExit("Frozen output exists; do not overwrite")
        manifest.write_bytes(lines(rows))
        AUDIT.write_bytes(pretty(audit))
    else:
        if manifest.read_bytes() != lines(rows) or AUDIT.read_bytes() != pretty(audit):
            raise SystemExit("Byte-for-byte pre-smoke replay mismatch")
    print(json.dumps(audit, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
