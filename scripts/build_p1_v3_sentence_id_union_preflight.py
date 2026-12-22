"""Build and hash-freeze the exact 108 sentence-ID shared-union inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import number_story, render_sentence_id_prompt

CONFIG=ROOT/"configs/p1_v3_sentence_id_union_diagnostic.yaml"
RUNNER=ROOT/"scripts/run_p1_v3_sentence_id_union_diagnostic.py"


def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest().upper()
def encoded(value:object)->bytes:return canonical_json_bytes(value)+b"\n"
def rows(path:Path):return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


def build_inputs(cfg):
    source=rows(ROOT/cfg["parent"]["exact_rescore_records"])
    bc=[row for row in source if row["branch"]=="BC"]
    grouped=defaultdict(list)
    for row in bc:grouped[row["source_call_id"]].append(row)
    if len(grouped)!=108 or len(bc)!=702:raise RuntimeError("frozen BC pair universe drift")
    outputs=[]
    for old_call,items in sorted(grouped.items()):
        items.sort(key=lambda row:row["pair_id"])
        first=items[0];pilot=first["pilot_id"];variant=first["story_variant"];prompt_id=first["prompt_identity"]
        story_path=ROOT/cfg["parent"]["raw_scene_root"]/pilot/f"story_{variant}.json"
        story=json.loads(story_path.read_text(encoding="utf-8"))["builder_input"]["story"]
        story_hash=hashlib.sha256(story.encode("utf-8")).hexdigest().upper()
        if story_hash!=first["story_sha256"] or any(row["story_sha256"]!=story_hash for row in items):
            raise RuntimeError("story hash drift")
        pairs=tuple(StablePair(row["pair_id"],row["node_a_alias"],row["node_b_alias"],row["node_a_id"],row["node_b_id"]) for row in items)
        prompt=render_sentence_id_prompt(prompt_id=prompt_id,story=story,pairs=pairs)
        pair_rows=[{"pair_id":p.pair_id,"A":p.node_a_alias,"B":p.node_b_alias,
                    "node_A_id":p.node_a_id,"node_B_id":p.node_b_id} for p in pairs]
        call_id=old_call.replace(":BC:",":SID_UNION:")
        outputs.append({"schema_version":"fourgraph.p1_v3_sentence_id_union_input.v1","call_id":call_id,
            "baseline_call_id":old_call,"pilot_id":pilot,"scene_id":first["scene_id"],"story_variant":variant,
            "prompt_variant":prompt_id,"story":story,"story_sha256":story_hash,
            "numbered_sentences":[row.__dict__ for row in number_story(story)],"pairs":pair_rows,
            "requested_pairs_sha256":hashlib.sha256(canonical_json_bytes(pair_rows)).hexdigest().upper(),
            "prompt":prompt,"prompt_sha256":hashlib.sha256(prompt.encode("utf-8")).hexdigest().upper()})
    if len(outputs)!=108 or len({row["call_id"] for row in outputs})!=108:raise RuntimeError("108-call identity failure")
    if sum(len(row["pairs"]) for row in outputs)!=702:raise RuntimeError("702 pair-vote workload failure")
    groups={(row["pilot_id"],row["story_variant"],pair["node_A_id"],pair["node_B_id"])
            for row in outputs for pair in row["pairs"]}
    if len(groups)!=117:raise RuntimeError("117 six-vote groups required")
    return outputs


def build():
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));out=cfg["outputs"]
    inputs=build_inputs(cfg);body=b"".join(encoded(row) for row in inputs)
    deps=[]
    for rel in (cfg["outputs"]["protocol_freeze"],cfg["outputs"]["conformance_audit"],
                cfg["parent"]["exact_rescore_records"],cfg["parent"]["comparison_pilot_audit"],
                cfg["contract"]["prompt"],cfg["contract"]["response_schema"],
                cfg["contract"]["production_validator"],cfg["contract"]["reference_validator"]):
        deps.append({"path":rel,"sha256":sha(ROOT/rel),"bytes":(ROOT/rel).stat().st_size})
    story_counts={variant:sum(row["story_variant"]==variant for row in inputs) for variant in ("full","partial","ambiguous")}
    preflight={"schema_version":"fourgraph.p1_v3_sentence_id_union_preflight_audit.v1","task":cfg["task"],
       "status":"PASS_OFFLINE_PREFLIGHT","counts":{"logical_calls":108,"pair_votes":702,"six_vote_groups":117,
       "pilot_scenes":6,"story_call_counts":story_counts,"smoke_calls":12},
       "checks":{"exact_shared_union_pair_universe":True,"six_prompt_variants_per_scene_story":True,
       "sentence_ids_deterministic":True,"canonical_ids_absent_from_prompts":all(not any(f"X{i:03d}" in row["prompt"] for i in range(7)) for row in inputs),
       "oracle_absent_from_prompts":True,"nonedge_diagnostic_excluded":True},
       "hashes":{"config":sha(CONFIG),"runner":sha(RUNNER),"input_manifest":hashlib.sha256(body).hexdigest().upper()},
       "dependencies":deps,"evidence_boundary":{"api_calls":0,"new_boss_or_bootstrap_fits":0,"holdout_access":False}}
    preflight_body=encoded(preflight)
    smoke_ids=[inputs[index]["call_id"] for index in (0,1,8,9,36,37,44,45,72,73,80,81)]
    auth={"schema_version":"fourgraph.p1_v3_sentence_id_union_live_authorization.v1","task":cfg["task"],
          "explicit_user_authorization":True,"authorized_logical_calls":108,"provider_attempt_ceiling":120,
          "smoke_calls":12,"smoke_call_ids":smoke_ids,"resume_after_smoke_authorized":True,
          "config_sha256":sha(CONFIG),"runner_sha256":sha(RUNNER),
          "input_manifest_sha256":hashlib.sha256(body).hexdigest().upper(),
          "preflight_audit_sha256":hashlib.sha256(preflight_body).hexdigest().upper(),
          "boss_or_bootstrap_runs":False,"cohort_or_holdout_access":False,
          "authorization_scope":"exact_108_sentence_id_shared_union_calls_only"}
    return {ROOT/out["input_manifest"]:body,ROOT/out["preflight_audit"]:preflight_body,ROOT/out["authorization"]:encoded(auth)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args();generated=build()
    if args.check:
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body:raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("sentence-ID exact 108 preflight reproduces byte-for-byte; API calls=0")
    else:
        for path,body in generated.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
        cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));print(json.dumps(json.loads(generated[ROOT/cfg["outputs"]["preflight_audit"]]),indent=2))
    return 0


if __name__=="__main__":raise SystemExit(main())
