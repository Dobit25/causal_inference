from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from adapters.common import canonical_json, sha256_file  # noqa: E402
from adapters.tetrad_adapter import TetradAdapter  # noqa: E402
from fourgraph.bootstrap_boss import iter_bootstrap_indices, standardize_bootstrap_sample  # noqa: E402
from fourgraph.causalds_scd import SceneData  # noqa: E402
from fourgraph.p1_generation import standardize  # noqa: E402

DEFAULT_CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_statistical_execution.yaml"


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest().upper()


def load_cfg(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def identities(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [json.loads(x) for x in (ROOT / cfg["cohort"]["identity_path"]).read_text(encoding="utf-8").splitlines() if x]
    rows = [r for r in rows if r.get("role") == cfg["cohort"]["role"] and int(r.get("sequence_index", -1)) < int(cfg["cohort"]["sequence_index_lt"])]
    rows.sort(key=lambda r: int(r["sequence_index"]))
    if len(rows) != int(cfg["cohort"]["exact_scene_count"]):
        raise RuntimeError("exact calibration cohort drift")
    if any(not r["study_id"].startswith("P1V3SC") for r in rows):
        raise RuntimeError("forbidden scene namespace")
    return rows


def job_list(cfg: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cfg_hash = digest(cfg)
    jobs = []
    for row in rows:
        for algorithm, reps in (("Single-BOSS", 1), ("Bootstrap-BOSS", 200)):
            for repetition in range(reps):
                item = {
                    "scene_id": row["study_id"],
                    "contract_scene_id": row["contract_scene_id"],
                    "algorithm": algorithm,
                    "repetition": repetition,
                    "config_hash": cfg_hash,
                    "identity_sha256": row["identity_sha256"],
                }
                item["run_id"] = digest(item)
                jobs.append(item)
    if len(jobs) != int(cfg["statistical_parent"]["total_fits"]):
        raise RuntimeError("fit count drift")
    return jobs


def load_cache(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    out = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        key = row["run_id"]
        if key in out:
            raise RuntimeError(f"duplicate cache key at line {line_no}: {key}")
        out[key] = row
    return out


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(canonical_json(row) + b"\n")
        handle.flush()


def execute(cfg: dict[str, Any], jobs: list[dict[str, Any]]) -> dict[str, Any]:
    root = ROOT / cfg["cohort"]["scene_root"]
    raw_path = ROOT / cfg["execution"]["raw_jsonl"]
    normalized_path = ROOT / cfg["execution"]["normalized_jsonl"]
    error_path = ROOT / cfg["execution"]["error_jsonl"]
    raw_cache = load_cache(raw_path)
    normalized_cache = load_cache(normalized_path)
    if set(raw_cache) != set(normalized_cache):
        raise RuntimeError("raw/normalized cache sets differ")
    jar_path = ROOT / cfg["environment"]["tetrad_jar"]
    tetrad = TetradAdapter(jar_path, cfg["environment"]["tetrad_jar_sha256"])
    by_scene = {r["study_id"]: r for r in identities(cfg)}
    stats = {"planned": len(jobs), "already_cached": len(raw_cache), "executed": 0, "errors": 0}
    params = {"penalty_discount": 1.0, "truncation_limit": 3}
    for job in jobs:
        if job["run_id"] in raw_cache:
            continue
        row = by_scene[job["scene_id"]]
        scene_dir = root / row["study_id"]
        obs_path = scene_dir / "observations.npy"
        metadata_path = scene_dir / "metadata.json"
        if not obs_path.is_file() or not metadata_path.is_file():
            raise RuntimeError(f"missing materialized scene: {row['study_id']}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        input_hash = sha256_file(obs_path)
        if metadata.get("observation_sha256") != input_hash:
            raise RuntimeError(f"observation hash drift: {row['study_id']}")
        values = np.load(obs_path, allow_pickle=False)
        started = time.perf_counter()
        try:
            if job["algorithm"] == "Bootstrap-BOSS":
                repetition, indices = next(item for item in iter_bootstrap_indices(job["contract_scene_id"], row_count=2000, sample_size=2000, repetitions=200) if item[0] == job["repetition"])
                fit_values = standardize_bootstrap_sample(values, indices)
                indices_hash = hashlib.sha256(indices.tobytes()).hexdigest().upper()
            else:
                fit_values = standardize(values)
                indices_hash = None
            scene_data = SceneData(job["contract_scene_id"], tuple(metadata["nodes"]), tuple(False for _ in metadata["nodes"]), fit_values)
            graph, adapter_seconds = tetrad.run(scene_data, "BOSS", params)
            raw = {"schema_version": "fourgraph.p1_v3_nano_calibration_statistical_fit.v1", "run_id": job["run_id"], "job": job, "input_sha256": input_hash, "bootstrap_indices_sha256": indices_hash, "adapter_seconds": adapter_seconds, "graph": graph}
            raw_bytes = canonical_json(raw)
            normalized = {"schema_version": "fourgraph.p1_v3_nano_calibration_statistical_normalized.v1", "run_id": job["run_id"], "scene_id": job["scene_id"], "algorithm": job["algorithm"], "repetition": job["repetition"], "input_sha256": input_hash, "raw_output_sha256": hashlib.sha256(raw_bytes).hexdigest().upper(), "graph": graph, "runtime_seconds": time.perf_counter() - started}
            append_jsonl(raw_path, raw)
            append_jsonl(normalized_path, normalized)
            raw_cache[job["run_id"]] = raw
            normalized_cache[job["run_id"]] = normalized
            stats["executed"] += 1
        except Exception as exc:
            append_jsonl(error_path, {"run_id": job["run_id"], "scene_id": job["scene_id"], "algorithm": job["algorithm"], "repetition": job["repetition"], "error_type": type(exc).__name__, "error": str(exc), "runtime_seconds": time.perf_counter() - started})
            stats["errors"] += 1
    stats["completed"] = len(raw_cache)
    return stats


def audit(cfg: dict[str, Any], jobs: list[dict[str, Any]]) -> dict[str, Any]:
    raw = load_cache(ROOT / cfg["execution"]["raw_jsonl"])
    normalized = load_cache(ROOT / cfg["execution"]["normalized_jsonl"])
    errors_path = ROOT / cfg["execution"]["error_jsonl"]
    errors = [json.loads(line) for line in errors_path.read_text(encoding="utf-8").splitlines() if line] if errors_path.exists() else []
    expected = {j["run_id"] for j in jobs}
    return {"schema_version": "fourgraph.p1_v3_nano_calibration_statistical_execution_audit.v1", "status": "PASS_STATISTICAL_PARENT_COMPLETE" if expected == set(raw) == set(normalized) and not errors else "INCOMPLETE_OR_FAILED", "planned": len(jobs), "raw_records": len(raw), "normalized_records": len(normalized), "errors": len(errors), "oracle_access": False, "validation_access": False, "holdout_access": False, "semantic_api_calls": 0, "next_action": "provider_preflight_then_stop_before_semantic_api"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    cfg = load_cfg(args.config)
    rows = identities(cfg)
    jobs = job_list(cfg, rows)
    if args.execute:
        print(json.dumps(execute(cfg, jobs), indent=2))
    result = audit(cfg, jobs) if args.audit else {"status": "PASS_PLAN", "planned": len(jobs)}
    if args.audit:
        path = ROOT / cfg["execution"]["audit"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical_json(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
