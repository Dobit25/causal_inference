"""Offline freeze for Nano-medium on the exact 108-input factorial matrix."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import freeze_p1_v3_sentence_id_union_mini_medium as base

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_nano_medium_diagnostic.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> dict[Path, bytes]:
    base.CONFIG = CONFIG
    generated = base.build()
    import yaml
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); out = cfg["outputs"]
    pre_path = ROOT/out["preflight_audit"]; auth_path = ROOT/out["authorization"]
    pre = json.loads(generated[pre_path]); auth = json.loads(generated[auth_path])
    successor = ROOT/cfg["contract"]["successor_runner"]
    mini_medium_audit = ROOT/cfg["parent"]["mini_medium_audit"]
    if not successor.is_file() or not mini_medium_audit.is_file(): raise RuntimeError("comparison dependencies missing")
    pre["schema_version"] = "fourgraph.p1_v3_sentence_id_union_nano_medium_preflight_audit.v1"
    pre["controlled_change"] = {"primary_from_model": "gpt-5.4-mini-2026-03-17", "primary_to_model": cfg["model"]["model_snapshot"],
                                "reasoning_effort_fixed": "medium", "max_output_tokens_fixed": 8192,
                                "temperature_parameter_sent": False,
                                "all_prompts_inputs_schema_validators_and_aggregation_unchanged": True}
    pre["dependencies"].extend([
        {"path": cfg["contract"]["successor_runner"], "bytes": successor.stat().st_size, "sha256": sha(successor)},
        {"path": cfg["parent"]["mini_medium_audit"], "bytes": mini_medium_audit.stat().st_size, "sha256": sha(mini_medium_audit)},
    ])
    pre["hashes"]["successor_runner"] = sha(successor)
    pre_body = encoded(pre)
    auth["schema_version"] = "fourgraph.p1_v3_sentence_id_union_nano_medium_live_authorization.v1"
    auth["authorization_scope"] = "exact_108_input_nano_medium_factorial_cell_only"
    auth["model_snapshot"] = cfg["model"]["model_snapshot"]
    auth["reasoning_effort"] = "medium"; auth["max_output_tokens"] = 8192
    auth["temperature_parameter_sent"] = False
    auth["preflight_audit_sha256"] = hashlib.sha256(pre_body).hexdigest().upper()
    auth["successor_runner_sha256"] = sha(successor)
    return {pre_path: pre_body, auth_path: encoded(auth)}


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--check",action="store_true"); args=parser.parse_args(); generated=build()
    if args.check:
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Nano-medium freeze/preflight reproduce byte-for-byte; API calls=0"); return 0
    for path,body in generated.items(): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
    print(json.dumps({"status":"PASS_OFFLINE_PREFLIGHT","artifacts":[str(path.relative_to(ROOT)) for path in generated],"api_calls":0},indent=2)); return 0


if __name__=="__main__": raise SystemExit(main())
