"""Read-only replay of the benchmark portfolio feasibility checkpoint.

This script does not fetch datasets, generate scenes, run discovery, or call a provider.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_benchmark_portfolio_feasibility.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_benchmark_portfolio_feasibility_audit.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def inspect() -> dict:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    anchors = cfg["p1v4_contract"]
    old = cfg["benchmarks"]["CausalDS_fresh"]
    inventory_path = ROOT / old["old_inventory"]
    records = [json.loads(line) for line in inventory_path.read_text(encoding="utf-8").splitlines() if line]
    ids = [record["scene_id"] for record in records]
    compatible = [record for record in records if record["observation_variant"] == "clean"
                  and record["latent_node_count"] == 0
                  and record["observed_node_count"] <= anchors["max_tested_nodes"]]
    previous = [record for record in compatible if record["cohort_membership"]["graph"]]
    fresh = [record for record in compatible if not record["cohort_membership"]["graph"]]

    checks = {
        "p1v4_anchor_hashes": all(sha256(ROOT / anchors[key]) == anchors[key + "_sha256"]
                                    for key in ("policy", "prompt", "schema", "validator")),
        "old_source_manifest_hash": sha256(ROOT / old["local_source_manifest"]) == old["local_source_manifest_sha256"],
        "old_inventory_hash": sha256(inventory_path) == old["old_inventory_sha256"],
        "old_archive_hash": sha256(ROOT / old["archived_source_zip"]) == old["archived_source_zip_sha256"],
        "old_inventory_unique_100": len(records) == 100 and len(set(ids)) == 100,
        "old_compatible_count": len(compatible) == old["released_compatible_count"],
        "old_compatible_all_exposed": len(previous) == old["previously_used_p0_graph_count"]
                                      and len(fresh) == old["fresh_compatible_released_count"] == 0,
        "causalds_new_ids_not_registered": old["new_scene_ids_and_seeds"] == "NOT_REGISTERED",
        "causalarena_not_pretend_pinned": cfg["benchmarks"]["CausalArena"]["remote_revision"] == "NOT_PINNED"
                                         and cfg["benchmarks"]["CausalArena"]["exact_scene_ids"] == "NOT_REGISTERED",
        "chambers_not_pretend_pinned": cfg["benchmarks"]["Causal_Chambers_light_tunnel"]["remote_revision"] == "NOT_PINNED"
                                         and cfg["benchmarks"]["Causal_Chambers_light_tunnel"]["exact_experiment_ids"] == "NOT_REGISTERED",
        "all_execution_blocked": all(item["verdict"].startswith("BLOCKED_") for item in cfg["benchmarks"].values())
                                 and cfg["execution_gate"]["full_pipeline_ready_count"] == 0
                                 and cfg["execution_gate"]["statistical_only_ready_count"] == 0,
        "holdout_and_validation_unchanged": cfg["scope"]["existing_p1v4_holdout"] == "sealed_unchanged"
                                             and cfg["scope"]["existing_p1v4_validation"] == "descriptive_look160_unchanged",
    }
    return {
        "checkpoint": cfg["checkpoint"],
        "status": "PASS_FEASIBILITY_CLASSIFICATION_EXECUTION_BLOCKED" if all(checks.values()) else "AUDIT_FAIL",
        "config_sha256": sha256(CONFIG),
        "checks": checks,
        "causalds_release": {
            "inventory_scene_count": len(records),
            "compatible_released_scene_count": len(compatible),
            "already_used_compatible_scene_count": len(previous),
            "fresh_compatible_released_scene_count": len(fresh),
            "fresh_generator_scene_ids_registered": 0,
        },
        "benchmark_verdicts": {name: item["verdict"] for name, item in cfg["benchmarks"].items()},
        "boundary": {
            "new_scene_generation": 0,
            "dataset_downloads": 0,
            "benchmark_statistical_fits": 0,
            "benchmark_semantic_api_calls": 0,
            "p1v4_validation_changes": 0,
            "p1v4_holdout_access": 0,
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Compare with frozen audit byte-for-byte")
    args = parser.parse_args()
    result = inspect()
    canonical = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.check and AUDIT.read_bytes() != canonical.encode("utf-8"):
        raise SystemExit("Frozen audit replay mismatch")
    print(canonical, end="")
    raise SystemExit(0 if result["status"] == "PASS_FEASIBILITY_CLASSIFICATION_EXECUTION_BLOCKED" else 1)
