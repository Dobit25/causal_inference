"""Run the one-call provider preflight for Nano-medium calibration look 120.

This deliberately uses only a synthetic seven-node/21-pair prompt.  It never
loads a study scene, Oracle artifact, holdout artifact, or semantic cache.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from openai import OpenAI
import openai

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_production_runner.yaml"
PARENT_AUDIT = ROOT / "data/manifests/p1_v3_nano_medium_calibration_look120_statistical_execution_audit.json"
PROMPT_PATH = ROOT / "prompts/p1_semantic_sentence_ids_v1.md"
SCHEMA_PATH = ROOT / "schemas/semantic_sentence_id_response_v1.schema.json"
ENV_LOCK = ROOT / "configs/p1_v3_nano_medium_calibration_provider_environment_lock.yaml"
OUT = ROOT / "data/manifests/p1_v3_nano_medium_calibration_look120_provider_preflight.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def build_prompt() -> str:
    aliases = ["Amber index", "Beryl index", "Cobalt index", "Dahlia index", "Ember index", "Fallow index", "Grove index"]
    sentences = [
        "This synthetic preflight story contains seven measured quantities: " + ", ".join(aliases) + ".",
        "Changes in Amber index directly influence Beryl index.",
        "Changes in Beryl index directly influence Cobalt index.",
        "Changes in Cobalt index directly influence Dahlia index.",
        "Changes in Dahlia index directly influence Ember index.",
        "Changes in Ember index directly influence Fallow index.",
        "Changes in Fallow index directly influence Grove index.",
    ]
    numbered = "\n".join(f"[S{i:03d}] {text}" for i, text in enumerate(sentences, 1))
    pairs = []
    index = 1
    for i, left in enumerate(aliases):
        for j in range(i + 1, len(aliases)):
            pairs.append({"pair_id": f"pair_{index:02d}", "node_a_alias": left, "node_b_alias": aliases[j]})
            index += 1
    return (
        PROMPT_PATH.read_text(encoding="utf-8")
        + "\n\nQUERY VARIANT P1:\nInspect node_a before node_b and identify direct cause/effect evidence.\n\n"
        + "NUMBERED PUBLIC STORY:\n" + numbered
        + "\n\nSTABLE REQUESTED PAIRS:\n"
        + json.dumps(pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    )


def main() -> int:
    if openai.__version__ != "3.6.0":
        raise RuntimeError(f"pinned OpenAI SDK drift: expected 3.6.0, got {openai.__version__}")
    parent = json.loads(PARENT_AUDIT.read_text(encoding="utf-8"))
    if parent.get("status") != "PASS_STATISTICAL_PARENT_COMPLETE":
        raise RuntimeError("statistical parent audit is not PASS")
    if parent.get("semantic_api_calls") != 0 or parent.get("oracle_access") or parent.get("holdout_access"):
        raise RuntimeError("parent boundary is not clean")
    env_file = ROOT / ".env"
    if env_file.is_file() and not os.environ.get("OPENAI_API_KEY"):
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENAI_API_KEY="):
                os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    prompt = build_prompt()
    started = time.perf_counter()
    try:
        client = OpenAI(api_key=key, max_retries=0)
        response = client.responses.create(
            model="gpt-5.4-nano-2026-03-17",
            input=prompt,
            reasoning={"effort": "medium"},
            max_output_tokens=8192,
            service_tier="default",
            store=False,
            text={"format": {"type": "json_schema", "name": "semantic_sentence_id_response_v1", "schema": schema, "strict": True}},
            metadata={"task": "P1_V3_NANO_MEDIUM_CALIBRATION_PROVIDER_PREFLIGHT", "study_execution": "false"},
        )
        usage = response.usage
        raw_text = response.output_text or ""
        json.loads(raw_text)
        record = {
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_provider_preflight.v1",
            "status": "PASS" if response.status == "completed" and raw_text else "FAIL",
            "study_execution": False,
            "study_scenes_loaded": 0,
            "model": response.model,
            "requested_model": "gpt-5.4-nano-2026-03-17",
            "python_version": __import__("sys").version.split()[0],
            "python_executable": __import__("sys").executable,
            "openai_sdk_version": openai.__version__,
            "environment_lock_sha256": sha(ENV_LOCK),
            "reasoning_effort": "medium",
            "max_output_tokens": 8192,
            "truncation": "disabled",
            "prompt_sha256": sha(PROMPT_PATH),
            "schema_sha256": sha(SCHEMA_PATH),
            "prompt_render_sha256": hashlib.sha256(prompt.encode()).hexdigest().upper(),
            "worst_case_nodes": 7,
            "worst_case_pairs": 21,
            "input_tokens": int(usage.input_tokens),
            "output_tokens": int(usage.output_tokens),
            "reasoning_tokens": int(getattr(getattr(usage, "output_tokens_details", None), "reasoning_tokens", 0) or 0),
            "total_tokens": int(getattr(usage, "total_tokens", usage.input_tokens + usage.output_tokens)),
            "request_id": getattr(response, "_request_id", None),
            "response_status": response.status,
            "response_sha256": hashlib.sha256(raw_text.encode()).hexdigest().upper(),
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "context_limit_check": "provider_completed_without_truncation",
            "oracle_access": False,
            "holdout_access": False,
            "semantic_calls_after_preflight": 0,
        }
    except Exception as exc:
        record = {
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_provider_preflight.v1",
            "status": "FAIL",
            "study_execution": False,
            "study_scenes_loaded": 0,
            "requested_model": "gpt-5.4-nano-2026-03-17",
            "python_version": __import__("sys").version.split()[0],
            "python_executable": __import__("sys").executable,
            "openai_sdk_version": openai.__version__,
            "environment_lock_sha256": sha(ENV_LOCK),
            "reasoning_effort": "medium",
            "max_output_tokens": 8192,
            "truncation": "disabled",
            "prompt_sha256": sha(PROMPT_PATH),
            "schema_sha256": sha(SCHEMA_PATH),
            "worst_case_nodes": 7,
            "worst_case_pairs": 21,
            "error_type": type(exc).__name__,
            "error_message": str(exc)[:1000],
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "oracle_access": False,
            "holdout_access": False,
            "semantic_calls_after_preflight": 0,
        }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(canonical(record))
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0 if record["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
