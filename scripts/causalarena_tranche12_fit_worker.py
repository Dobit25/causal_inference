"""One separately authorized tranche-12 statistical fit; never opens reference data."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import yaml
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

from adapters.mmpc_adapter import MMPCAdapter  # noqa: E402
from adapters.tetrad_adapter import TetradAdapter  # noqa: E402
from causalarena_smoke_fit_worker import backend_algorithm, canonical, file_sha, method_parameters  # noqa: E402
from fourgraph.bootstrap_boss import iter_bootstrap_indices, standardize_bootstrap_sample  # noqa: E402
from fourgraph.causalarena_cpdag_validator import validate_large_cpdag  # noqa: E402
from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402
from fourgraph.causalds_scd import SceneData  # noqa: E402
from fourgraph.p1_generation import standardize  # noqa: E402
from fourgraph.partial_graph import PartialGraph  # noqa: E402
import run_p1_v4_causalarena_tranche12 as runner  # noqa: E402


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def write_worker_output(path: Path, result: dict) -> None:
    """Write once after creating the exact frozen output parent directory."""
    if path.exists():
        raise ValueError("Worker output already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(result))


def run_one(job: dict, cfg: dict, manifest: dict, allowed_edges: set[tuple[str, str]] | None) -> dict:
    source = ROOT / job["local_source_path"]
    if not source.is_file() or file_sha(source) != job["source_sha256"]:
        raise ValueError("Pinned tranche source missing or hash changed")
    values, original_ids = exported_observation_view(source)
    if sha(values.tobytes(order="C")) != job["projected_data_sha256"]:
        raise ValueError("Tranche projected input bytes changed")
    if sha("\n".join(original_ids).encode()) != job["node_order_sha256"]:
        raise ValueError("Tranche exported node order changed")
    nodes = tuple(f"X{i:03d}" for i in range(len(original_ids)))
    if nodes != tuple(job["canonical_nodes"]):
        raise ValueError("Tranche canonical node mapping changed")
    method = job["algorithm"]
    params = method_parameters(manifest, method)
    scene = SceneData(job["source_identity"], nodes, (False,) * len(nodes), standardize(values))
    if method == "MMPC":
        graph, seconds = MMPCAdapter(cfg["environment"]["rscript"], Path(cfg["environment"]["r_library"]),
                                     cfg["environment"]["bnlearn_version"]).run(list(nodes), values, params)
    else:
        os.environ["JAVA_HOME"] = cfg["environment"]["java_home"]
        os.environ["PATH"] = str(Path(sys.prefix) / "Library/bin") + os.pathsep + os.environ["PATH"]
        tetrad = TetradAdapter(ROOT / cfg["environment"]["tetrad_jar"],
                               cfg["environment"]["tetrad_jar_sha256"])
        if method == "Bootstrap-BOSS":
            indices = next(index for rep, index in iter_bootstrap_indices(
                job["source_identity"], row_count=cfg["statistical_contract"]["bootstrap_source_row_count"],
                sample_size=cfg["statistical_contract"]["bootstrap_resample_rows"],
                repetitions=cfg["statistical_contract"]["bootstrap_boss_repetitions"])
                if rep == job["repetition"])
            fit_scene = SceneData(job["source_identity"], nodes, (False,) * len(nodes),
                                  standardize_bootstrap_sample(values, indices))
            graph, seconds = tetrad.run(fit_scene, "BOSS", params)
        elif method in {"Constrained-BOSS", "Constrained-FGES"}:
            if allowed_edges is None:
                raise ValueError("Constrained tranche method requires exact ensemble mask")
            graph, seconds = tetrad.run_constrained(
                scene, "BOSS" if method == "Constrained-BOSS" else "FGES", params, allowed_edges)
        else:
            graph, seconds = tetrad.run(scene, backend_algorithm(method), params)
    if graph["nodes"] != list(nodes):
        raise ValueError("Tranche fit changed canonical node universe")
    expected = "skeleton" if method == "MMPC" else "cpdag"
    if graph["graph_type"] != expected:
        raise ValueError(f"Unexpected tranche graph type for {method}")
    partial = PartialGraph.build(nodes, graph["directed"], graph["undirected"])
    status, error = "VALID", None
    if method == "MMPC":
        if partial.directed or len(partial.undirected) != len(graph["undirected"]):
            status, error = "INVALID_NO_VOTE", "MMPC output is not a unique undirected skeleton"
    else:
        try:
            validate_large_cpdag(partial, ROOT / cfg["environment"]["tetrad_jar"],
                                 Path(cfg["environment"]["java_home"]) / "bin/server/jvm.dll")
        except ValueError as exc:
            status, error = "INVALID_NO_VOTE", str(exc)
    return {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_fit.v1",
            "run_id": job["run_id"], "job": job, "source_sha256": job["source_sha256"],
            "projected_data_sha256": job["projected_data_sha256"], "adapter_seconds": seconds,
            "status": status, "validation_error": error, "graph": graph}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--allowed-mask", type=Path)
    args = parser.parse_args()
    successor_pairs = {
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v2.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v2.json").resolve(),
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v3.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v3.json").resolve(),
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v4.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v4.json").resolve(),
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v5.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v5.json").resolve(),
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v6.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v6.json").resolve(),
        (ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v7.json").resolve():
            (ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v7.json").resolve(),
    }
    is_successor = (args.plan.resolve() in successor_pairs
                    and args.authorization.resolve() == successor_pairs[args.plan.resolve()])
    is_original = (args.plan.resolve() == (ROOT / runner.load_config()["outputs"]["plan"]).resolve()
                   and args.authorization.resolve() == (ROOT / runner.load_config()["outputs"]["live_authorization"]).resolve())
    if args.config.resolve() != runner.CONFIG.resolve() or not (is_original or is_successor):
        raise ValueError("Worker requires exact frozen tranche config/plan/authorization paths")
    cfg = runner.load_config()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if is_successor:
        grant = json.loads(args.authorization.read_text(encoding="utf-8"))
        if (grant.get("status") not in {
                    "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_SUCCESSOR_EXECUTION",
                    "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_RESOURCE_RESUME_EXECUTION",
                    "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_INTERRUPTION_RESUME_EXECUTION",
                }
                or grant.get("plan_sha256") != file_sha(args.plan)
                or args.run_id not in grant.get("authorized_execution_identities", [])):
            raise ValueError("Successor authorization does not match frozen plan/run ID")
    else:
        audit = json.loads((ROOT / cfg["outputs"]["readiness_audit"]).read_text(encoding="utf-8"))
        runner.authorized(cfg, plan, audit)
    if plan["config_sha256"] != file_sha(args.config):
        raise ValueError("Tranche config drift")
    matches = [job for job in plan["jobs"] if job["run_id"] == args.run_id]
    if len(matches) != 1:
        raise ValueError("Run ID missing or duplicated in frozen tranche plan")
    job = matches[0]
    allowed = None
    if job["algorithm"].startswith("Constrained-"):
        if args.allowed_mask is None:
            raise ValueError("Constrained fit requires exact ensemble mask")
        mask = json.loads(args.allowed_mask.read_text(encoding="utf-8"))
        if mask["source_identity"] != job["source_identity"] or not mask["status"].startswith("VALID_"):
            raise ValueError("Ensemble mask identity/status mismatch")
        allowed = {tuple(edge) for edge in mask["allowed_edges"]}
    elif args.allowed_mask is not None:
        raise ValueError("Unconstrained fit must not receive a mask")
    manifest = yaml.safe_load((ROOT / cfg["algorithm_manifest"]["path"]).read_text(encoding="utf-8"))
    result = run_one(job, cfg, manifest, allowed)
    write_worker_output(args.output, result)


if __name__ == "__main__":
    main()
