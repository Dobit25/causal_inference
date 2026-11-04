"""Read-only replay for acquired benchmark source identities and hashes.

Never executes discovery, constructs stories, scores reference graphs, or calls a model.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import validate_pair_judgment  # noqa: E402

CONFIG = ROOT / "configs/p1_v4_benchmark_source_identity_preflight.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_benchmark_source_identity_preflight_audit.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def canonical_lines(rows: list[dict]) -> bytes:
    return ("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows)).encode("utf-8")


def expected_identities(config: dict) -> tuple[list[dict], dict]:
    arena = config["causalarena"]
    arena_root = ROOT / arena["local_root"]
    split = json.loads((arena_root / "release_split_manifest.json").read_text(encoding="utf-8"))
    with (arena_root / "semantic_node_table.csv").open(encoding="utf-8", newline="") as handle:
        node_rows = list(csv.DictReader(handle))
    grouped: dict[str, list[dict]] = {}
    for row in node_rows:
        grouped.setdefault(row["scm_id"], []).append(row)
    rows: list[dict] = []
    counts = Counter()
    for domain, scenarios in sorted(split["domains"].items()):
        if len(scenarios) != 5:
            raise ValueError("Expected five public semantic scenarios per domain")
        for scene in scenarios:
            rels = [name for name in scene["data_files"]
                    if name.startswith("data/semantic_obs_only/") and name.endswith("__rep000.npz")]
            if len(rels) != 1:
                raise ValueError("Missing or duplicate obs-only rep000 file")
            rel = rels[0]
            scene_id = f"semantic_{domain}_{scene['data_slug']}"
            nodes = grouped.get(scene_id, [])
            if not nodes:
                raise ValueError(f"No node metadata: {scene_id}")
            observed = sum(row["observed"] == "True" for row in nodes)
            path = arena_root / "obs_only_rep000" / Path(rel).name
            if not path.is_file():
                raise ValueError(f"Source file missing: {path}")
            with np.load(path, allow_pickle=False) as bundle:
                keys = set(bundle.files)
                shape = tuple(int(x) for x in bundle["x"].shape)
                node_count = len(bundle["node_ids"])
                n_obs = int(bundle["n_obs"][0])
                n_int = int(bundle["n_int"][0])
            if "g" not in keys or len(shape) != 3 or shape[1] != node_count or node_count != len(nodes):
                raise ValueError(f"Malformed or mismatched source file: {scene_id}")
            if n_obs != shape[0] or n_int != 0:
                raise ValueError(f"Not an obs-only file: {scene_id}")
            rows.append({
                "benchmark": "CausalArena",
                "source_identity": scene_id,
                "domain": domain,
                "source_revision": arena["dataset_revision"],
                "source_relative_path": f"scm/semantic/{rel}",
                "local_path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "observation_rows": n_obs,
                "total_nodes": node_count,
                "observed_nodes": observed,
                "candidate_pairs_if_all_observed": observed * (observed - 1) // 2,
                "answer_graph_in_same_npz": True,
                "execution_status": "BLOCKED_SCOPE_AND_LEAKAGE_ADAPTER",
            })
            counts["arena_bytes"] += path.stat().st_size
    if len(rows) != 50 or len({r["source_identity"] for r in rows}) != 50:
        raise ValueError("Expected 50 unique CausalArena identities")

    chamber = config["causal_chambers"]
    zip_path = ROOT / chamber["local_root"] / "lt_interventions_standard_v1.zip"
    with zipfile.ZipFile(zip_path) as archive:
        data = archive.read(chamber["exact_csv_member"])
        csv_files = [name for name in archive.namelist() if name.endswith(".csv")]
    parsed = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    header = parsed[0]
    numeric_nonconstant = 0
    for column in range(len(header)):
        values = [row[column] for row in parsed[1:]]
        try:
            for value in values:
                float(value)
        except ValueError:
            continue
        numeric_nonconstant += len(set(values)) > 1
    rows.append({
        "benchmark": "Causal_Chambers_light_tunnel",
        "source_identity": "lt_interventions_standard_v1/uniform_reference",
        "source_revision": chamber["repository_commit"],
        "source_zip_path": str(zip_path.relative_to(ROOT)).replace("\\", "/"),
        "source_zip_sha256": sha256_file(zip_path),
        "zip_member": chamber["exact_csv_member"],
        "zip_member_sha256": sha256_bytes(data),
        "observation_rows": len(parsed) - 1,
        "raw_columns": len(header),
        "execution_status": "BLOCKED_PRESPECIFIED_NODE_SCOPE_AND_STORY",
    })
    return rows, {"arena_node_table_scenarios": len(grouped),
                  "arena_node_table_rows": len(node_rows),
                  "arena_downloaded_bytes": counts["arena_bytes"],
                  "arena_observed_nodes_min": min(r["observed_nodes"] for r in rows if r["benchmark"] == "CausalArena"),
                  "arena_observed_nodes_max": max(r["observed_nodes"] for r in rows if r["benchmark"] == "CausalArena"),
                  "arena_within_7_nodes": sum(r["observed_nodes"] <= 7 for r in rows if r["benchmark"] == "CausalArena"),
                  "chamber_zip_csv_members": len(csv_files),
                  "chamber_reference_rows": len(parsed) - 1,
                  "chamber_reference_columns": len(header),
                  "chamber_numeric_nonconstant_columns": numeric_nonconstant}


def inspect(config: dict | None = None) -> dict:
    cfg = config or yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    identities, counts = expected_identities(cfg)
    arena = cfg["causalarena"]
    chamber = cfg["causal_chambers"]
    old = cfg["causalds"]
    old_inventory = [json.loads(line) for line in (ROOT / old["scene_inventory"]).read_text(encoding="utf-8").splitlines() if line]
    old_compatible = [r for r in old_inventory if r["observation_variant"] == "clean"
                      and r["latent_node_count"] == 0 and r["observed_node_count"] <= 7]
    fixture_cfg = old["released_story_fixture"]
    fixture_story = (ROOT / fixture_cfg["path"]).read_text(encoding="utf-8")
    alias_a, alias_b = fixture_cfg["direct_pair"]
    fixture_result = validate_pair_judgment(
        {"pair_id": "source_fixture", "status": "DIRECTED", "cause": alias_a,
         "effect": alias_b, "evidence_sentence_ids": [fixture_cfg["evidence_sentence_id"]]},
        StablePair("source_fixture", alias_a, alias_b, "X000", "X001"), fixture_story)
    checks = {
        "predecessor_hash": sha256_file(ROOT / cfg["predecessor"]["path"]) == cfg["predecessor"]["sha256"],
        "old_causalds_manifest_hash": sha256_file(ROOT / old["release_manifest"]) == old["release_manifest_sha256"],
        "old_causalds_inventory_hash": sha256_file(ROOT / old["scene_inventory"]) == old["scene_inventory_sha256"],
        "old_causalds_all_compatible_exposed": len(old_compatible) == old["released_compatible_and_previously_exposed"]
                                              and all(r["cohort_membership"]["graph"] for r in old_compatible),
        "old_generator_file_hash": sha256_file(ROOT / old["extracted_root"] / old["actual_scene_generation_entrypoint"])
                                   == old["actual_scene_generation_entrypoint_sha256"],
        "old_story_fixture_hash_and_contract_blocker": sha256_file(ROOT / fixture_cfg["path"]) == fixture_cfg["sha256"]
                                                       and fixture_result["validator_status"] == fixture_cfg["p1v4_validator_result"],
        "arena_metadata_hashes": all(sha256_file(ROOT / arena["local_root"] / name) == digest
                                     for name, digest in arena["pinned_files"].items()),
        "arena_exact_50": sum(r["benchmark"] == "CausalArena" for r in identities) == 50,
        "arena_bytes_and_scope": counts["arena_downloaded_bytes"] == arena["downloaded_input_bytes"]
                                 and counts["arena_within_7_nodes"] == 0
                                 and [counts["arena_observed_nodes_min"], counts["arena_observed_nodes_max"]] == arena["observed_node_range"],
        "chamber_file_hashes": all(sha256_file(ROOT / chamber["local_root"] / name) == digest
                                   for name, digest in chamber["pinned_files"].items()),
        "chamber_published_md5": hashlib.md5((ROOT / chamber["local_root"] / "lt_interventions_standard_v1.zip").read_bytes()).hexdigest().upper() == chamber["published_zip_md5"],
        "chamber_reference_identity": counts["chamber_reference_rows"] == chamber["reference_rows"]
                                      and counts["chamber_reference_columns"] == chamber["raw_columns"]
                                      and counts["chamber_numeric_nonconstant_columns"] == chamber["numeric_nonconstant_columns"]
                                      and identities[-1]["zip_member_sha256"] == chamber["exact_csv_member_sha256"],
        "exact_identity_manifest_hash": sha256_bytes(canonical_lines(identities)) == cfg["identity_manifest"]["sha256"],
        "no_live_execution": all(value == 0 for value in cfg["boundaries"].values() if type(value) is int)
                             and cfg["boundaries"]["no_automatic_scope_reduction"] is True
                             and cfg["boundaries"]["no_story_construction_from_reference_graph"] is True,
        "all_execution_gates_closed": cfg["execution_gate"]["no_benchmark_execution_authorized"] is True
                                      and all(value.startswith("BLOCKED") for key, value in cfg["execution_gate"].items()
                                              if key != "no_benchmark_execution_authorized"),
    }
    return {
        "checkpoint": cfg["checkpoint"],
        "status": "PASS_SOURCE_IDENTITY_PREFLIGHT_EXECUTION_BLOCKED" if all(checks.values()) else "AUDIT_FAIL",
        "config_sha256": sha256_file(CONFIG),
        "identity_manifest_sha256": sha256_bytes(canonical_lines(identities)),
        "checks": checks,
        "counts": counts | {"causalds_fresh_identities": 0, "arena_candidate_identities": 50,
                            "chamber_candidate_identities": 1},
        "execution_gate": cfg["execution_gate"],
        "boundaries": cfg["boundaries"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-identities", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if args.emit_identities:
        print(canonical_lines(expected_identities(cfg)[0]).decode("utf-8"), end="")
    else:
        result = inspect(cfg)
        canonical = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if args.check:
            manifest = ROOT / cfg["identity_manifest"]["path"]
            if manifest.read_bytes() != canonical_lines(expected_identities(cfg)[0]) or AUDIT.read_bytes() != canonical:
                raise SystemExit("Frozen source identity replay mismatch")
        print(canonical.decode("utf-8"), end="")
        raise SystemExit(0 if result["status"] == "PASS_SOURCE_IDENTITY_PREFLIGHT_EXECUTION_BLOCKED" else 1)
