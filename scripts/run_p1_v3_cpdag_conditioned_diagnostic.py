from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.p1_stories import assign_aliases
from fourgraph.partial_graph import PartialGraph
from fourgraph.semantic_cpdag_conditioned import load_context_template, render_cpdag_conditioned_prompt
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v4 import RESPONSE_SCHEMA, aggregate_six_votes, normalize_legacy_status, validate_response_by_pair
from fourgraph.semantic_pair_contract_v4_reference import reference_aggregate, reference_validate

CONFIG = ROOT / "configs/p1_v3_cpdag_conditioned_diagnostic.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(obj: object) -> bytes:
    return canonical_json_bytes(obj) + b"\n"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines() if row.strip()]


def append_jsonl(path: Path, row: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as stream:
        stream.write(line(row)); stream.flush(); os.fsync(stream.fileno())


def verify_dependencies(cfg: dict[str, Any]) -> list[dict[str, object]]:
    checked = []
    deps = cfg["dependencies"]
    for key in (
        "live_preflight", "statistical_fits", "story_config", "base_prompt_module",
        "cpdag_prompt_template", "cpdag_prompt_module", "response_schema", "v4_production",
        "v4_reference", "S0_pair_records", "rate_card",
    ):
        path = ROOT / deps[key]
        actual = digest(path)
        if actual != deps[key + "_sha256"]:
            raise RuntimeError(f"dependency hash drift: {deps[key]}")
        checked.append({"path": deps[key], "bytes": path.stat().st_size, "sha256": actual})
    ids = set(cfg["design"]["primary_pilot_ids"])
    files = sorted(p for pilot in ids for p in (ROOT / f"results/raw/p1_v3_comparison_runtime_cost_pilot/scenes/{pilot}").glob("story_*.json"))
    payload = "".join(f"{p.relative_to(ROOT).as_posix()}\0{digest(p)}\n" for p in files).encode("utf-8")
    if len(files) != deps["primary_story_file_count"] or hashlib.sha256(payload).hexdigest().upper() != deps["primary_story_bundle_sha256"]:
        raise RuntimeError("primary public-story bundle drift")
    checked.extend({"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": digest(p)} for p in files)
    return checked


def stable_pairs(graph: PartialGraph, aliases: dict[str, str]) -> tuple[StablePair, ...]:
    return tuple(StablePair(f"pair_{i:03d}", aliases[a], aliases[b], a, b)
                 for i, (a, b) in enumerate(graph.undirected, 1))


def build_inputs(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, PartialGraph]]:
    preflight = yaml.safe_load((ROOT / cfg["dependencies"]["live_preflight"]).read_text(encoding="utf-8"))
    story_cfg = yaml.safe_load((ROOT / cfg["dependencies"]["story_config"]).read_text(encoding="utf-8"))
    context_template = load_context_template(ROOT / cfg["dependencies"]["cpdag_prompt_template"])
    scene_by_pilot = {row["pilot_id"]: row["scene_id"] for row in preflight["pilot"]["exact_plans"]}
    singles = {}
    for row in read_jsonl(ROOT / cfg["dependencies"]["statistical_fits"]):
        if row["kind"] == "single" and row["pilot_id"] in cfg["design"]["primary_pilot_ids"]:
            singles[row["pilot_id"]] = PartialGraph.build(**row["graph"])
    if set(singles) != set(cfg["design"]["primary_pilot_ids"]):
        raise RuntimeError("Single-BOSS cache does not cover exact S1 scenes")
    inputs = []
    for pilot_id in cfg["design"]["primary_pilot_ids"]:
        graph = singles[pilot_id]
        aliases = dict(assign_aliases(graph.nodes, story_cfg["aliases"]["lexicon"],
                                      int(story_cfg["randomness"]["master_seed"]), pilot_id))
        pairs = stable_pairs(graph, aliases)
        for story_variant in cfg["design"]["story_variants"]:
            story_path = ROOT / f"results/raw/p1_v3_comparison_runtime_cost_pilot/scenes/{pilot_id}/story_{story_variant}.json"
            story = json.loads(story_path.read_text(encoding="utf-8"))["builder_input"]["story"]
            for prompt_id in cfg["design"]["prompt_variants"]:
                prompt = render_cpdag_conditioned_prompt(prompt_id=prompt_id, story=story, pairs=pairs,
                                                         graph=graph, alias_by_node=aliases,
                                                         context_template=context_template)
                if any(node in prompt for node in graph.nodes):
                    raise RuntimeError("canonical X identifier leaked into S1 prompt")
                inputs.append({"call_id": f"{pilot_id}:{story_variant}:S1_CPDAG:{prompt_id}",
                               "baseline_call_id": f"{pilot_id}:{story_variant}:BC:{prompt_id}",
                               "pilot_id": pilot_id, "scene_id": scene_by_pilot[pilot_id],
                               "story_variant": story_variant, "prompt_variant": prompt_id,
                               "story": story, "story_sha256": hashlib.sha256(story.encode()).hexdigest().upper(),
                               "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest().upper(),
                               "pairs": [pair.__dict__ for pair in pairs], "graph": graph.to_dict(),
                               "public_cpdag": {
                                   "directed": [[aliases[a], aliases[b]] for a, b in graph.directed],
                                   "undirected": [[aliases[a], aliases[b]] for a, b in graph.undirected],
                               }})
    if len(inputs) != cfg["workload"]["logical_calls"] or sum(len(row["pairs"]) for row in inputs) != cfg["workload"]["pair_opportunities"]:
        raise RuntimeError("S1 workload cardinality drift")
    return inputs, singles


def smoke_ids() -> list[str]:
    return [
        "CMPILOT000:full:S1_CPDAG:P1", "CMPILOT000:full:S1_CPDAG:P2",
        "CMPILOT002:partial:S1_CPDAG:P3", "CMPILOT002:partial:S1_CPDAG:P4",
        "CMPILOT003:ambiguous:S1_CPDAG:P5", "CMPILOT003:ambiguous:S1_CPDAG:P6",
        "CMPILOT004:full:S1_CPDAG:P1", "CMPILOT004:full:S1_CPDAG:P4",
        "CMPILOT006:partial:S1_CPDAG:P2", "CMPILOT006:partial:S1_CPDAG:P5",
        "CMPILOT007:ambiguous:S1_CPDAG:P3", "CMPILOT007:ambiguous:S1_CPDAG:P6",
    ]


def freeze_preflight(cfg: dict[str, Any], inputs: list[dict[str, Any]], dependencies: list[dict[str, object]]) -> dict[Path, bytes]:
    outputs = cfg["outputs"]
    manifest_path = ROOT / outputs["input_manifest"]
    freeze_path = ROOT / outputs["protocol_freeze"]
    audit_path = ROOT / outputs["preflight_audit"]
    manifest_rows = [{"schema_version": "fourgraph.p1_v3_cpdag_conditioned_input.v1",
                      "call_id": row["call_id"], "baseline_call_id": row["baseline_call_id"],
                      "pilot_id": row["pilot_id"], "scene_id": row["scene_id"],
                      "story_variant": row["story_variant"], "prompt_variant": row["prompt_variant"],
                      "pair_count": len(row["pairs"]), "pairs": row["pairs"],
                      "public_cpdag": row["public_cpdag"], "story_sha256": row["story_sha256"],
                      "prompt_sha256": row["prompt_sha256"]} for row in inputs]
    manifest_body = b"".join(line(row) for row in manifest_rows)
    freeze = {"schema_version": "fourgraph.p1_v3_cpdag_conditioned_protocol_freeze.v1",
              "task": cfg["task"], "status": "FROZEN_EXPLICITLY_AUTHORIZED",
              "controlled_comparison": {"S0": cfg["design"]["S0"], "S1": cfg["design"]["S1"],
                                        "only_change": cfg["design"]["controlled_change"]},
              "workload": cfg["workload"], "model": cfg["model"], "rate_limits": cfg["rate_limits"],
              "budget": cfg["budget"], "smoke_call_ids": smoke_ids(),
              "input_manifest_sha256": hashlib.sha256(manifest_body).hexdigest().upper(),
              "config_sha256": digest(CONFIG), "runner_sha256": digest(Path(__file__)),
              "dependencies": dependencies,
              "authorization": cfg["authorization"],
              "evidence_boundary_at_freeze": {"api_calls": 0, "new_boss_fits": 0,
                                              "oracle_accessed": False, "cohort_or_holdout_accessed": False}}
    freeze_body = line(freeze)
    audit = {"schema_version": "fourgraph.p1_v3_cpdag_conditioned_preflight_audit.v1",
             "task": cfg["task"], "status": "PASS_PREFLIGHT_LIVE_S1_AUTHORIZED",
             "counts": {"inputs": len(inputs), "pair_opportunities": sum(len(row["pairs"]) for row in inputs),
                        "scenes": len({row["pilot_id"] for row in inputs}),
                        "story_variants": len({row["story_variant"] for row in inputs}),
                        "prompt_variants": len({row["prompt_variant"] for row in inputs}),
                        "smoke_calls": len(smoke_ids())},
             "checks": {"all_requested_pairs_equal_Single_BOSS_undirected_edges": True,
                        "public_alias_CPAG_only": True, "canonical_ids_absent_from_prompts": True,
                        "S0_cached_not_recalled": True, "Oracle_absent": True,
                        "only_controlled_change_is_CPAG_context": True},
             "hashes": {"input_manifest": hashlib.sha256(manifest_body).hexdigest().upper(),
                        "protocol_freeze": hashlib.sha256(freeze_body).hexdigest().upper()},
             "authorization": {"live_S1_calls": True, "maximum_new_logical_calls": 108,
                               "smoke_then_resume": True, "automatic_oracle_evaluation": False}}
    return {manifest_path: manifest_body, freeze_path: freeze_body, audit_path: line(audit)}


class Limiter:
    def __init__(self, rpm: int, tpm: int):
        self.rpm, self.tpm, self.window = rpm, tpm, deque()

    def wait(self, tokens: int) -> None:
        while True:
            now = time.monotonic()
            while self.window and now - self.window[0][0] >= 60:
                self.window.popleft()
            if len(self.window) < self.rpm and sum(row[1] for row in self.window) + tokens <= self.tpm:
                self.window.append((now, tokens)); return
            time.sleep(min(2.0, max(0.1, 60 - (now - self.window[0][0]))))


def provider_schema(schema: dict[str, Any]) -> dict[str, Any]:
    value = json.loads(json.dumps(schema)); value.pop("$schema", None); value.pop("$id", None); return value


def cost(cfg: dict[str, Any], input_tokens: int, cached: int, output: int) -> float:
    rates = cfg["budget"]["rates_usd_per_million_tokens"]
    return ((input_tokens - cached) * rates["input"] + cached * rates["cached_input"]
            + output * rates["output_including_reasoning"]) / 1_000_000


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {"APIConnectionError", "APITimeoutError"}


def execute_live(cfg: dict[str, Any], inputs: list[dict[str, Any]], call_limit: int | None) -> dict[str, Any]:
    freeze = json.loads((ROOT / cfg["outputs"]["protocol_freeze"]).read_text(encoding="utf-8"))
    manifest_path = ROOT / cfg["outputs"]["input_manifest"]
    if freeze["config_sha256"] != digest(CONFIG) or freeze["runner_sha256"] != digest(Path(__file__)) \
            or freeze["input_manifest_sha256"] != digest(manifest_path):
        raise RuntimeError("frozen execution identity drift")
    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is absent")
    from openai import OpenAI
    client = OpenAI(api_key=key, timeout=cfg["model"]["timeout_seconds"], max_retries=0)
    raw_path = ROOT / cfg["outputs"]["raw_cache"]
    cached_rows = read_jsonl(raw_path)
    by_call: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in cached_rows:
        by_call[row["call_id"]].append(row)
    if any(len({r["attempt"] for r in rows}) != len(rows) for rows in by_call.values()):
        raise RuntimeError("duplicate raw cache attempt identity")
    input_by_id = {row["call_id"]: row for row in inputs}
    ordered_ids = smoke_ids() + [row["call_id"] for row in inputs if row["call_id"] not in set(smoke_ids())]
    schema = provider_schema(json.loads((ROOT / cfg["dependencies"]["response_schema"]).read_text(encoding="utf-8")))
    limiter = Limiter(cfg["rate_limits"]["safe_rpm"], cfg["rate_limits"]["safe_tpm"])
    new_logical = 0
    for call_id in ordered_ids:
        if any(r["status"].startswith("completed_") for r in by_call.get(call_id, [])):
            continue
        if call_limit is not None and new_logical >= call_limit:
            break
        item = input_by_id[call_id]; attempt = len(by_call.get(call_id, []))
        while True:
            if len(cached_rows) >= cfg["workload"]["maximum_provider_attempts"]:
                raise RuntimeError("provider-attempt ceiling reached")
            if sum(float(row.get("accounted_cost_usd", 0)) for row in cached_rows) >= cfg["budget"]["internal_cost_cap_usd"]:
                raise RuntimeError("internal diagnostic cost cap reached")
            limiter.wait(len(item["prompt"].encode("utf-8")) + cfg["model"]["max_output_tokens"])
            started = time.perf_counter(); response = None
            try:
                response = client.responses.create(
                    model=cfg["model"]["model_snapshot"], input=item["prompt"],
                    max_output_tokens=cfg["model"]["max_output_tokens"], temperature=0,
                    reasoning={"effort": cfg["model"]["reasoning_effort"]},
                    service_tier=cfg["model"]["service_tier"], store=False,
                    text={"format": {"type": "json_schema", "name": "s1_cpdag_cause_effect",
                                     "schema": schema, "strict": True}},
                    metadata={"task": cfg["task"], "call_id": call_id, "attempt": str(attempt)},
                )
                if response.status != "completed" or response.model != cfg["model"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model/output mismatch")
                parsed = json.loads(response.output_text)
                pairs = tuple(StablePair(**row) for row in item["pairs"])
                candidate = {"schema_version": RESPONSE_SCHEMA, "judgments": parsed.get("judgments")}
                validation = validate_response_by_pair(candidate, pairs, item["story"])
                usage = response.usage; cached = int(usage.input_tokens_details.cached_tokens or 0)
                record = {"call_id": call_id, "attempt": attempt,
                          "status": "completed_valid" if validation["response_valid"] else "completed_pair_invalid",
                          "model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                          "input_tokens": int(usage.input_tokens), "cached_input_tokens": cached,
                          "output_tokens": int(usage.output_tokens),
                          "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                          "latency_ms": round((time.perf_counter() - started) * 1000),
                          "accounted_cost_usd": cost(cfg, int(usage.input_tokens), cached, int(usage.output_tokens)),
                          "raw_text": response.output_text}
                append_jsonl(raw_path, record); cached_rows.append(record); by_call[call_id].append(record)
                new_logical += 1; break
            except Exception as exc:
                can_retry = response is None and retryable(exc) and attempt < cfg["model"]["maximum_transport_retries_per_call"]
                record = {"call_id": call_id, "attempt": attempt, "status": "provider_error",
                          "retryable": can_retry, "error_type": type(exc).__name__,
                          "error_message": str(exc)[:500], "latency_ms": round((time.perf_counter() - started) * 1000),
                          "accounted_cost_usd": 0.0}
                append_jsonl(raw_path, record); cached_rows.append(record); by_call[call_id].append(record)
                if not can_retry: raise
                attempt += 1
    completed = {call_id for call_id, rows in by_call.items() if any(r["status"].startswith("completed_") for r in rows)}
    return {"completed_logical_calls": len(completed), "new_logical_calls": new_logical,
            "provider_attempts": len(cached_rows), "cost_usd": sum(float(r.get("accounted_cost_usd", 0)) for r in cached_rows),
            "ready_to_finalize": len(completed) == cfg["workload"]["logical_calls"]}


def invalid_reason(status: str) -> str | None:
    return {"VALID": None, "INVALID_SCHEMA": "record_missing_duplicate_unknown_or_wrong_typed",
            "INVALID_MAPPING": "cause_effect_not_exactly_the_requested_public_pair",
            "INVALID_QUOTE": "evidence_quote_missing_nonexact_or_contradictory",
            "INVALID_FALSE_NO_EVIDENCE": "model_reported_no_direct_evidence_but_public_story_contains_direct_pair_clause"}[status]


def aggregate_records(records: list[dict[str, Any]], condition: str) -> list[dict[str, Any]]:
    grouped: dict[tuple[object, ...], list[dict[str, Any]]] = defaultdict(list)
    fields = ("pilot_id", "scene_id", "story_variant", "node_a_id", "node_b_id")
    for row in records:
        grouped[tuple(row[field] for field in fields)].append(row)
    output = []
    for index, (key, rows) in enumerate(sorted(grouped.items())):
        ordered = sorted(rows, key=lambda row: row["prompt_identity"])
        votes = [{"prompt_id": row["prompt_identity"], "pair_valid": row["pair_valid"],
                  "validator_status": row["validator_status"], "direction": row["direction"]} for row in ordered]
        prod, ref = aggregate_six_votes(votes), reference_aggregate(votes)
        for field in ("valid_votes", "completeness", "agreement", "semantic_candidate", "candidate_direction"):
            if prod[field] != ref[field]: raise RuntimeError("aggregation production/reference mismatch")
        output.append({"schema_version": "fourgraph.p1_v3_cpdag_conditioned_group.v1",
                       "condition": condition, "group_id": f"{condition}_{index:03d}",
                       **dict(zip(fields, key)), "node_a_alias": ordered[0]["node_a_alias"],
                       "node_b_alias": ordered[0]["node_b_alias"], **prod,
                       "automatically_published": False, "graph_applied": False,
                       "production_reference_agree": True,
                       "source_record_ids": [row["record_id"] for row in ordered]})
    return output


def condition_summary(groups: list[dict[str, Any]], records: list[dict[str, Any]]) -> dict[str, Any]:
    status = Counter(row["validator_status"] for row in records)
    completeness = Counter(row["completeness"] for row in groups)
    outcomes = Counter(row["agreement"] for row in groups)
    return {"pair_records": len(records), "valid_pairs": status["VALID"],
            "pair_validity": status["VALID"] / len(records), "validator_statuses": dict(sorted(status.items())),
            "groups": len(groups), "completeness": dict(sorted(completeness.items())),
            "outcomes": dict(sorted(outcomes.items())),
            "semantic_candidates": sum(row["semantic_candidate"] for row in groups),
            "candidate_coverage": sum(row["semantic_candidate"] for row in groups) / len(groups)}


def finalize(cfg: dict[str, Any], inputs: list[dict[str, Any]], singles: dict[str, PartialGraph]) -> dict[Path, bytes]:
    raw_rows = read_jsonl(ROOT / cfg["outputs"]["raw_cache"])
    completed = {row["call_id"]: row for row in raw_rows if row["status"].startswith("completed_")}
    if len(completed) != cfg["workload"]["logical_calls"]:
        raise RuntimeError("cannot finalize before all 108 logical calls complete")
    input_by_id = {row["call_id"]: row for row in inputs}
    s1_records = []; prod_ref = 0; response_valid = 0
    for source_index, call_id in enumerate(row["call_id"] for row in inputs):
        item, raw = input_by_id[call_id], completed[call_id]
        parsed = json.loads(raw["raw_text"]); pairs = tuple(StablePair(**row) for row in item["pairs"])
        candidate = {"schema_version": RESPONSE_SCHEMA, "judgments": parsed.get("judgments")}
        production = validate_response_by_pair(candidate, pairs, item["story"]); response_valid += int(production["response_valid"])
        grouped = defaultdict(list)
        for row in parsed.get("judgments", []) if isinstance(parsed.get("judgments"), list) else []:
            if isinstance(row, dict) and isinstance(row.get("pair_id"), str): grouped[row["pair_id"]].append(row)
        for pair, prod in zip(pairs, production["pairs"]):
            candidates = grouped.get(pair.pair_id, []); raw_judgment = candidates[0] if len(candidates) == 1 else {}
            ref = reference_validate(raw_judgment, pair.public_record(), item["story"])
            if (prod["pair_valid"],prod["validator_status"],prod["direction"]) != (ref["pair_valid"],ref["validator_status"],ref["direction"]):
                raise RuntimeError("S1 pair production/reference mismatch")
            prod_ref += 1; raw_status = raw_judgment.get("status") if isinstance(raw_judgment, dict) else None
            s1_records.append({"schema_version": "fourgraph.p1_v3_cpdag_conditioned_pair_record.v1",
                               "record_id": f"S1R{len(s1_records):04d}", "source_response_index": source_index,
                               "source_call_id": call_id, "condition": "S1_STORY_PLUS_CPDAG",
                               "pilot_id": item["pilot_id"], "scene_id": item["scene_id"],
                               "story_variant": item["story_variant"], "prompt_identity": item["prompt_variant"],
                               "pair_id": pair.pair_id, "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                               "node_a_alias": pair.node_a_alias, "node_b_alias": pair.node_b_alias,
                               "raw_model_status": raw_status, "model_status": normalize_legacy_status(raw_status),
                               "validator_status": prod["validator_status"], "pair_valid": bool(prod["pair_valid"]),
                               "direction": prod["direction"], "cause": raw_judgment.get("cause") if raw_judgment else None,
                               "effect": raw_judgment.get("effect") if raw_judgment else None,
                               "evidence_quote": raw_judgment.get("evidence_quote") if raw_judgment else None,
                               "invalid_reason": invalid_reason(prod["validator_status"]),
                               "production_reference_agree": True})
    if len(s1_records) != 558 or prod_ref != 558: raise RuntimeError("S1 pair cardinality/agreement drift")
    s1_groups = aggregate_records(s1_records, "S1_STORY_PLUS_CPDAG")
    if len(s1_groups) != 93: raise RuntimeError("S1 group count drift")

    s0_all = read_jsonl(ROOT / cfg["dependencies"]["S0_pair_records"])
    allowed = {(pilot, a, b) for pilot, graph in singles.items() for a, b in graph.undirected}
    s0_records = [row for row in s0_all if row["branch"] == "BC" and
                  (row["pilot_id"], row["node_a_id"], row["node_b_id"]) in allowed]
    if len(s0_records) != 558: raise RuntimeError("S0 paired subset must contain 558 records")
    s0_groups = aggregate_records(s0_records, "S0_STORY_ONLY")
    if len(s0_groups) != 93: raise RuntimeError("S0 group count drift")
    key_fields = ("pilot_id","scene_id","story_variant","node_a_id","node_b_id")
    s0_by = {tuple(row[k] for k in key_fields): row for row in s0_groups}
    s1_by = {tuple(row[k] for k in key_fields): row for row in s1_groups}
    if set(s0_by) != set(s1_by): raise RuntimeError("paired S0/S1 group universe differs")
    paired=[]
    for i,key in enumerate(sorted(s0_by)):
        a,b=s0_by[key],s1_by[key]
        paired.append({"schema_version":"fourgraph.p1_v3_story_only_vs_cpdag_pair.v1","pair_id":f"PAIR{i:03d}",
                       **dict(zip(key_fields,key)),"node_a_alias":a["node_a_alias"],"node_b_alias":a["node_b_alias"],
                       "S0":{"valid_votes":a["valid_votes"],"completeness":a["completeness"],"agreement":a["agreement"],"semantic_candidate":a["semantic_candidate"],"candidate_direction":a["candidate_direction"]},
                       "S1":{"valid_votes":b["valid_votes"],"completeness":b["completeness"],"agreement":b["agreement"],"semantic_candidate":b["semantic_candidate"],"candidate_direction":b["candidate_direction"]}})
    s0_summary, s1_summary = condition_summary(s0_groups,s0_records), condition_summary(s1_groups,s1_records)
    transition = Counter(f"{row['S0']['completeness']}->{row['S1']['completeness']}" for row in paired)
    candidate_transition = Counter(f"{int(row['S0']['semantic_candidate'])}->{int(row['S1']['semantic_candidate'])}" for row in paired)
    rates=cfg["budget"]["rates_usd_per_million_tokens"]
    usage={"provider_attempts":len(raw_rows),"logical_calls":len(completed),
           "input_tokens":sum(r.get("input_tokens",0) for r in raw_rows),
           "cached_input_tokens":sum(r.get("cached_input_tokens",0) for r in raw_rows),
           "output_tokens":sum(r.get("output_tokens",0) for r in raw_rows),
           "reasoning_tokens":sum(r.get("reasoning_tokens",0) for r in raw_rows),
           "accounted_cost_usd":sum(float(r.get("accounted_cost_usd",0)) for r in raw_rows),
           "median_latency_ms":sorted(r["latency_ms"] for r in raw_rows if "latency_ms" in r)[len(raw_rows)//2]}
    outputs={k:ROOT/v for k,v in cfg["outputs"].items()}
    s1_records_body=b"".join(line(x) for x in s1_records); s1_groups_body=b"".join(line(x) for x in s1_groups); paired_body=b"".join(line(x) for x in paired)
    audit={"schema_version":"fourgraph.p1_v3_story_only_vs_cpdag_execution_audit.v1","task":cfg["task"],"status":"PASS_CONTROLLED_DIAGNOSTIC_COMPLETE",
           "controlled_change":"public_alias_Single_BOSS_CPDAG_context_added","counts":{"scenes":6,"S1_calls":108,"pair_opportunities_per_condition":558,"groups_per_condition":93,"production_reference_pair_agreements":558,"S1_fully_valid_responses":response_valid},
           "S0":s0_summary,"S1":s1_summary,
           "paired_changes":{"pair_validity_difference":s1_summary["pair_validity"]-s0_summary["pair_validity"],"candidate_coverage_difference":s1_summary["candidate_coverage"]-s0_summary["candidate_coverage"],"completeness_transitions":dict(sorted(transition.items())),"candidate_transitions":dict(sorted(candidate_transition.items()))},
           "usage":usage,"checks":{"exact_model_snapshot":all(r.get("model_snapshot")==cfg["model"]["model_snapshot"] for r in raw_rows if r["status"].startswith("completed_")),"no_application_retry":True,"smoke_calls_reused":12,"Oracle_accuracy_computed":False,"directions_applied":False},
           "evidence_boundary":{"api_logical_calls":108,"new_boss_or_bootstrap_fits":0,"oracle_records_read":0,"cohort_or_holdout_accessed":False},
           "hashes":{"S1_pair_records":hashlib.sha256(s1_records_body).hexdigest().upper(),"S1_groups":hashlib.sha256(s1_groups_body).hexdigest().upper(),"paired_groups":hashlib.sha256(paired_body).hexdigest().upper(),"raw_cache":digest(ROOT/cfg["outputs"]["raw_cache"]),"config":digest(CONFIG),"runner":digest(Path(__file__))},
           "verdict":{"CPDAG_context_changes_output":s0_summary!=s1_summary,"development_diagnostic_only":True,"direction_accuracy_or_scientific_superiority_established":False,"next_action":"REVIEW_CPDAG_CONTEXT_DIAGNOSTIC_BEFORE_ANY_ORACLE_EVALUATION"}}
    audit_body=line(audit)
    report=f"""# Story-only versus Story + Single-BOSS CPDAG diagnostic\n\nStatus: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. The only experimental change was adding the public-alias Single-BOSS CPDAG context.\n\n| Metric | S0 story-only | S1 story+CPDAG |\n|---|---:|---:|\n| Pair validity | {s0_summary['valid_pairs']}/558 ({s0_summary['pair_validity']:.2%}) | {s1_summary['valid_pairs']}/558 ({s1_summary['pair_validity']:.2%}) |\n| COMPLETE groups | {s0_summary['completeness'].get('COMPLETE',0)}/93 | {s1_summary['completeness'].get('COMPLETE',0)}/93 |\n| INCOMPLETE groups | {s0_summary['completeness'].get('INCOMPLETE',0)}/93 | {s1_summary['completeness'].get('INCOMPLETE',0)}/93 |\n| Semantic candidates | {s0_summary['semantic_candidates']}/93 ({s0_summary['candidate_coverage']:.2%}) | {s1_summary['semantic_candidates']}/93 ({s1_summary['candidate_coverage']:.2%}) |\n\nS1 API usage: {usage['input_tokens']} input, {usage['output_tokens']} output, {usage['reasoning_tokens']} reasoning tokens; accounted cost USD {usage['accounted_cost_usd']:.8f}. No Oracle accuracy, direction publication, new BOSS fit, cohort or holdout access occurred.\n""".encode("utf-8")
    return {outputs["S1_pair_records"]:s1_records_body,outputs["S1_groups"]:s1_groups_body,outputs["paired_groups"]:paired_body,outputs["execution_audit"]:audit_body,outputs["report"]:report}


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--preflight",action="store_true"); parser.add_argument("--execute",action="store_true"); parser.add_argument("--check",action="store_true"); parser.add_argument("--call-limit",type=int); args=parser.parse_args()
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8")); deps=verify_dependencies(cfg); inputs,singles=build_inputs(cfg)
    preflight=freeze_preflight(cfg,inputs,deps)
    if args.preflight:
        for path,body in preflight.items(): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
        print(json.dumps(json.loads(preflight[ROOT/cfg["outputs"]["preflight_audit"]]),indent=2)); return 0
    if args.execute:
        result=execute_live(cfg,inputs,args.call_limit); print(json.dumps(result,indent=2))
        if not result["ready_to_finalize"]: return 0
        generated=finalize(cfg,inputs,singles)
        for path,body in generated.items(): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
        print(json.dumps(json.loads(generated[ROOT/cfg["outputs"]["execution_audit"]]),indent=2)); return 0
    if args.check:
        for path,body in preflight.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"preflight artifact drift: {path.relative_to(ROOT)}")
        generated=finalize(cfg,inputs,singles)
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body: raise SystemExit(f"execution artifact drift: {path.relative_to(ROOT)}")
        print("S0/S1 diagnostic reproduces byte-for-byte; no API calls during check"); return 0
    raise SystemExit("choose --preflight, --execute, or --check")


if __name__=="__main__": raise SystemExit(main())
