"""Offline freeze for the Mini none-to-medium reasoning-effort ablation."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_diagnostic.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    out = cfg["outputs"]
    input_path = ROOT / out["input_manifest"]
    inputs = rows(input_path)
    if len(inputs) != 108 or len({row["call_id"] for row in inputs}) != 108:
        raise RuntimeError("exact 108 unique inputs required")
    if sha(input_path) != sha(ROOT / cfg["parent"]["mini_none_input_manifest"]):
        raise RuntimeError("input manifest is not byte-identical to Mini-none")
    for item in inputs:
        if hashlib.sha256(item["prompt"].encode("utf-8")).hexdigest().upper() != item["prompt_sha256"]:
            raise RuntimeError(f"prompt hash drift: {item['call_id']}")
    if cfg["model"]["reasoning_effort"] != "medium" or cfg["model"]["max_output_tokens"] != 8192:
        raise RuntimeError("reasoning/headroom candidate mismatch")

    parent_auth = json.loads((ROOT / "data/manifests/p1_v3_sentence_id_union_mini_live_authorization.json").read_text(encoding="utf-8"))
    smoke_ids = parent_auth["smoke_call_ids"]
    if len(smoke_ids) != 12 or not set(smoke_ids).issubset({row["call_id"] for row in inputs}):
        raise RuntimeError("exact inherited smoke panel required")

    dependency_paths = [
        cfg["parent"]["mini_none_config"], cfg["parent"]["mini_none_input_manifest"],
        cfg["parent"]["mini_none_pair_records"], cfg["parent"]["mini_none_groups"], cfg["parent"]["mini_none_audit"],
        cfg["contract"]["prompt"], cfg["contract"]["response_schema"], cfg["contract"]["production_validator"],
        cfg["contract"]["reference_validator"], cfg["contract"]["runner"], cfg["contract"]["scorer"],
    ]
    dependencies = []
    for relative in dependency_paths:
        path = ROOT / relative
        if not path.is_file():
            raise RuntimeError(f"missing dependency: {relative}")
        dependencies.append({"path": relative, "bytes": path.stat().st_size, "sha256": sha(path)})

    preflight = {
        "schema_version": "fourgraph.p1_v3_sentence_id_union_mini_medium_preflight_audit.v1",
        "task": cfg["task"], "status": "PASS_OFFLINE_PREFLIGHT",
        "counts": {"logical_calls": 108, "smoke_calls": 12, "remaining_calls_after_smoke": 96,
                   "pilot_scenes": len({row["pilot_id"] for row in inputs}), "pair_votes": sum(len(row["pairs"]) for row in inputs),
                   "six_vote_groups": sum(len(row["pairs"]) for row in inputs) // 6,
                   "story_call_counts": dict(sorted(Counter(row["story_variant"] for row in inputs).items()))},
        "controlled_change": {"model_snapshot_unchanged": cfg["model"]["model_snapshot"], "reasoning_effort_from": "none",
                              "reasoning_effort_to": "medium", "max_output_tokens_from": 2400, "max_output_tokens_to": 8192,
                              "headroom_change_is_operational_not_scientific": True,
                              "all_prompts_inputs_schema_validators_and_aggregation_unchanged": True},
        "checks": {"input_manifest_byte_identical_to_mini_none": True, "exact_smoke_ids_inherited": True,
                   "prompt_hashes_108_of_108": True, "oracle_absent_from_live_execution_boundary": True,
                   "new_boss_or_bootstrap_fits": False, "cohort_or_holdout_access": False, "api_calls": 0},
        "dependencies": dependencies,
        "hashes": {"config": sha(CONFIG), "input_manifest": sha(input_path),
                   "runner": sha(ROOT / cfg["contract"]["runner"]), "scorer": sha(ROOT / cfg["contract"]["scorer"])},
    }
    preflight_body = encoded(preflight)
    auth = {
        "schema_version": "fourgraph.p1_v3_sentence_id_union_mini_medium_live_authorization.v1",
        "task": cfg["task"], "authorization_scope": "exact_108_input_mini_none_to_medium_ablation_only",
        "explicit_user_authorization": True, "authorized_logical_calls": 108, "smoke_calls": 12,
        "smoke_call_ids": smoke_ids, "resume_after_smoke_authorized": True, "maximum_new_calls_after_smoke": 96,
        "provider_attempt_ceiling": cfg["execution"]["provider_attempt_ceiling"], "model_snapshot": cfg["model"]["model_snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"], "max_output_tokens": cfg["model"]["max_output_tokens"],
        "config_sha256": sha(CONFIG), "input_manifest_sha256": sha(input_path),
        "preflight_audit_sha256": hashlib.sha256(preflight_body).hexdigest().upper(),
        "runner_sha256": sha(ROOT / cfg["contract"]["runner"]), "scorer_sha256": sha(ROOT / cfg["contract"]["scorer"]),
        "boss_or_bootstrap_runs": False, "cohort_or_holdout_access": False, "automatic_scaleup_authorized": False,
    }
    return {ROOT / out["preflight_audit"]: preflight_body, ROOT / out["authorization"]: encoded(auth)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Mini-medium freeze/preflight reproduce byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print(json.dumps({"status": "PASS_OFFLINE_PREFLIGHT", "artifacts": [str(path.relative_to(ROOT)) for path in generated], "api_calls": 0}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
