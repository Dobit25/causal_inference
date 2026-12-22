from __future__ import annotations

import argparse, hashlib, json, sys
from collections import Counter, defaultdict
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.p1_generation import scene_scm_record
from fourgraph.p1_stories import DIRECTIONAL_CLAUSE, SYMMETRIC_CLAUSE
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import validate_response_by_pair
from fourgraph.semantic_pair_rescoring import classify_six_votes
from fourgraph.successor_generation import allocate_role, generate_blueprint

CONFIG=ROOT/"configs/p1_v3_runtime_cost_pilot_v4_cause_effect.yaml"
IDENTITY=ROOT/"configs/p1_v3_runtime_cost_pilot_preflight.yaml"
INVENTORY=ROOT/"data/manifests/p1_v3_runtime_cost_pilot_inventory.jsonl"

def rows(path): return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x]
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()
def encoded(x): return canonical_json_bytes(x)+b"\n"
def encoded_rows(x): return b"".join(encoded(v) for v in x)
def spairs(r): return tuple(StablePair(x["pair_id"],x["A"],x["B"],x["node_A_id"],x["node_B_id"]) for x in r["pairs"])

def oracle_edges(selected):
    identity=yaml.safe_load(IDENTITY.read_text(encoding="utf-8"))["pilot_identity"]
    inventory={r["pilot_id"]:r for r in rows(INVENTORY)}
    marg={"node_count":{int(k):int(v) for k,v in identity["node_count"].items()},"primary_motif":identity["primary_motif"],
          "noise_family":identity["noise_family"],"query_stratum":identity["query_stratum"]}
    plans=allocate_role(role=identity["role"],namespace=identity["namespace"],scene_count=identity["scene_count"],
        scene_number_start=identity["scene_number_start"],master_seed=identity["master_seed"],marginals=marg)
    out={}
    for plan in plans:
        if plan.synthetic_id not in selected: continue
        bp,agreements=generate_blueprint(plan,master_seed=identity["master_seed"],edge_count_ranges={int(k):tuple(v) for k,v in identity["edge_count_range"].items()},
            minimum_unresolved_edges=identity["minimum_oracle_cpdag_unresolved_edges"],maximum_attempts=identity["maximum_attempts_per_scene"])
        if sha256_hex(canonical_json_bytes(scene_scm_record(bp)))!=inventory[plan.synthetic_id]["blueprint_sha256"] or agreements!=inventory[plan.synthetic_id]["task_solver_agreements"]:
            raise RuntimeError("oracle reconstruction drift")
        out[plan.synthetic_id]=set(bp.dag.directed)
    return out

def evidence_class(story,pair):
    for raw in story.split("."):
        sentence=raw.strip()
        if not sentence: continue
        sentence+="."
        d=DIRECTIONAL_CLAUSE.fullmatch(sentence)
        if d and {d.group("source"),d.group("target")}=={pair.node_a_alias,pair.node_b_alias}:
            direction="A_TO_B" if (d.group("source"),d.group("target"))==(pair.node_a_alias,pair.node_b_alias) else "B_TO_A"
            return "explicit_direction",direction
        s=SYMMETRIC_CLAUSE.fullmatch(sentence)
        if s and {s.group("left"),s.group("right")}=={pair.node_a_alias,pair.node_b_alias}:
            return "ambiguous_direct",None
    return "no_direct_evidence",None

def summarize(records):
    counts=Counter(r["agreement_class"] for r in records);published=[r for r in records if r["published_direction"] is not None]
    return {"agreement_class_counts":dict(sorted(counts.items())),"published_directions":len(published),
            "oracle_correct_published":sum(r["published_direction_correct"] is True for r in published),
            "published_accuracy":sum(r["published_direction_correct"] is True for r in published)/len(published) if published else None,
            "published_coverage":len(published)/len(records)}

def stratum_summary(records,field="evidence_class"):
    out={}
    for value in sorted({r[field] for r in records}):
        subset=[r for r in records if r[field]==value];pub=[r for r in subset if r["published_direction"] is not None]
        out[value]={"groups":len(subset),"agreement_classes":dict(sorted(Counter(r["agreement_class"] for r in subset).items())),
                    "published":len(pub),"oracle_correct":sum(r["published_direction_correct"] is True for r in pub),
                    "published_accuracy":sum(r["published_direction_correct"] is True for r in pub)/len(pub) if pub else None,
                    "abstention_or_incomplete_rate":1-len(pub)/len(subset)}
    return out

def build():
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));a=cfg["artifacts"]
    inputs=rows(ROOT/a["input_manifest"]);raw=rows(ROOT/a["raw_calls"]);baseline=rows(ROOT/cfg["parent"]["baseline_scores"])
    finals={}
    for r in raw:
        if r["status"].startswith("completed_"): finals[r["call_id"]]=r
    if len(inputs)!=108 or len(finals)!=108: raise RuntimeError("108 final responses required")
    truth=oracle_edges({r["pilot_id"] for r in inputs});grouped=defaultdict(list);pair_rows=[];invalid=Counter();statuses=Counter();clean=0
    for inp in inputs:
        parsed=json.loads(finals[inp["call_id"]]["raw_text"]);result=validate_response_by_pair(parsed,spairs(inp),inp["story"]);clean+=int(result["response_valid"])
        authored={x["pair_id"]:x for x in parsed["judgments"]};lookup={x["pair_id"]:x for x in inp["pairs"]}
        for pr in result["pairs"]:
            p=lookup[pr["pair_id"]]; authored_row=authored.get(pr["pair_id"],{});statuses[str(authored_row.get("status","MISSING"))]+=1
            if not pr["pair_valid"]:invalid[str(pr["invalid_reason"])]+=1
            rec={"schema_version":"fourgraph.p1_v3_pilot_v4_pair_judgment.v1","call_id":inp["call_id"],"pilot_id":inp["pilot_id"],
                 "story_variant":inp["story_variant"],"prompt_variant":inp["prompt_variant"],"pair_id":pr["pair_id"],
                 "node_A_id":p["node_A_id"],"node_B_id":p["node_B_id"],"model_status":authored_row.get("status"),
                 "pair_valid":pr["pair_valid"],"invalid_reason":pr["invalid_reason"],"direction":pr["direction"]}
            pair_rows.append(rec);grouped[(inp["pilot_id"],inp["story_variant"],pr["pair_id"])].append((rec,inp,p))
    agreements=[]
    for key,items in sorted(grouped.items()):
        items.sort(key=lambda x:x[0]["prompt_variant"]);votes=[x[0] for x in items];ag=classify_six_votes(votes);ex,inp,p=items[0]
        left,right=p["node_A_id"],p["node_B_id"];edges=truth[inp["pilot_id"]]
        oracle="A_TO_B" if (left,right) in edges else "B_TO_A" if (right,left) in edges else "nonedge"
        eclass,story_direction=evidence_class(inp["story"],StablePair(p["pair_id"],p["A"],p["B"],left,right));pub=ag["published_direction"]
        agreements.append({"schema_version":"fourgraph.p1_v3_pilot_v4_agreement_oracle_score.v1","pilot_id":inp["pilot_id"],
            "story_variant":inp["story_variant"],"pair_id":p["pair_id"],"node_A_id":left,"node_B_id":right,
            "evidence_class":eclass,"story_direction":story_direction,"oracle_relation":oracle,**ag,
            "published_direction_correct":None if pub is None else pub==oracle})
    base_map={(r["pilot_id"],r["story_variant"],r["pair_id"]):r for r in baseline};new_map={(r["pilot_id"],r["story_variant"],r["pair_id"]):r for r in agreements}
    if set(base_map)!=set(new_map):raise RuntimeError("paired universe mismatch")
    transitions=Counter(f"{base_map[k]['agreement_class']}->{new_map[k]['agreement_class']}" for k in sorted(new_map))
    # Attach evidence strata to baseline for fair paired summaries.
    baseline_enriched=[]
    for k,r in base_map.items(): baseline_enriched.append({**r,"evidence_class":new_map[k]["evidence_class"]})
    tokens={name:sum(int(r.get(name,0) or 0) for r in raw) for name in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")}
    audit={"schema_version":"fourgraph.p1_v3_pilot_v4_paired_comparison_audit.v1","task":"P1_V3_CAUSE_EFFECT_PAIRED_DIAGNOSTIC","status":"COMPLETE",
      "execution":{"logical_calls":108,"provider_attempts":len(raw),"transport_errors":sum(r["status"]=="provider_error" for r in raw),
                   "fully_clean_responses":clean,"responses_with_pair_invalidity":108-clean,"accounted_cost_usd":sum(float(r.get("accounted_cost_usd",0)) for r in raw),"tokens":tokens},
      "pair_level":{"total_judgments":len(pair_rows),"valid_judgments":sum(r["pair_valid"] for r in pair_rows),
                    "invalid_judgments":sum(not r["pair_valid"] for r in pair_rows),"model_status_counts":dict(sorted(statuses.items())),
                    "invalid_reason_counts":dict(sorted(invalid.items()))},
      "baseline":summarize(baseline_enriched),"successor":summarize(agreements),
      "baseline_by_evidence":stratum_summary(baseline_enriched),"successor_by_evidence":stratum_summary(agreements),
      "paired_transitions":dict(sorted(transitions.items())),
      "primary_interpretation":{"uncertain_count_baseline":sum(r["agreement_class"]=="uncertain" for r in baseline),
                                "uncertain_count_successor":sum(r["agreement_class"]=="uncertain" for r in agreements),
                                "incomplete_invalid_baseline":sum(r["agreement_class"]=="incomplete_invalid" for r in baseline),
                                "incomplete_invalid_successor":sum(r["agreement_class"]=="incomplete_invalid" for r in agreements),
                                "reduction_cannot_be_claimed_if_uncertain_moved_to_invalid":True},
      "boundaries":{"paired_pilot_diagnostic_not_independent_confirmation":True,"raw_baseline_not_modified":True,
                    "model_story_six_prompts_whole_graph_fixed":True,"only_output_contract_changed":True,
                    "boss_or_bootstrap_runs":0,"successor_scenes_generated":0,"final_holdout_accessed":False},
      "dependencies":[{"path":str((ROOT/a["input_manifest"]).relative_to(ROOT)).replace('\\','/'),"sha256":sha(ROOT/a["input_manifest"])},
                      {"path":str((ROOT/a["raw_calls"]).relative_to(ROOT)).replace('\\','/'),"sha256":sha(ROOT/a["raw_calls"]),"git_tracked":False},
                      {"path":cfg["parent"]["baseline_scores"],"sha256":sha(ROOT/cfg["parent"]["baseline_scores"])}]}
    b_exp=audit["baseline_by_evidence"]["explicit_direction"];n_exp=audit["successor_by_evidence"]["explicit_direction"]
    report=f"""# P1-v3 cause/effect paired diagnostic comparison

## Controlled change

The same 108 pilot inputs, GPT-5.4 Nano snapshot, stories, six query variants and whole-graph batching were retained. Only the model-authored output contract changed from A/B direction labels to public cause/effect extraction plus `NO_EVIDENCE` / `PROCESSING_UNCERTAIN`. This is a paired engineering diagnostic, not independent scientific confirmation.

## Results

- Baseline agreement: {audit['baseline']['agreement_class_counts']}.
- Successor agreement: {audit['successor']['agreement_class_counts']}.
- Explicit-direction story groups: baseline published {b_exp['published']}/{b_exp['groups']}; successor published {n_exp['published']}/{n_exp['groups']}.
- Successor published directions overall: {audit['successor']['published_directions']}/276; Oracle-correct {audit['successor']['oracle_correct_published']}/{audit['successor']['published_directions']}.
- Pair validity: {audit['pair_level']['valid_judgments']}/{audit['pair_level']['total_judgments']}; fully clean responses: {clean}/108.
- Model-authored statuses: {audit['pair_level']['model_status_counts']}.
- Cost: ${audit['execution']['accounted_cost_usd']:.6f}; tokens: {tokens}.

The raw uncertain count must not be interpreted alone: any movement from `uncertain` to `incomplete_invalid` is a detected extraction failure, not an improvement. Valid ambiguity/non-edge abstention and false-direction rates are reported separately in the audit.
""".encode()
    return {ROOT/a["pair_scores"]:encoded_rows(pair_rows),ROOT/a["agreement_scores"]:encoded_rows(agreements),ROOT/a["comparison_audit"]:encoded(audit),ROOT/a["report"]:report}

def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");args=p.parse_args();gen=build()
    if args.check:
        for path,body in gen.items():
            if not path.is_file() or path.read_bytes()!=body:raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("v4 paired comparison reproduces byte-for-byte; API calls=0")
    else:
        for path,body in gen.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
        a=json.loads(gen[next(p for p in gen if p.name.endswith('audit.json'))]);print(json.dumps({k:a[k] for k in ('execution','pair_level','baseline','successor','baseline_by_evidence','successor_by_evidence','primary_interpretation')},indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())
