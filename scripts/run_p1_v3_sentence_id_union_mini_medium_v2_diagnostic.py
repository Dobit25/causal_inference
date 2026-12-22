"""Successor Mini-medium runner that omits the API-incompatible temperature field."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_p1_v3_sentence_id_union_mini_medium_diagnostic as engine

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load() -> tuple[dict, list[dict], dict]:
    engine.CONFIG = CONFIG
    cfg, inputs, auth = engine.load_frozen()
    if auth["successor_runner_sha256"] != sha(Path(__file__)):
        raise RuntimeError("successor runner drift")
    if cfg["model"]["temperature_parameter"] != "omitted_unsupported_with_medium":
        raise RuntimeError("temperature omission contract drift")
    return cfg, inputs, auth


def execute_without_temperature(cfg: dict, inputs: list[dict], call_limit: int) -> dict:
    """Reuse the frozen engine while removing only the rejected wire parameter."""
    import openai

    original_client = openai.OpenAI

    class ResponsesProxy:
        def __init__(self, inner):
            self._inner = inner

        def create(self, **kwargs):
            if kwargs.pop("temperature", None) != 0:
                raise RuntimeError("successor may omit only the registered temperature=0 field")
            return self._inner.create(**kwargs)

    class ClientProxy:
        def __init__(self, *args, **kwargs):
            self._inner = original_client(*args, **kwargs)
            self.responses = ResponsesProxy(self._inner.responses)

    openai.OpenAI = ClientProxy
    try:
        return engine.execute(cfg, inputs, call_limit)
    finally:
        openai.OpenAI = original_client


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("preflight", "smoke", "full"), default="preflight")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg, inputs, auth = load()
    smoke_ids = set(auth["smoke_call_ids"])

    if not args.execute:
        raw = engine.rows(ROOT / cfg["outputs"]["raw_calls"])
        completed = {row["call_id"] for row in raw if row["status"] in engine.FINAL_STATUSES}
        result = {"mode": "check" if args.check else "preflight", "stage": args.stage, "logical_inputs": 108,
                  "cached_final_responses": len(completed), "cached_smoke_responses": len(completed & smoke_ids),
                  "temperature_parameter_sent": False, "api_calls": 0}
        if args.check and (ROOT / cfg["outputs"]["smoke_audit"]).exists():
            result["smoke_status"] = engine.write_or_check_smoke(cfg, auth, check=True)["status"]
        print(json.dumps(result, indent=2))
        return 0
    if args.stage == "smoke":
        selected = [row for row in inputs if row["call_id"] in smoke_ids]
        result = execute_without_temperature(cfg, selected, 12)
        smoke = engine.write_or_check_smoke(cfg, auth)
        print(json.dumps({"execution": result, "smoke": smoke}, indent=2))
        if smoke["status"] != "PASS_SMOKE":
            raise SystemExit("smoke gate failed; full execution remains locked")
        return 0
    if args.stage == "full":
        smoke = engine.write_or_check_smoke(cfg, auth, check=True)
        if smoke["status"] != "PASS_SMOKE" or not auth["resume_after_smoke_authorized"]:
            raise RuntimeError("full execution is not authorized")
        result = execute_without_temperature(cfg, inputs, 96)
        if not result["ready_to_score"]:
            raise RuntimeError("full execution did not complete all 108 inputs")
        print(json.dumps(result, indent=2))
        return 0
    raise RuntimeError("preflight cannot make live calls")


if __name__ == "__main__":
    raise SystemExit(main())
