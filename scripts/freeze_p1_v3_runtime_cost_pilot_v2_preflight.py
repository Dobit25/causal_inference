from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.p1_generation import scene_scm_record
from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle
from fourgraph.semantic_pair_contract_v2 import PROMPT_IDS, StablePair, render_stable_pair_prompt
from fourgraph.successor_generation import allocate_role, generate_blueprint


CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def canonical_hash(value: object) -> str:
    return sha256_hex(canonical_json_bytes(value))


def build() -> tuple[bytes, bytes, bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for item in cfg["dependencies"]:
        path = ROOT / item["path"]
        if not path.is_file() or digest(path) != item["sha256"]:
            raise RuntimeError(f"dependency hash drift: {item['path']}")
    parent = json.loads((ROOT / cfg["parent"]["conformance_audit"]).read_text(encoding="utf-8"))
    if parent["authorization"]["next_action"] != cfg["parent"]["required_next_action"]:
        raise RuntimeError("offline conformance did not authorize preflight freeze")
    if not parent["verdict"]["synthetic_conformance_passed"] or parent["verdict"]["live_smoke_authorized"]:
        raise RuntimeError("parent conformance verdict drift")

    identity_cfg = yaml.safe_load((ROOT / "configs/p1_v3_runtime_cost_pilot_preflight.yaml").read_text(encoding="utf-8"))["pilot_identity"]
    inventory = [json.loads(row) for row in (ROOT / "data/manifests/p1_v3_runtime_cost_pilot_inventory.jsonl").read_text(encoding="utf-8").splitlines()]
    expected = {row["pilot_id"]: row for row in inventory}
    marginals = {"node_count": {int(k): int(v) for k, v in identity_cfg["node_count"].items()},
                 "primary_motif": identity_cfg["primary_motif"], "noise_family": identity_cfg["noise_family"],
                 "query_stratum": identity_cfg["query_stratum"]}
    plans = allocate_role(role=identity_cfg["role"], namespace=identity_cfg["namespace"], scene_count=identity_cfg["scene_count"],
                          scene_number_start=identity_cfg["scene_number_start"], master_seed=identity_cfg["master_seed"], marginals=marginals)
    selected = set(cfg["pilot_inputs"]["semantic_scene_ids"])
    story_cfg = yaml.safe_load((ROOT / "configs/t19_p1_semantic_stories.yaml").read_text(encoding="utf-8"))
    decoding = {"endpoint": cfg["semantic"]["endpoint"], "max_output_tokens": cfg["semantic"]["max_output_tokens"],
                "reasoning_effort": cfg["semantic"]["reasoning_effort"], "service_tier": cfg["semantic"]["service_tier"],
                "store": cfg["semantic"]["store"], "structured_outputs": cfg["semantic"]["structured_outputs"],
                "temperature": cfg["semantic"]["temperature"]}
    if canonical_hash(decoding) != cfg["semantic"]["decoding_sha256"]:
        raise RuntimeError("decoding hash drift")

    pair_rows: list[dict[str, Any]] = []
    input_rows: list[dict[str, Any]] = []
    smoke_units = {(row["pilot_id"], row["story_variant"]) for row in cfg["smoke"]["units"]}
    for plan in plans:
        if plan.synthetic_id not in selected:
            continue
        blueprint, agreements = generate_blueprint(
            plan, master_seed=identity_cfg["master_seed"],
            edge_count_ranges={int(k): tuple(v) for k, v in identity_cfg["edge_count_range"].items()},
            minimum_unresolved_edges=identity_cfg["minimum_oracle_cpdag_unresolved_edges"],
            maximum_attempts=identity_cfg["maximum_attempts_per_scene"],
        )
        blueprint_hash = canonical_hash(scene_scm_record(blueprint))
        if blueprint_hash != expected[plan.synthetic_id]["blueprint_sha256"] or agreements != expected[plan.synthetic_id]["task_solver_agreements"]:
            raise RuntimeError(f"blueprint identity drift: {plan.synthetic_id}")
        bundle = build_story_bundle(scene_scm_record(blueprint), story_cfg)
        validate_story_bundle(bundle, story_cfg)
        alias_by_node = dict(bundle.alias_map)
        pairs = tuple(
            StablePair(f"pair_{index:03d}", alias_by_node[left], alias_by_node[right], left, right)
            for index, (left, right) in enumerate(combinations(sorted(alias_by_node), 2), 1)
        )
        public_pairs = [pair.public_record() for pair in pairs]
        requested_pairs_sha = canonical_hash(public_pairs)
        pair_rows.append({
            "schema_version": "fourgraph.p1_v3_pilot_v2_pair_manifest.v1",
            "pilot_id": plan.synthetic_id, "scene_id": plan.contract_scene_id, "node_count": blueprint.node_count,
            "blueprint_sha256": blueprint_hash, "pairs": [
                {**pair.public_record(), "node_A_id": pair.node_a_id, "node_B_id": pair.node_b_id}
                for pair in pairs
            ],
            "requested_pairs_sha256": requested_pairs_sha,
            "model_visible_fields": ["pair_id", "A", "B"],
            "canonical_ids_model_visible": False,
        })
        records = {record["evidence_variant"]: record for record in bundle.public_records}
        for variant in cfg["pilot_inputs"]["story_variants"]:
            story = public_builder_view(records[variant])["story"]
            story_hash = sha256_hex(story.encode("utf-8"))
            for prompt_id in cfg["pilot_inputs"]["prompt_variants"]:
                prompt = render_stable_pair_prompt(prompt_id=prompt_id, story=story, pairs=pairs)
                if any(node in prompt for node in blueprint.dag.nodes):
                    raise RuntimeError("canonical node leaked into prompt")
                prompt_hash = sha256_hex(prompt.encode("utf-8"))
                identity = {
                    "model_snapshot": cfg["semantic"]["model_snapshot"], "prompt_variant": prompt_id,
                    "prompt_sha256": prompt_hash, "story_sha256": story_hash,
                    "requested_pairs_sha256": requested_pairs_sha,
                    "response_schema_sha256": cfg["semantic"]["response_schema_sha256"],
                    "decoding_sha256": cfg["semantic"]["decoding_sha256"],
                }
                input_rows.append({
                    "schema_version": "fourgraph.p1_v3_pilot_v2_input.v1",
                    "call_id": f"{plan.synthetic_id}:{variant}:{prompt_id}:v2",
                    "pilot_id": plan.synthetic_id, "scene_id": plan.contract_scene_id,
                    "node_count": blueprint.node_count, "story_variant": variant, "prompt_variant": prompt_id,
                    "story": story, "story_sha256": story_hash,
                    "pairs": [{**pair.public_record(), "node_A_id": pair.node_a_id, "node_B_id": pair.node_b_id} for pair in pairs],
                    "requested_pairs_sha256": requested_pairs_sha,
                    "prompt": prompt, "prompt_sha256": prompt_hash,
                    "cache_identity_sha256": canonical_hash(identity),
                    "smoke": (plan.synthetic_id, variant) in smoke_units,
                })
    expected_order = [
        (pilot_id, variant, prompt_id)
        for pilot_id in cfg["pilot_inputs"]["semantic_scene_ids"]
        for variant in cfg["pilot_inputs"]["story_variants"]
        for prompt_id in cfg["pilot_inputs"]["prompt_variants"]
    ]
    if [(r["pilot_id"], r["story_variant"], r["prompt_variant"]) for r in input_rows] != expected_order:
        raise RuntimeError("input call order drift")
    smoke_rows = [
        {"schema_version": "fourgraph.p1_v3_pilot_v2_smoke_call.v1", "smoke_order": index,
         "call_id": row["call_id"], "pilot_id": row["pilot_id"], "scene_id": row["scene_id"],
         "node_count": row["node_count"], "story_variant": row["story_variant"],
         "prompt_variant": row["prompt_variant"], "prompt_sha256": row["prompt_sha256"],
         "cache_identity_sha256": row["cache_identity_sha256"]}
        for index, row in enumerate((row for row in input_rows if row["smoke"]), 1)
    ]
    if len(pair_rows) != 6 or len(input_rows) != 108 or len(smoke_rows) != 12:
        raise RuntimeError("preflight artifact cardinality mismatch")
    if Counter((row["pilot_id"], row["story_variant"]) for row in smoke_rows) != {
        ("SYNPILOT004", "full"): 6, ("SYNPILOT006", "ambiguous"): 6
    }:
        raise RuntimeError("smoke selection drift")

    pair_bytes, input_bytes, smoke_bytes = jsonl(pair_rows), jsonl(input_rows), jsonl(smoke_rows)
    report = f"""# P1-v3 runtime/cost pilot v2 preflight freeze

The preflight freezes six synthetic pilot scenes, 18 story inputs, immutable stable-pair tables and exactly 108 whole-graph prompts. It also freezes 12 smoke calls: all P1–P6 prompts for `SYNPILOT004/full` (5 nodes) and `SYNPILOT006/ambiguous` (7 nodes). Smoke responses must be reused by the later full-108 run.

The runner uses GPT-5.4 Nano snapshot `gpt-5.4-nano-2026-03-17`, Structured Outputs, reasoning effort `none`, temperature 0, default service tier, no storage and 2,000 maximum output tokens. SDK retries are disabled. Only 429/5xx/connection/timeout failures may receive up to two logged application retries; parsed pair/quote/direction failures are terminal and receive no corrective prompt. The global ceiling is 120 provider attempts, pacing is 18 RPM and the hard internal cost cap remains USD 1.50.

The existing rate card is pinned, but the previous project-spend attestation is stale. A fresh balance attestation and separate live-authorization checkpoint are mandatory before smoke. This freeze called no API/model, ran no BOSS/bootstrap, generated no successor scene and accessed no historical cohort or final holdout.
""".encode("utf-8")
    materialized = [
        (ROOT / cfg["artifacts"]["pair_manifest"], pair_bytes),
        (ROOT / cfg["artifacts"]["input_manifest"], input_bytes),
        (ROOT / cfg["artifacts"]["smoke_manifest"], smoke_bytes),
        (ROOT / cfg["artifacts"]["report"], report),
    ]
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_preflight_audit.v1", "task": cfg["task"],
        "status": "preflight_frozen_live_execution_forbidden",
        "dependencies": [{"path": item["path"], "sha256": item["sha256"]} for item in cfg["dependencies"]]
                        + [{"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": digest(CONFIG)}],
        "implementation": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": digest(Path(__file__))},
        "counts": {"semantic_scenes": 6, "story_inputs": 18, "pair_manifests": 6,
                   "logical_calls": 108, "smoke_units": 2, "smoke_calls": 12,
                   "pair_judgments_if_completed": sum(len(row["pairs"]) for row in input_rows),
                   "prompt_bytes": sum(len(row["prompt"].encode("utf-8")) for row in input_rows),
                   "api_calls": 0, "boss_or_bootstrap_runs": 0},
        "smoke_call_ids": [row["call_id"] for row in smoke_rows],
        "retry_cache_budget": {"sdk_internal_retries": 0, "maximum_transport_retries_per_call": 2,
                               "maximum_total_provider_attempts": 120, "semantic_contract_retry": False,
                               "smoke_cache_reused_by_full": True, "pacing_rpm_cap": 18,
                               "hard_cost_cap_usd": 1.50, "fresh_balance_attestation_required": True,
                               "official_rate_reverification_required": True},
        "outputs": [{"path": path.relative_to(ROOT).as_posix(), "bytes": len(body), "sha256": sha256_hex(body)} for path, body in materialized],
        "evidence_boundary": cfg["evidence_boundary"], "authorization": cfg["authorization_after_freeze"],
        "verdict": {"exact_inputs_frozen": True, "exact_smoke_calls_frozen": True,
                    "runner_retry_cache_budget_frozen": True, "preflight_complete": True,
                    "live_smoke_authorized": False, "live_full_authorized": False,
                    "successor_generation_authorized": False, "final_holdout_access_authorized": False},
    }
    return pair_bytes, input_bytes, smoke_bytes, canonical_json_bytes(audit)+b"\n", report


def jsonl(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(line(row) for row in rows)


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args=parser.parse_args()
    built=build(); cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    paths=(ROOT/cfg["artifacts"]["pair_manifest"], ROOT/cfg["artifacts"]["input_manifest"],
           ROOT/cfg["artifacts"]["smoke_manifest"], ROOT/cfg["artifacts"]["preflight_audit"], ROOT/cfg["artifacts"]["report"])
    if args.check:
        for path,expected in zip(paths,built):
            if not path.exists() or path.read_bytes()!=expected: raise SystemExit(f"Mismatch: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 preflight reproduces byte-for-byte; live smoke remains forbidden"); return 0
    for path,body in zip(paths,built): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
    print("P1-v3 pilot v2 preflight frozen; live smoke remains forbidden"); return 0


if __name__ == "__main__": raise SystemExit(main())
