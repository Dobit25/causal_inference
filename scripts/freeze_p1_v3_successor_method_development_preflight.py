"""Freeze the 30-scene successor method-development preflight offline.

This script reads identity metadata only. It never materializes an SCM, samples
observations, runs BOSS, opens Oracle, or calls a semantic provider.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_successor_method_development_preflight.yaml"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def file_hash(path: Path) -> str:
    return digest(path.read_bytes())


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))

    dependencies: list[dict[str, str]] = []
    for name, dep in cfg["parents"].items():
        path = ROOT / dep["path"]
        observed = file_hash(path)
        if observed != dep["sha256"]:
            raise RuntimeError(f"dependency drift ({name}): {dep['path']}")
        dependencies.append({"name": name, "path": dep["path"], "sha256": observed})
    dependencies.extend([
        {"name": "preflight_config", "path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": file_hash(CONFIG)},
        {"name": "preflight_builder", "path": str(Path(__file__).relative_to(ROOT)).replace("\\", "/"), "sha256": file_hash(Path(__file__))},
    ])

    identity_audit = load_json(ROOT / cfg["parents"]["exact_identity_audit"]["path"])
    conformance_audit = load_json(ROOT / cfg["parents"]["generator_conformance_audit"]["path"])
    runtime_audit = load_json(ROOT / cfg["parents"]["runtime_cost_audit"]["path"])
    runtime = load_json(ROOT / cfg["parents"]["runtime_cost_preflight"]["path"])
    nano_rates = load_json(ROOT / cfg["parents"]["nano_rate_card"]["path"])["standard_rates"]
    if identity_audit["status"] != "PASS_OFFLINE_EXACT_IDENTITY_FREEZE":
        raise RuntimeError("exact identity plan is not frozen")
    if conformance_audit["status"] != "PASS_SYNTHETIC_OFFLINE_CONFORMANCE":
        raise RuntimeError("generator/split conformance is not passing")
    if runtime_audit["status"] != "PASS_OFFLINE_PREFLIGHT" or not runtime_audit["authorization"]["method_development_preflight_offline_authorized"]:
        raise RuntimeError("runtime/cost preflight did not authorize this offline freeze")
    if runtime["authorization_after_preflight"]["semantic_api_calls_authorized"]:
        raise RuntimeError("unexpected semantic authorization in parent preflight")

    identity_path = ROOT / cfg["parents"]["exact_identities"]["path"]
    all_rows = [json.loads(line) for line in identity_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    dev = [row for row in all_rows if row.get("role") == cfg["identity_scope"]["role"]]
    expected_ids = {f"P1V3SD{i:03d}" for i in range(30)}
    observed_ids = {row["study_id"] for row in dev}
    if observed_ids != expected_ids or len(dev) != 30:
        raise RuntimeError("development IDs do not match P1V3SD000-P1V3SD029")
    if any(row.get("scene_materialized") is not False for row in dev):
        raise RuntimeError("a development scene is already materialized")
    if any(row.get("diagnostic_memberships") != ["a1_method_development"] for row in dev):
        raise RuntimeError("development diagnostic membership drift")
    if any(row.get("role") != "method_development" for row in dev):
        raise RuntimeError("role drift")
    if any(row["study_id"].startswith(("P1V3SC", "P1V3SV")) for row in dev):
        raise RuntimeError("calibration/validation identity leaked into development set")
    if len({row["master_seed"] for row in dev}) != 1 or len({seed for row in dev for seed in row["component_seeds"].values()}) != 180:
        raise RuntimeError("development seed structure is not deterministic")

    protocol = yaml.safe_load((ROOT / cfg["parents"]["successor_protocol"]["path"]).read_text(encoding="utf-8"))
    semantic = protocol["semantic_contract"]
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        if semantic[key] != cfg["semantic"][key]:
            raise RuntimeError(f"semantic dependency mismatch: {key}")
    if cfg["generator"]["family"] != "linear_non_gaussian_acyclic":
        raise RuntimeError("unexpected SCM family")
    if cfg["statistical_parent"]["bootstrap_boss"]["repetitions_per_scene"] != 200:
        raise RuntimeError("Bootstrap-BOSS repetition drift")
    if len(cfg["statistical_parent"]["bootstrap_boss"]["threshold_grid"]["adjacency_stability"]) * len(cfg["statistical_parent"]["bootstrap_boss"]["threshold_grid"]["direction_stability"]) != 6:
        raise RuntimeError("threshold candidate count drift")

    method_projection = runtime["scenarios"]["method_development_only"]
    expected = {
        "input": cfg["budget_envelope"]["projected_input_tokens"],
        "output_including_reasoning": cfg["budget_envelope"]["projected_output_including_reasoning_tokens"],
        "total": cfg["budget_envelope"]["projected_total_tokens"],
    }
    if method_projection["semantic_calls"]["total"] != cfg["workload"]["expected_semantic_calls"]:
        raise RuntimeError("semantic call envelope drift")
    if method_projection["token_projection"] != expected:
        raise RuntimeError("token envelope drift")
    nano_point_cost = (
        expected["input"] * nano_rates["input"]
        + expected["output_including_reasoning"] * nano_rates["output_including_reasoning"]
    ) / 1_000_000
    if abs(nano_point_cost - cfg["budget_envelope"]["point_cost_usd"]) > 1e-12:
        raise RuntimeError("Nano cost envelope drift")

    identity_records = []
    for row in dev:
        identity_records.append({
            "study_id": row["study_id"],
            "contract_scene_id": row["contract_scene_id"],
            "ordinal": row["ordinal"],
            "sequence_index": row["sequence_index"],
            "master_seed": row["master_seed"],
            "component_seeds": row["component_seeds"],
            "node_count": row["node_count"],
            "assigned_primary_motif": row["assigned_primary_motif"],
            "noise_family": row["noise_family"],
            "query_target_stratum": row["query_target_stratum"],
            "batch_id": row["batch_id"],
            "included_in_registered_looks": row["included_in_registered_looks"],
            "diagnostic_memberships": row["diagnostic_memberships"],
            "scene_materialized": row["scene_materialized"],
            "identity_sha256": row["identity_sha256"],
        })

    preflight = {
        "schema_version": "fourgraph.p1_v3_successor_method_development_preflight.v1",
        "task": cfg["task"],
        "status": "FROZEN_OFFLINE_METHOD_DEVELOPMENT_PREFLIGHT",
        "identity_scope": {
            "role": "method_development",
            "scene_count": len(identity_records),
            "study_ids": [row["study_id"] for row in identity_records],
            "study_id_set": "P1V3SD000-P1V3SD029",
            "identity_order_is_frozen": True,
            "calibration_or_validation_ids_in_execution_manifest": 0,
            "existing_holdout_ids_in_execution_manifest": 0,
        },
        "exact_identities": identity_records,
        "generator": cfg["generator"],
        "statistical_parent": cfg["statistical_parent"],
        "semantic": cfg["semantic"],
        "workload": cfg["workload"],
        "budget_envelope": cfg["budget_envelope"],
        "semantic_input_scope": {
            "A1": ["full", "partial"],
            "B_single_boss": ["full", "partial"],
            "C_bootstrap_boss": ["full", "partial"],
            "ambiguous": {"enabled": False, "reason": "not present in frozen method-development identity plan"},
            "nonedge": {"enabled": False, "reason": "not present in frozen method-development identity plan"},
        },
        "dependencies": dependencies,
        "execution_boundary": cfg["execution_boundary"],
        "authorization": cfg["authorization"],
    }
    preflight_bytes = canonical(preflight) + b"\n"
    report = f"""# P1-v3 successor method-development preflight freeze\n\n## Verdict\n\nThis is an offline, fail-closed freeze for exactly **30** method-development identities (`P1V3SD000`–`P1V3SD029`). It creates no SCM, observational row, story, graph, Oracle artifact or API response.\n\n## Frozen method\n\n- Generator: linear non-Gaussian acyclic SCM; primary observational sample size `N=2000`. Sensitivity sizes `N=500/10000` are recorded but not authorized here.\n- Statistical parent: one Single-BOSS fit plus 200 Bootstrap-BOSS fits per scene; 6 candidates from adjacency stability `[0.60, 0.80, 0.95]` crossed with direction stability `[0.80, 0.90]`. Invalid parents fail closed without repair.\n- Semantic model: `gpt-5.4-nano-2026-03-17`, reasoning effort `medium`, Responses endpoint, 8192 output-token ceiling, frozen sentence-ID prompt/schema and production/reference validators.\n- Inputs: A1, Single-BOSS B and Bootstrap-BOSS C use only `full` and `partial` semantic variants. The ambiguous and non-edge development subsets are **not in the frozen identity plan** and are therefore disabled in this checkpoint.\n\n## Envelope\n\nThe registered method-development envelope is **630 logical semantic calls** (90 A1 + 540 B/C), 30 Single-BOSS fits and 6,000 Bootstrap-BOSS fits. The historical token envelope is {expected['input']:,} input tokens, {expected['output_including_reasoning']:,} output-including-reasoning tokens, {expected['total']:,} total counted tokens. Applying the frozen Nano Standard rate card gives USD {cfg['budget_envelope']['point_cost_usd']:.9f} point cost and USD {cfg['budget_envelope']['projected_cost_with_reserve_usd']:.9f} with the registered reserve. This is not live authorization.\n\n## Guards\n\nThe manifest contains no calibration, validation or holdout execution inputs. `scene_materialization_authorized=false`, `statistical_execution_authorized=false`, and `semantic_api_calls_authorized=false`. A fresh spend attestation and a separate live authorization checkpoint are required before any execution.\n\n## Artifacts\n\n- Identity/preflight manifest: `{cfg['outputs']['identity_manifest']}`\n- Audit: `{cfg['outputs']['audit']}`\n- Planned graph/semantic output paths (not created): `{cfg['outputs']['graph_records']}`, `{cfg['outputs']['semantic_records']}`\n""".encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_successor_method_development_preflight_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_METHOD_DEVELOPMENT_PREFLIGHT_FREEZE",
        "checks": {
            "exact_development_ids": 30,
            "expected_id_set": "P1V3SD000-P1V3SD029",
            "identity_rows_read_for_guard": len(all_rows),
            "calibration_or_validation_execution_inputs": 0,
            "holdout_execution_inputs": 0,
            "bootstrap_repetitions_per_scene": 200,
            "threshold_candidates": 6,
            "expected_semantic_calls": 630,
            "expected_single_boss_fits": 30,
            "expected_bootstrap_boss_fits": 6000,
            "live_side_effects": 0,
        },
        "dependencies": dependencies,
        "outputs": [
            {"path": cfg["outputs"]["identity_manifest"], "sha256": digest(preflight_bytes), "bytes": len(preflight_bytes)},
            {"path": cfg["outputs"]["report"], "sha256": digest(report), "bytes": len(report)},
        ],
        "evidence_boundary": cfg["execution_boundary"],
        "authorization": cfg["authorization"],
        "verdict": {
            "preflight_frozen": True,
            "scene_materialization_authorized": False,
            "statistical_execution_authorized": False,
            "semantic_api_calls_authorized": False,
            "calibration_authorized": False,
            "validation_authorized": False,
            "final_holdout_access_authorized": False,
            "ambiguous_nonedge_development_subset_frozen": False,
        },
    }
    return preflight_bytes, canonical(audit) + b"\n", report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    contents = build()
    paths = [ROOT / cfg["outputs"][key] for key in ("identity_manifest", "audit", "report")]
    for path, content in zip(paths, contents, strict=True):
        if args.check:
            if not path.exists() or path.read_bytes() != content:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    print(json.dumps({"status": "PASS", "check": args.check, "live_calls": 0, "study_scenes_materialized": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
