"""Frozen CausalArena statistical-only smoke; dry-run first, live separately authorized.

No reference DAG or mechanism text is opened here. The three source inputs are
selected by a frozen node-count rule before seeing any benchmark score.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from causalarena_smoke_resources import run_guarded  # noqa: E402
from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402
from fourgraph.p1_v4_adaptive_ensemble import decide_valid_method_ensemble  # noqa: E402


CONFIG = ROOT / "configs/p1_v4_causalarena_statistical_smoke_dispatch_amendment.yaml"
METHODS = ("Single-BOSS", "Bootstrap-BOSS", "PC", "MMPC", "FGES",
           "Constrained-BOSS", "Constrained-FGES")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def file_sha(path: Path) -> str:
    return sha(path.read_bytes())


def canonical(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_once(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"Frozen artifact drift: {path}")
        return
    with path.open("xb") as handle:
        handle.write(data)


def source_path(row: dict) -> Path:
    return ROOT / "data/raw/benchmark_portfolio/causalarena/obs_only_rep000" / Path(row["source_relative_path"]).name


def load_config(path: Path) -> dict:
    amendment = yaml.safe_load(path.read_text(encoding="utf-8"))
    if amendment.get("schema_version") != "fourgraph.p1_v4_causalarena_statistical_smoke_dispatch_amendment.v1":
        raise ValueError("Unknown statistical smoke amendment")
    base = amendment["base_config"]
    if file_sha(ROOT / base["path"]) != base["sha256"]:
        raise ValueError("Frozen predecessor smoke config changed")
    cfg = yaml.safe_load((ROOT / base["path"]).read_text(encoding="utf-8"))
    cfg["checkpoint"] = amendment["checkpoint"]
    cfg["status"] = amendment["status"]
    cfg["outputs"] = amendment["outputs"]
    cfg["dispatch_amendment"] = amendment
    return cfg


def verify_predecessor(cfg: dict) -> dict:
    amendment = cfg["dispatch_amendment"]
    for pin in ("predecessor_plan", "predecessor_incident_audit"):
        if file_sha(ROOT / amendment[pin]["path"]) != amendment[pin]["sha256"]:
            raise ValueError(f"Frozen {pin} changed")
    previous = json.loads((ROOT / amendment["predecessor_plan"]["path"]).read_text(encoding="utf-8"))
    incident = json.loads((ROOT / amendment["predecessor_incident_audit"]["path"]).read_text(encoding="utf-8"))
    replacement = amendment["exact_replacement"]
    if (previous["planned_jobs"] != 618 or incident["failed_run_id"] != replacement["predecessor_run_id"]
            or incident["actual_attempts"] != replacement["predecessor_attempts"]
            or incident["actual_successful_fits"] != replacement["predecessor_successful_fits"]
            or incident["remaining_unattempted_fits"] != replacement["remaining_unattempted"]
            or incident["classification"] != "DETERMINISTIC_IMPLEMENTATION_DEFECT"
            or amendment["dispatch_change"] != {"registered_method": "Single-BOSS",
                                              "backend_method": "BOSS",
                                              "no_other_method_or_parameter_changes": True}):
        raise ValueError("Predecessor incident or dispatch amendment differs from frozen scope")
    prior_jobs = [job for job in previous["jobs"] if job["run_id"] == replacement["predecessor_run_id"]]
    if len(prior_jobs) != 1 or prior_jobs[0]["algorithm"] != replacement["algorithm"]:
        raise ValueError("Replacement does not identify exactly one failed Single-BOSS job")
    old_root = ROOT / amendment["predecessor_runtime_root"]
    actual_attempts = sorted((old_root / "attempts").glob("*.json"))
    if len(actual_attempts) != 1 or actual_attempts[0].stem != replacement["predecessor_run_id"]:
        raise ValueError("Predecessor attempt cardinality changed")
    for kind, expected_hash in (("resources", incident["resource_artifact_sha256"]),
                                ("errors", incident["error_artifact_sha256"])):
        artifact = old_root / kind / f"{replacement['predecessor_run_id']}.json"
        if file_sha(artifact) != expected_hash:
            raise ValueError(f"Predecessor {kind} incident artifact changed")
    for kind in ("worker", "raw", "normalized"):
        if (old_root / kind).exists() and any((old_root / kind).glob("*.json")):
            raise ValueError("Predecessor now contains successful graph output")
    return {"failed_predecessor_run_id": replacement["predecessor_run_id"],
            "old_attempts": 1, "old_successful_fits": 0, "unattempted": 617}


def check_environment(cfg: dict) -> dict:
    env = cfg["environment"]
    if Path(sys.executable).resolve() != Path(env["python_executable"]).resolve():
        raise RuntimeError("Runner is outside frozen cau Python environment")
    version = ".".join(str(x) for x in sys.version_info[:3])
    if version != env["python_version"]:
        raise RuntimeError(f"Python version mismatch: {version}")
    if file_sha(ROOT / env["tetrad_jar"]) != env["tetrad_jar_sha256"]:
        raise RuntimeError("Tetrad JAR hash drift")
    java = Path(env["java_home"]) / "bin/java.exe"
    probe = subprocess.run([str(java), "-version"], capture_output=True, text=True, timeout=20)
    if probe.returncode or env["java_version"] not in probe.stderr + probe.stdout:
        raise RuntimeError("Pinned Java version unavailable")
    r_env = dict(os.environ)
    r_env["R_LIBS_USER"] = env["r_library"]
    probe = subprocess.run([env["rscript"], "-e",
                            "cat(as.character(getRversion()),'|',as.character(packageVersion('bnlearn')))"] ,
                           env=r_env, capture_output=True, text=True, timeout=30)
    observed = probe.stdout.strip().replace("-", ".")
    required = (env["r_version"] + " | " + env["bnlearn_version"]).replace("-", ".")
    if probe.returncode or observed != required:
        raise RuntimeError(f"Pinned R/bnlearn unavailable: {observed!r}")
    limits = cfg["resources"]
    if (limits["concurrency"] != 1 or limits["platform"] != "windows_job_object_required"
            or limits["no_automatic_retry"] is not True):
        raise RuntimeError("Smoke resource policy drift")
    fixture = run_guarded([sys.executable, "-c", "import time; time.sleep(.2); print('RESOURCE_OK')"],
                          timeout_seconds=10, job_memory_bytes=256 * 1024 * 1024,
                          minimum_free_bytes=1024 * 1024)
    if fixture.returncode or fixture.stdout.strip() != b"RESOURCE_OK" or fixture.peak_job_memory_bytes <= 0:
        raise RuntimeError("Windows resource guard self-test failed")
    return {"python": version, "java": env["java_version"], "r": env["r_version"],
            "bnlearn": env["bnlearn_version"], "tetrad_jar_sha256": env["tetrad_jar_sha256"],
            "windows_job_guard_selftest": "PASS"}


def build_plan(cfg: dict) -> tuple[dict, dict]:
    predecessor = verify_predecessor(cfg)
    pins = ("parent_pre_smoke_config", "parent_pre_smoke_audit", "exact_250_input_manifest",
            "algorithm_manifest")
    for name in pins:
        if file_sha(ROOT / cfg[name]["path"]) != cfg[name]["sha256"]:
            raise ValueError(f"Pinned dependency changed: {name}")
    parent_audit = json.loads((ROOT / cfg["parent_pre_smoke_audit"]["path"]).read_text())
    if parent_audit["status"] != "PASS_SOURCE_AND_CONVERSION_FREEZE_SMOKE_BLOCKED":
        raise ValueError("Parent source audit has not passed")
    if any(cfg["boundary"].values()):
        raise ValueError("Readiness config cannot authorize execution or Oracle/API access")
    baseline = yaml.safe_load((ROOT / cfg["matched_baseline_plan"]).read_text(encoding="utf-8"))
    if (baseline["study_slice"]["exact_identity_manifest_sha256"]
            != cfg["exact_250_input_manifest"]["sha256"]
            or baseline["execution"]["baseline_fits_authorized"]):
        raise ValueError("Matched baseline plan drift")
    alg = yaml.safe_load((ROOT / cfg["algorithm_manifest"]["path"]).read_text(encoding="utf-8"))
    if (alg["methods"]["bootstrap_boss"]["repetitions"] != 200
            or cfg["statistical_contract"]["bootstrap_resample_rows"]
            != alg["methods"]["bootstrap_boss"]["sample_size"]
            or cfg["statistical_contract"]["method_level_bootstrap_adjacency_stability"] != 0.8):
        raise ValueError("Bootstrap settings differ from frozen algorithm manifest")
    manifest = [json.loads(line) for line in
                (ROOT / cfg["exact_250_input_manifest"]["path"]).read_text(encoding="utf-8").splitlines() if line]
    if len(manifest) != 250 or len({(r["scm_id"], r["repeat"]) for r in manifest}) != 250:
        raise ValueError("Frozen input cardinality mismatch")
    rep0 = sorted((r for r in manifest if r["repeat"] == 0),
                  key=lambda r: (r["exported_nodes"], r["source_relative_path"]))
    if len(rep0) != 50 or cfg["smoke_selection_rule"] != "rep000_at_sorted_node_count_positions_0_24_49":
        raise ValueError("Smoke selection rule drift")
    selected = [rep0[i] for i in (0, 24, 49)]
    if len({r["scm_id"] for r in selected}) != 3:
        raise ValueError("Smoke identities are not from three distinct scenarios")
    env_check = check_environment(cfg)
    for frozen, row in zip(cfg["exact_sources"], selected):
        for key in ("scm_id", "repeat", "exported_nodes", "source_relative_path", "source_sha256"):
            if frozen[key] != row[key]:
                raise ValueError(f"Frozen smoke identity drift: {key}")
        path = source_path(row)
        if file_sha(path) != row["source_sha256"]:
            raise ValueError("Frozen smoke source bytes changed")
        data, original_ids = exported_observation_view(path)
        if (data.shape != (1000, row["exported_nodes"])
                or sha(data.tobytes(order="C")) != row["projected_data_sha256"]
                or sha("\n".join(original_ids).encode()) != row["observed_node_order_sha256"]):
            raise ValueError("Exported table projection changed")
        if np.any(np.std(data, axis=0) <= 0):
            raise ValueError("Selected smoke input has a constant column")
    dependency_hashes = {path: file_sha(ROOT / path) for path in (
        cfg["matched_baseline_plan"], cfg["input_adapter"], cfg["cpdag_validator"],
        cfg["fit_adapter"], cfg["mmpc_adapter"],
        "scripts/causalarena_smoke_resources.py", "scripts/causalarena_smoke_fit_worker.py",
        "scripts/run_p1_v4_causalarena_statistical_smoke.py",
        "src/fourgraph/p1_v4_adaptive_ensemble.py")}
    config_hash = file_sha(CONFIG)
    jobs = []
    for row in selected:
        identity = row["scm_id"] + f"__rep{row['repeat']:03d}"
        for method in METHODS:
            count = 200 if method == "Bootstrap-BOSS" else 1
            for repetition in range(count):
                job = {"source_identity": identity, "scm_id": row["scm_id"],
                       "repeat": row["repeat"], "algorithm": method, "repetition": repetition,
                       "source_relative_path": row["source_relative_path"],
                       "source_sha256": row["source_sha256"],
                       "projected_data_sha256": row["projected_data_sha256"],
                       "node_order_sha256": row["observed_node_order_sha256"],
                       "canonical_nodes": [f"X{i:03d}" for i in range(row["exported_nodes"])],
                       "config_sha256": config_hash}
                job["run_id"] = sha(canonical(job))
                jobs.append(job)
    if len(jobs) != 618 or len({job["run_id"] for job in jobs}) != 618:
        raise ValueError("Planned execution identities are not exactly 618 unique jobs")
    prior_plan = json.loads((ROOT / cfg["dispatch_amendment"]["predecessor_plan"]["path"]).read_text(encoding="utf-8"))
    identity_fields = ("source_identity", "scm_id", "repeat", "algorithm", "repetition",
                       "source_relative_path", "source_sha256", "projected_data_sha256",
                       "node_order_sha256", "canonical_nodes")
    def logical_identity(job: dict) -> str:
        return json.dumps({key: job[key] for key in identity_fields}, sort_keys=True)
    if sorted(map(logical_identity, jobs)) != sorted(map(logical_identity, prior_plan["jobs"])):
        raise ValueError("Successor jobs differ from the 618 frozen predecessor logical fits")
    prior_failed = next(job for job in prior_plan["jobs"] if job["run_id"] == predecessor["failed_predecessor_run_id"])
    replacement_jobs = [job for job in jobs if logical_identity(job) == logical_identity(prior_failed)]
    if len(replacement_jobs) != 1:
        raise ValueError("Successor does not contain exactly one replacement of failed logical fit")
    predecessor["replacement_new_run_id"] = replacement_jobs[0]["run_id"]
    plan = {"schema_version": "fourgraph.p1_v4_causalarena_statistical_smoke_plan.v1",
            "status": "FROZEN_DRY_RUN_LIVE_LOCKED", "config_sha256": config_hash,
            "predecessor": predecessor,
            "dependency_hashes": dependency_hashes, "source_revision": cfg["source_revision"],
            "selected_scenarios": 3, "planned_jobs": 618,
            "jobs_by_algorithm": {name: sum(job["algorithm"] == name for job in jobs) for name in METHODS},
            "jobs": jobs}
    audit = {"schema_version": "fourgraph.p1_v4_causalarena_statistical_smoke_readiness.v1",
             "checkpoint": cfg["checkpoint"], "status": "PASS_DRY_RUN_READY_LIVE_LOCKED",
             "config_sha256": config_hash, "plan_sha256": sha(canonical(plan)),
             "predecessor_incident_audit_sha256": cfg["dispatch_amendment"]["predecessor_incident_audit"]["sha256"],
             "replacement_attempts_authorizable": 1, "unattempted_jobs_authorizable": 617,
             "baseline_plan_sha256": dependency_hashes[cfg["matched_baseline_plan"]],
             "environment": env_check, "planned_jobs": 618, "actual_statistical_fits": 0,
             "selected": [{"source_identity": r["scm_id"] + f"__rep{r['repeat']:03d}",
                           "nodes": r["exported_nodes"], "source_sha256": r["source_sha256"]}
                          for r in selected],
             "resources": cfg["resources"], "benchmark_full_run_estimated_jobs": 51500,
             "external_baseline_execution_authorized": False,
             "live_smoke_authorized": False, "semantic_api_calls": 0,
             "reference_graphs_decoded": 0, "p1v4_validation_oracle_access": 0,
             "p1v4_holdout_access": 0, "official_leaderboard_equivalence": "NOT_VERIFIED"}
    return plan, audit


def _runtime_paths(cfg: dict, run_id: str) -> dict[str, Path]:
    base = ROOT / cfg["outputs"]["runtime_root"]
    return {name: base / name / f"{run_id}.json" for name in
            ("attempts", "worker", "raw", "normalized", "resources", "errors")}


def _finalize_worker(job: dict, cfg: dict) -> None:
    paths = _runtime_paths(cfg, job["run_id"])
    if not paths["worker"].is_file() or not paths["resources"].is_file():
        raise RuntimeError("Incomplete worker artifact cannot be retried automatically")
    worker_bytes = paths["worker"].read_bytes()
    worker = json.loads(worker_bytes)
    if (worker["run_id"] != job["run_id"] or worker["job"] != job
            or worker["status"] not in {"VALID", "INVALID_NO_VOTE"}):
        raise RuntimeError("Malformed worker output")
    write_once(paths["raw"], worker_bytes)
    normalized = {"schema_version": "fourgraph.p1_v4_causalarena_normalized_smoke_fit.v1",
                  "run_id": job["run_id"], "source_identity": job["source_identity"],
                  "algorithm": job["algorithm"], "repetition": job["repetition"],
                  "status": worker["status"], "graph": worker["graph"],
                  "validation_error": worker["validation_error"],
                  "source_sha256": job["source_sha256"],
                  "projected_data_sha256": job["projected_data_sha256"],
                  "raw_sha256": sha(worker_bytes), "resource_sha256": file_sha(paths["resources"])}
    write_once(paths["normalized"], canonical(normalized))


def _authorized(cfg: dict, plan: dict, audit: dict) -> None:
    path = ROOT / cfg["outputs"]["live_authorization"]
    if not path.is_file():
        raise RuntimeError("Separate live statistical smoke authorization is absent")
    grant = json.loads(path.read_text(encoding="utf-8"))
    expected = {"status": "AUTHORIZED_P1V4_CAUSALARENA_STATISTICAL_ONLY_SMOKE",
                "explicit_user_authorization": True, "plan_sha256": sha(canonical(plan)),
                "readiness_audit_sha256": sha(canonical(audit)), "maximum_planned_identities": 618,
                "predecessor_incident_audit_sha256": audit["predecessor_incident_audit_sha256"],
                "replacement_attempts_authorized": 1, "unattempted_jobs_authorized": 617,
                "semantic_api_calls_authorized": False, "reference_graph_access_authorized": False,
                "p1v4_holdout_access_authorized": False}
    if any(grant.get(key) != value for key, value in expected.items()):
        raise RuntimeError("Live smoke authorization fields/hash do not match frozen readiness")


def _edges(graph: dict) -> set[tuple[str, str]]:
    return {tuple(sorted(edge)) for edge in graph["directed"] + graph["undirected"]}


def _aggregate_scene(cfg: dict, jobs: list[dict]) -> dict:
    by_method = {(job["algorithm"], job["repetition"]): job for job in jobs}
    def norm(job: dict) -> dict:
        path = _runtime_paths(cfg, job["run_id"])["normalized"]
        if not path.is_file():
            raise RuntimeError("Cannot aggregate missing method artifact")
        return json.loads(path.read_text(encoding="utf-8"))
    bootstrap = [norm(by_method[("Bootstrap-BOSS", repetition)]) for repetition in range(200)]
    universe: set[tuple[str, str]] = set()
    counts: dict[tuple[str, str], int] = {}
    if all(row["status"] == "VALID" for row in bootstrap):
        for row in bootstrap:
            for edge in _edges(row["graph"]):
                universe.add(edge)
                counts[edge] = counts.get(edge, 0) + 1
        threshold = cfg["statistical_contract"]["method_level_bootstrap_adjacency_stability"]
        boot_vote = {edge for edge in universe if counts[edge] / 200 >= threshold}
    else:
        boot_vote = None
    votes = {"Bootstrap-BOSS": boot_vote}
    for method in ("Single-BOSS", "PC", "MMPC", "FGES"):
        row = norm(by_method[(method, 0)])
        votes[method] = _edges(row["graph"]) if row["status"] == "VALID" else None
    decision = decide_valid_method_ensemble(votes)
    return {"schema_version": "fourgraph.p1_v4_causalarena_smoke_ensemble_mask.v1",
            "source_identity": jobs[0]["source_identity"], "status": decision.status,
            "valid_methods": list(decision.valid_methods),
            "invalid_methods": list(decision.invalid_methods),
            "majority": f"{decision.threshold}/{decision.denominator}" if decision.threshold else None,
            "allowed_edges": [list(edge) for edge in sorted(decision.allowed_edges)],
            "bootstrap_adjacency_counts": [{"edge": list(edge), "count": counts[edge]}
                                           for edge in sorted(counts)]}


def _run_job(job: dict, cfg: dict, plan: dict, *, mask_path: Path | None, deadline: float) -> None:
    paths = _runtime_paths(cfg, job["run_id"])
    if paths["normalized"].is_file():
        if not paths["raw"].is_file() or json.loads(paths["normalized"].read_text())["raw_sha256"] != file_sha(paths["raw"]):
            raise RuntimeError("Cached fit artifact pair is incomplete or corrupt")
        return
    if paths["errors"].exists():
        raise RuntimeError("Prior failed fit requires incident disposition, not automatic retry")
    if paths["worker"].exists() and not paths["attempts"].exists():
        raise RuntimeError("Unattributed worker output cannot authorize a duplicate fit")
    if paths["attempts"].exists():
        _finalize_worker(job, cfg)
        return
    if time.monotonic() >= deadline:
        raise TimeoutError("Total statistical smoke wall-time ceiling reached")
    marker = {"run_id": job["run_id"], "plan_sha256": sha(canonical(plan)),
              "status": "ATTEMPT_STARTED_NO_AUTOMATIC_RETRY"}
    write_once(paths["attempts"], canonical(marker))
    paths["worker"].parent.mkdir(parents=True, exist_ok=True)
    command = [cfg["environment"]["python_executable"],
               str(ROOT / "scripts/causalarena_smoke_fit_worker.py"),
               "--config", str(CONFIG), "--plan", str(ROOT / cfg["outputs"]["plan"]),
               "--run-id", job["run_id"], "--output", str(paths["worker"]),
               "--authorization", str(ROOT / cfg["outputs"]["live_authorization"])]
    if mask_path is not None:
        command.extend(("--allowed-mask", str(mask_path)))
    limits = cfg["resources"]
    try:
        resource = run_guarded(command,
                               timeout_seconds=min(limits["worker_timeout_seconds"],
                                                   max(1, int(deadline - time.monotonic()))),
                               job_memory_bytes=limits["worker_job_memory_mib"] * 1024 * 1024,
                               minimum_free_bytes=limits["minimum_free_physical_memory_mib_before_each_fit"] * 1024 * 1024)
        record = {"run_id": job["run_id"], "returncode": resource.returncode,
                  "wall_seconds": resource.wall_seconds,
                  "peak_job_memory_bytes": resource.peak_job_memory_bytes,
                  "available_memory_before_bytes": resource.available_memory_before_bytes,
                  "stdout_sha256": sha(resource.stdout), "stderr_sha256": sha(resource.stderr),
                  "stdout_tail": resource.stdout[-4000:].decode("utf-8", "replace"),
                  "stderr_tail": resource.stderr[-4000:].decode("utf-8", "replace")}
        write_once(paths["resources"], canonical(record))
        if resource.returncode != 0:
            raise RuntimeError(f"Worker failed with exit code {resource.returncode}")
        _finalize_worker(job, cfg)
    except Exception as exc:
        write_once(paths["errors"], canonical({"run_id": job["run_id"],
                                                "error_type": type(exc).__name__, "error": str(exc)}))
        raise


def execute(cfg: dict, plan: dict, audit: dict) -> None:
    _authorized(cfg, plan, audit)
    jobs_by_source: dict[str, list[dict]] = {}
    for job in plan["jobs"]:
        jobs_by_source.setdefault(job["source_identity"], []).append(job)
    deadline = time.monotonic() + cfg["resources"]["total_smoke_wall_seconds"]
    for identity, jobs in jobs_by_source.items():
        for job in jobs:
            if not job["algorithm"].startswith("Constrained-"):
                _run_job(job, cfg, plan, mask_path=None, deadline=deadline)
        aggregate = _aggregate_scene(cfg, jobs)
        mask_path = ROOT / cfg["outputs"]["runtime_root"] / "aggregates" / f"{identity}.json"
        write_once(mask_path, canonical(aggregate))
        if not aggregate["status"].startswith("VALID_"):
            # No constrained fit can be launched against an invalid ensemble.
            for job in jobs:
                if job["algorithm"].startswith("Constrained-"):
                    paths = _runtime_paths(cfg, job["run_id"])
                    write_once(paths["errors"], canonical({"run_id": job["run_id"],
                        "error_type": "FAIL_CLOSED_INSUFFICIENT_VALID_METHODS",
                        "error": aggregate["status"]}))
            continue
        for job in jobs:
            if job["algorithm"].startswith("Constrained-"):
                _run_job(job, cfg, plan, mask_path=mask_path, deadline=deadline)


def main() -> None:
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    cfg = load_config(CONFIG)
    plan, audit = build_plan(cfg)
    plan_path = ROOT / cfg["outputs"]["plan"]
    audit_path = ROOT / cfg["outputs"]["readiness_audit"]
    if args.dry_run:
        if plan_path.exists() or audit_path.exists():
            raise SystemExit("Readiness artifacts already frozen; use --check")
        runtime = ROOT / cfg["outputs"]["runtime_root"]
        if runtime.exists():
            raise SystemExit("Runtime output root exists before readiness freeze")
        plan_path.write_bytes(canonical(plan))
        audit_path.write_bytes(canonical(audit))
    else:
        if plan_path.read_bytes() != canonical(plan) or audit_path.read_bytes() != canonical(audit):
            raise SystemExit("Frozen statistical smoke plan/audit byte replay failed")
        if args.check and (ROOT / cfg["outputs"]["runtime_root"]).exists():
            raise SystemExit("Dry-run replay cannot claim zero fits after runtime outputs exist")
        if args.execute:
            execute(cfg, plan, audit)
    print(json.dumps({"status": audit["status"] if not args.execute else "EXECUTION_RETURNED",
                      "planned_jobs": plan["planned_jobs"],
                      "jobs_by_algorithm": plan["jobs_by_algorithm"],
                      "plan_sha256": audit["plan_sha256"],
                      "actual_statistical_fits_in_dry_run": 0 if not args.execute else None,
                      "live_smoke_authorized": False if not args.execute else True,
                      "reference_graphs_decoded": 0, "semantic_api_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
