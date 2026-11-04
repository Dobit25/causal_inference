"""Offline identity/protocol freeze; never executes discovery or reads reference graphs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.causalarena_observational_adapter import observational_view  # noqa: E402

CONFIG = ROOT / "configs/p1_v4_causalarena_statistical_benchmark_protocol.yaml"
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_statistical_benchmark_protocol_audit.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def json_bytes(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def jsonl_bytes(rows: list[dict]) -> bytes:
    return b"".join((json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8") for row in rows)


def build() -> tuple[list[dict], dict]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    source = cfg["source"]
    checks: dict[str, bool] = {}
    checks["parent_hash"] = digest(ROOT / cfg["parent_checkpoint"]["path"]) == cfg["parent_checkpoint"]["sha256"]
    checks["split_hash"] = digest(ROOT / source["split_manifest"]) == source["split_manifest_sha256"]
    checks["node_table_hash"] = digest(ROOT / source["node_table"]) == source["node_table_sha256"]
    checks["rep000_manifest_hash"] = digest(ROOT / source["existing_rep000_manifest"]) == source["existing_rep000_manifest_sha256"]
    if not all(checks.values()):
        raise ValueError(f"Frozen predecessor/source hash mismatch: {checks}")
    split = json.loads((ROOT / source["split_manifest"]).read_text(encoding="utf-8"))
    prior = [json.loads(line) for line in (ROOT / source["existing_rep000_manifest"]).read_text(encoding="utf-8").splitlines() if line]
    pinned = {row["source_identity"]: row for row in prior if row["benchmark"] == "CausalArena"}
    rows: list[dict] = []
    counts = Counter()
    observed_sizes: list[int] = []
    for domain, scenarios in sorted(split["domains"].items()):
        if len(scenarios) != 5:
            raise ValueError("Expected five scenarios per domain")
        for scene in scenarios:
            scm_id = f"semantic_{domain}_{scene['data_slug']}"
            old = pinned.get(scm_id)
            if old is None or old["domain"] != domain or old["source_revision"] != source["revision"]:
                raise ValueError(f"Previously frozen scenario identity missing: {scm_id}")
            paths = sorted(path for path in scene["data_files"] if path.startswith("data/semantic_obs_only/") and path.endswith(".npz"))
            if len(paths) != 5:
                raise ValueError(f"Expected five obs-only repeats: {scm_id}")
            for rep, path in enumerate(paths):
                if not path.endswith(f"__rep{rep:03d}.npz") or ".." in Path(path).parts:
                    raise ValueError(f"Unexpected repeat/path: {path}")
                local = ROOT / "data/raw/benchmark_portfolio/causalarena/obs_only_rep000" / Path(path).name
                known_hash = old["sha256"] if rep == 0 else None
                observed_count = old["observed_nodes"]
                if rep == 0:
                    if old["source_relative_path"] != f"scm/semantic/{path}" or digest(local) != known_hash:
                        raise ValueError(f"Previously pinned rep000 changed: {scm_id}")
                    try:
                        data, node_ids = observational_view(local, ROOT / source["node_table"], scm_id)
                    except ValueError as exc:
                        raise ValueError(f"Observation adapter failed for {scm_id}: {exc}") from exc
                    if data.shape != (1000, observed_count) or len(node_ids) != observed_count:
                        raise ValueError(f"Observed-node projection mismatch: {scm_id}")
                    counts["rep000_adapter_pass"] += 1
                    observed_sizes.append(observed_count)
                rows.append({
                    "scm_id": scm_id,
                    "domain": domain,
                    "regime": "semantic_obs_only",
                    "repeat": rep,
                    "source_revision": source["revision"],
                    "source_relative_path": f"scm/semantic/{path}",
                    "sha256": known_hash,
                    "source_status": "LOCAL_HASH_VERIFIED" if rep == 0 else "PINNED_REVISION_AWAITING_BYTES_AND_HASH",
                    "observed_nodes": observed_count,
                    "candidate_pairs": observed_count * (observed_count - 1) // 2,
                    "observation_rows": 1000,
                })
                counts["identities"] += 1
    checks["exact_250"] = len(rows) == 250 and len({(r["scm_id"], r["repeat"]) for r in rows}) == 250
    checks["fifty_scenarios"] = len({r["scm_id"] for r in rows}) == 50 and len(pinned) == 50
    checks["five_repeats_each"] = all(sum(r["scm_id"] == sid for r in rows) == 5 for sid in pinned)
    checks["rep000_all_conform"] = counts["rep000_adapter_pass"] == 50
    checks["scope_10_to_25"] = min(observed_sizes) == 10 and max(observed_sizes) == 25
    checks["no_execution_authorized"] = cfg["execution_gates"]["statistical_smoke_authorized"] is False and all(
        cfg["execution_gates"][key] == 0 for key in ("statistical_fits", "semantic_api_calls", "p1v4_holdout_access"))
    checks["missing_200_explicit"] = sum(r["sha256"] is None for r in rows) == 200 and cfg["execution_gates"]["all_250_file_hashes_verified"] is False
    if not all(checks.values()):
        raise ValueError(f"Protocol audit failed: {checks}")
    audit = {
        "checkpoint": cfg["checkpoint"],
        "status": "PASS_PROTOCOL_FREEZE_EXECUTION_BLOCKED",
        "config_sha256": digest(CONFIG),
        "adapter_sha256": digest(ROOT / cfg["input_adapter"]),
        "identity_manifest_sha256": hashlib.sha256(jsonl_bytes(rows)).hexdigest().upper(),
        "checks": checks,
        "counts": {"scenarios": 50, "identities": 250, "verified_rep000": 50, "pending_reps": 200,
                   "min_observed_nodes": min(observed_sizes), "max_observed_nodes": max(observed_sizes),
                   "min_candidate_pairs": min(r["candidate_pairs"] for r in rows),
                   "max_candidate_pairs": max(r["candidate_pairs"] for r in rows)},
        "execution_gate": cfg["execution_gates"],
        "reference_graphs_read": 0,
        "statistical_fits": 0,
        "semantic_api_calls": 0,
        "p1v4_holdout_access": 0,
    }
    return rows, audit


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows, audit = build()
    manifest = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["identity_manifest"]
    if args.freeze:
        if manifest.exists() or AUDIT.exists():
            raise SystemExit("Frozen artifacts already exist; use --check, never overwrite")
        manifest.write_bytes(jsonl_bytes(rows))
        AUDIT.write_bytes(json_bytes(audit))
    else:
        if manifest.read_bytes() != jsonl_bytes(rows) or AUDIT.read_bytes() != json_bytes(audit):
            raise SystemExit("Byte-for-byte protocol replay mismatch")
    print(json.dumps(audit, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
