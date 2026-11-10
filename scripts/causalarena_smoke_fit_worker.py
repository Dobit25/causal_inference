"""One authorized CausalArena statistical fit; never opens reference graph data."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from adapters.mmpc_adapter import MMPCAdapter  # noqa: E402
from adapters.tetrad_adapter import TetradAdapter  # noqa: E402
from fourgraph.bootstrap_boss import iter_bootstrap_indices, standardize_bootstrap_sample  # noqa: E402
from fourgraph.causalarena_cpdag_validator import validate_large_cpdag  # noqa: E402
from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402
from fourgraph.causalds_scd import SceneData  # noqa: E402
from fourgraph.p1_generation import standardize  # noqa: E402
from fourgraph.partial_graph import PartialGraph  # noqa: E402


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def file_sha(path: Path) -> str:
    return sha(path.read_bytes())


def canonical(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def method_parameters(manifest: dict, name: str) -> dict:
    methods = manifest["methods"]
    if name in {"Single-BOSS", "Bootstrap-BOSS", "Constrained-BOSS"}:
        src = methods["single_boss"]
        return {"penalty_discount": src["penalty_discount"], "truncation_limit": src["truncation_limit"]}
    if name == "PC":
        src = methods["pc"]
        return {"alpha": src["alpha"], "depth": src["depth"], "stable_fas": src["stable_fas"]}
    if name == "MMPC":
        src = methods["mmpc"]
        return {"test": src["ci_test"], "alpha": src["alpha"], "max_sx": src["max_sx"],
                "undirected": src["undirected"]}
    if name in {"FGES", "Constrained-FGES"}:
        src = methods["fges"]
        return {"penalty_discount": src["penalty_discount"], "max_degree": src["max_degree"],
                "symmetric_first_step": src["symmetric_first_step"],
                "faithfulness_assumed": src["faithfulness_assumed"]}
    raise ValueError(f"Unregistered method {name}")


def backend_algorithm(name: str) -> str:
    """Translate only the registered Single-BOSS label to Tetrad's BOSS name."""
    if name == "Single-BOSS":
        return "BOSS"
    if name in {"Bootstrap-BOSS", "Constrained-BOSS", "Constrained-FGES", "PC", "MMPC", "FGES"}:
        return name
    raise ValueError(f"Unregistered statistical method {name}")


def run_one(job: dict, cfg: dict, manifest: dict, allowed_edges: set[tuple[str, str]] | None) -> dict:
    source = ROOT / "data/raw/benchmark_portfolio/causalarena/obs_only_rep000" / Path(job["source_relative_path"]).name
    if not source.is_file() or file_sha(source) != job["source_sha256"]:
        raise ValueError("Pinned source missing or hash changed")
    values, original_ids = exported_observation_view(source)
    if sha(values.tobytes(order="C")) != job["projected_data_sha256"]:
        raise ValueError("Projected input bytes changed")
    if sha("\n".join(original_ids).encode()) != job["node_order_sha256"]:
        raise ValueError("Exported node order changed")
    nodes = tuple(f"X{i:03d}" for i in range(len(original_ids)))
    if nodes != tuple(job["canonical_nodes"]):
        raise ValueError("Canonical node mapping changed")
    method = job["algorithm"]
    params = method_parameters(manifest, method)
    scene = SceneData(job["source_identity"], nodes, (False,) * len(nodes), standardize(values))
    if method == "MMPC":
        graph, adapter_seconds = MMPCAdapter(
            cfg["environment"]["rscript"], Path(cfg["environment"]["r_library"]),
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
            graph, adapter_seconds = tetrad.run(fit_scene, "BOSS", params)
        elif method in {"Constrained-BOSS", "Constrained-FGES"}:
            if allowed_edges is None:
                raise ValueError("Constrained method requires frozen ensemble mask")
            graph, adapter_seconds = tetrad.run_constrained(
                scene, "BOSS" if method == "Constrained-BOSS" else "FGES", params, allowed_edges)
        else:
            graph, adapter_seconds = tetrad.run(scene, backend_algorithm(method), params)
    if graph["nodes"] != list(nodes):
        raise ValueError("Fit changed canonical node universe")
    expected_type = "skeleton" if method == "MMPC" else "cpdag"
    if graph["graph_type"] != expected_type:
        raise ValueError(f"Unexpected graph type for {method}")
    partial = PartialGraph.build(nodes, graph["directed"], graph["undirected"])
    status = "VALID"
    validation_error = None
    if method == "MMPC":
        if partial.directed or len(partial.undirected) != len(graph["undirected"]):
            status = "INVALID_NO_VOTE"
            validation_error = "MMPC output is not a unique undirected skeleton"
    else:
        try:
            validate_large_cpdag(partial, ROOT / cfg["environment"]["tetrad_jar"],
                                 Path(cfg["environment"]["java_home"]) / "bin/server/jvm.dll")
        except ValueError as exc:
            status = "INVALID_NO_VOTE"
            validation_error = str(exc)
    return {"schema_version": "fourgraph.p1_v4_causalarena_statistical_smoke_fit.v1",
            "run_id": job["run_id"], "job": job, "source_sha256": job["source_sha256"],
            "projected_data_sha256": job["projected_data_sha256"], "adapter_seconds": adapter_seconds,
            "status": status, "validation_error": validation_error, "graph": graph}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--allowed-mask", type=Path)
    args = parser.parse_args()
    from run_p1_v4_causalarena_statistical_smoke import load_config  # noqa: PLC0415
    cfg = load_config(args.config)
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if plan["config_sha256"] != file_sha(args.config):
        raise ValueError("Smoke config drift")
    from run_p1_v4_causalarena_statistical_smoke import _authorized  # noqa: PLC0415
    audit_path = ROOT / cfg["outputs"]["readiness_audit"]
    if (args.plan.resolve() != (ROOT / cfg["outputs"]["plan"]).resolve()
            or args.authorization.resolve() != (ROOT / cfg["outputs"]["live_authorization"]).resolve()
            or not audit_path.is_file()):
        raise ValueError("Worker requires exact frozen plan and live authorization paths")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if file_sha(args.plan) != audit["plan_sha256"]:
        raise ValueError("Frozen plan hash mismatch")
    _authorized(cfg, plan, audit)
    matches = [row for row in plan["jobs"] if row["run_id"] == args.run_id]
    if len(matches) != 1:
        raise ValueError("Run ID missing or duplicated in frozen plan")
    job = matches[0]
    allowed = None
    if job["algorithm"].startswith("Constrained-"):
        if args.allowed_mask is None:
            raise ValueError("Constrained fit requires mask artifact")
        mask = json.loads(args.allowed_mask.read_text(encoding="utf-8"))
        if mask["source_identity"] != job["source_identity"] or not mask["status"].startswith("VALID_"):
            raise ValueError("Ensemble mask identity/status mismatch")
        allowed = {tuple(edge) for edge in mask["allowed_edges"]}
    elif args.allowed_mask is not None:
        raise ValueError("Unconstrained fit must not receive a mask")
    manifest = yaml.safe_load((ROOT / cfg["algorithm_manifest"]["path"]).read_text(encoding="utf-8"))
    result = run_one(job, cfg, manifest, allowed)
    if args.output.exists():
        raise ValueError("Worker output already exists")
    args.output.write_bytes(canonical(result))


if __name__ == "__main__":
    main()
