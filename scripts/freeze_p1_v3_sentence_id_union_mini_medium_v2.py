"""Freeze the API-compatible Mini-medium successor after the pre-inference 400."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import freeze_p1_v3_sentence_id_union_mini_medium as predecessor

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> dict[Path, bytes]:
    predecessor.CONFIG = CONFIG
    generated = predecessor.build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    out = cfg["outputs"]
    pre_path = ROOT / out["preflight_audit"]
    auth_path = ROOT / out["authorization"]
    pre = json.loads(generated[pre_path])
    auth = json.loads(generated[auth_path])
    incident_path = ROOT / cfg["design"]["predecessor_incident"]
    successor_path = ROOT / cfg["contract"]["successor_runner"]
    if not incident_path.is_file() or not successor_path.is_file():
        raise RuntimeError("successor incident/runner dependency missing")
    pre["schema_version"] = "fourgraph.p1_v3_sentence_id_union_mini_medium_preflight_audit.v2"
    pre["controlled_change"]["temperature_parameter"] = "omitted_due_to_pre_inference_400"
    pre["checks"].update({"predecessor_scientific_responses": 0, "predecessor_accounted_cost_usd": 0.0,
                          "fresh_successor_raw_cache": True})
    pre["dependencies"].extend([
        {"path": cfg["design"]["predecessor_incident"], "bytes": incident_path.stat().st_size, "sha256": sha(incident_path)},
        {"path": cfg["contract"]["successor_runner"], "bytes": successor_path.stat().st_size, "sha256": sha(successor_path)},
    ])
    pre["hashes"]["successor_runner"] = sha(successor_path)
    pre_body = encoded(pre)
    auth["schema_version"] = "fourgraph.p1_v3_sentence_id_union_mini_medium_live_authorization.v2"
    auth["authorization_scope"] = "exact_108_input_mini_medium_successor_omitting_temperature_only"
    auth["preflight_audit_sha256"] = hashlib.sha256(pre_body).hexdigest().upper()
    auth["successor_runner_sha256"] = sha(successor_path)
    auth["predecessor_incident_sha256"] = sha(incident_path)
    auth["temperature_parameter_sent"] = False
    return {pre_path: pre_body, auth_path: encoded(auth)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Mini-medium v2 freeze/preflight reproduce byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print(json.dumps({"status": "PASS_OFFLINE_PREFLIGHT", "successor": "v2", "artifacts": [str(path.relative_to(ROOT)) for path in generated], "api_calls": 0}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
