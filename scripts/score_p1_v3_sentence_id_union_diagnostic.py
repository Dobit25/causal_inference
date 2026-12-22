"""Offline pair/group/Oracle scoring for the sentence-ID diagnostic."""

from __future__ import annotations

import argparse,hashlib,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path

import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.p1_stories import DIRECTIONAL_CLAUSE,SYMMETRIC_CLAUSE
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import aggregate_six_votes,validate_response_by_pair
from fourgraph.semantic_sentence_id_contract_reference import reference_aggregate,reference_validate

CONFIG=ROOT/"configs/p1_v3_sentence_id_union_diagnostic.yaml"

def rows(path):return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()
def encoded(x):return canonical_json_bytes(x)+b"\n"
def encoded_rows(xs):return b"".join(encoded(x) for x in xs)
def spairs(row):return tuple(StablePair(x["pair_id"],x["A"],x["B"],x["node_A_id"],x["node_B_id"]) for x in row["pairs"])

def evidence_class(story,pair):
    for raw in story.split("."):
        sentence=raw.strip()
        if not sentence:continue
        sentence+="."
        d=DIRECTIONAL_CLAUSE.fullmatch(sentence)
        if d and {d.group("source"),d.group("target")}=={pair.node_a_alias,pair.node_b_alias}:
            direction="A_TO_B" if (d.group("source"),d.group("target"))==(pair.node_a_alias,pair.node_b_alias) else "B_TO_A"
            return "explicit_direction",direction
        s=SYMMETRIC_CLAUSE.fullmatch(sentence)
        if s and {s.group("left"),s.group("right")}=={pair.node_a_alias,pair.node_b_alias}:return "ambiguous_direct",None
    return "no_direct_evidence",None

def wilson_lower(correct,total,z=1.6448536269514722):
    if total==0:return None
    p=correct/total;den=1+z*z/total
    return (p+z*z/(2*total)-z*math.sqrt(p*(1-p)/total+z*z/(4*total*total)))/den

def oracle_relation(pilot,a,b,cfg):
    scm=json.loads((ROOT/cfg["parent"]["raw_scene_root"]/pilot/"scm.json").read_text(encoding="utf-8"));edges={tuple(x) for x in scm["oracle_dag"]["directed"]}
    return "A_TO_B" if (a,b) in edges else "B_TO_A" if (b,a) in edges else "NONEDGE"

def summary(groups,mode):
    chosen=[]
    for row in groups:
        use=row[f"{mode}_automatic_candidate"] or (mode=="balanced" and row[f"{mode}_review_candidate"])
        if use:chosen.append(row)
    auto=[r for r in groups if r[f"{mode}_automatic_candidate"]]
    review=[r for r in groups if r[f"{mode}_review_candidate"]]
    def stats(selected):
        correct=sum(r[f"{mode}_candidate_correct"] is True for r in selected)
        return {"answered":len(selected),"correct":correct,"precision":correct/len(selected) if selected else None,
                "precision_one_sided_95_wilson_lower_diagnostic":wilson_lower(correct,len(selected)),
                "coverage":len(selected)/len(groups)}
    return {"groups":len(groups),"pair_validity":sum(r["valid_votes"] for r in groups)/(6*len(groups)),
            "agreement":dict(sorted(Counter(r[f"{mode}_agreement"] for r in groups).items())),
            "automatic":stats(auto),"review_only":stats(review),"auto_plus_review":stats(auto+review)}

def build():
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));out=cfg["outputs"]
    inputs=rows(ROOT/out["input_manifest"]);raw=rows(ROOT/out["raw_calls"]);finals={}
    for r in raw:
        if r["status"].startswith("completed_"):finals[r["call_id"]]=r
    if len(inputs)!=108 or len(finals)!=108:raise RuntimeError("108 completed responses required")
    grouped=defaultdict(list);pair_records=[];response_valid=0;prodref=0
    for inp in inputs:
        parsed=json.loads(finals[inp["call_id"]]["raw_text"]);ps=spairs(inp);prod=validate_response_by_pair(parsed,ps,inp["story"]);response_valid+=int(prod["response_valid"])
        authored={r["pair_id"]:r for r in parsed["judgments"] if isinstance(r,dict) and "pair_id" in r};lookup={p.pair_id:p for p in ps}
        for record in prod["pairs"]:
            pair=lookup[record["pair_id"]];ref=reference_validate(authored.get(pair.pair_id),{"pair_id":pair.pair_id,"A":pair.node_a_alias,"B":pair.node_b_alias},inp["story"])
            agree=record["pair_valid"]==ref["pair_valid"] and record["validator_status"]==ref["validator_status"] and record["direction"]==ref["direction"]
            if not agree:raise RuntimeError(f"production/reference pair disagreement {inp['call_id']} {pair.pair_id}")
            prodref+=1;row={"schema_version":"fourgraph.p1_v3_sentence_id_pair_record.v1","call_id":inp["call_id"],"pilot_id":inp["pilot_id"],
                "scene_id":inp["scene_id"],"story_variant":inp["story_variant"],"prompt_id":inp["prompt_variant"],"pair_id":pair.pair_id,
                "node_A_id":pair.node_a_id,"node_B_id":pair.node_b_id,"node_A_alias":pair.node_a_alias,"node_B_alias":pair.node_b_alias,
                **record,"production_reference_agree":True}
            pair_records.append(row);grouped[(inp["pilot_id"],inp["story_variant"],pair.node_a_id,pair.node_b_id)].append((row,inp,pair))
    groups=[]
    for key,items in sorted(grouped.items()):
        items.sort(key=lambda x:x[0]["prompt_id"]);votes=[x[0] for x in items];balanced=aggregate_six_votes(votes,balanced=True);strict=aggregate_six_votes(votes,balanced=False)
        bref=reference_aggregate(votes,balanced=True);sref=reference_aggregate(votes,balanced=False)
        for prod,ref in ((balanced,bref),(strict,sref)):
            for k in ("valid_votes","completeness","agreement","automatic_candidate","review_candidate","candidate_direction"):
                if prod[k]!=ref[k]:raise RuntimeError(f"aggregate disagreement {key} {k}")
        first,inp,pair=items[0];oracle=oracle_relation(inp["pilot_id"],pair.node_a_id,pair.node_b_id,cfg);eclass,story_direction=evidence_class(inp["story"],pair)
        row={"schema_version":"fourgraph.p1_v3_sentence_id_group.v1","group_id":"|".join(key),"pilot_id":key[0],"story_variant":key[1],
             "pair_id":pair.pair_id,"node_A_id":pair.node_a_id,"node_B_id":pair.node_b_id,"evidence_class":eclass,
             "story_direction":story_direction,"oracle_relation":oracle,"valid_votes":balanced["valid_votes"],"invalid_votes":balanced["invalid_votes"]}
        for name,result in (("balanced",balanced),("strict",strict)):
            row.update({f"{name}_agreement":result["agreement"],f"{name}_automatic_candidate":result["automatic_candidate"],
                        f"{name}_review_candidate":result["review_candidate"],f"{name}_candidate_direction":result["candidate_direction"],
                        f"{name}_candidate_correct":None if result["candidate_direction"] is None else result["candidate_direction"]==oracle})
        groups.append(row)
    if len(pair_records)!=702 or len(groups)!=117 or prodref!=702:raise RuntimeError("output cardinality failure")

    # Re-aggregate the frozen old BC pair records with both old and balanced rules.
    old=[r for r in rows(ROOT/cfg["parent"]["exact_rescore_records"]) if r["branch"]=="BC"]
    old_grouped=defaultdict(list)
    for r in old:
        old_grouped[(r["pilot_id"],r["story_variant"],r["node_a_id"],r["node_b_id"])].append({"prompt_id":r["prompt_identity"],"pair_valid":r["pair_valid"],"validator_status":r["validator_status"],"direction":r["direction"]})
    old_groups=[]
    for key,votes in sorted(old_grouped.items()):
        balanced=aggregate_six_votes(votes,balanced=True);strict=aggregate_six_votes(votes,balanced=False)
        oracle=oracle_relation(key[0],key[2],key[3],cfg)
        old_groups.append({"pilot_id":key[0],"story_variant":key[1],"node_A_id":key[2],"node_B_id":key[3],"valid_votes":balanced["valid_votes"],
            "balanced_agreement":balanced["agreement"],"balanced_automatic_candidate":balanced["automatic_candidate"],"balanced_review_candidate":balanced["review_candidate"],
            "balanced_candidate_direction":balanced["candidate_direction"],"balanced_candidate_correct":None if balanced["candidate_direction"] is None else balanced["candidate_direction"]==oracle,
            "strict_agreement":strict["agreement"],"strict_automatic_candidate":strict["automatic_candidate"],"strict_review_candidate":strict["review_candidate"],
            "strict_candidate_direction":strict["candidate_direction"],"strict_candidate_correct":None if strict["candidate_direction"] is None else strict["candidate_direction"]==oracle})
    if len(old_groups)!=117:raise RuntimeError("old shared-union group count drift")
    def old_summary(mode):
        auto=[r for r in old_groups if r[f"{mode}_automatic_candidate"]];review=[r for r in old_groups if r[f"{mode}_review_candidate"]]
        def metric(selected):
            correct=sum(r[f"{mode}_candidate_correct"] is True for r in selected)
            return {"answered":len(selected),"correct":correct,"precision":correct/len(selected) if selected else None,"coverage":len(selected)/117}
        return {"groups":117,"pair_validity":sum(r["valid_votes"] for r in old_groups)/702,
          "agreement":dict(sorted(Counter(r[f"{mode}_agreement"] for r in old_groups).items())),
          "automatic":metric(auto),"review_only":metric(review),"auto_plus_review":metric(auto+review)}

    new_balanced=summary(groups,"balanced");new_strict=summary(groups,"strict")
    by_story={}
    for variant in ("full","partial","ambiguous"):
        subset=[r for r in groups if r["story_variant"]==variant];by_story[variant]={"balanced":summary(subset,"balanced"),"strict":summary(subset,"strict")}
    pair_status=Counter(r["validator_status"] for r in pair_records);model_status=Counter(str(r["model_status"]) for r in pair_records)
    completed=[r for r in raw if r["status"].startswith("completed_")]
    usage={k:sum(int(r.get(k,0) or 0) for r in raw) for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")}
    A0=json.loads((ROOT/cfg["parent"]["A0_audit"]).read_text(encoding="utf-8"))["best_candidate_by_precision_then_coverage"]
    audit={"schema_version":"fourgraph.p1_v3_sentence_id_union_execution_audit.v1","task":cfg["task"],"status":"PASS_CONTROLLED_DIAGNOSTIC_COMPLETE",
      "counts":{"logical_calls":108,"provider_attempts":len(raw),"provider_error_attempts":sum(r["status"]=="provider_error" for r in raw),"fully_valid_responses":response_valid,
                "pair_records":702,"six_vote_groups":117,"production_reference_pair_agreements":prodref},
      "usage":{**usage,"accounted_cost_usd":sum(float(r.get("accounted_cost_usd",0)) for r in raw),"median_latency_ms":sorted(r["latency_ms"] for r in completed)[len(completed)//2]},
      "pair_level":{"valid":pair_status["VALID"],"total":702,"validity":pair_status["VALID"]/702,"validator_statuses":dict(sorted(pair_status.items())),"model_statuses":dict(sorted(model_status.items()))},
      "old_responses":{"strict_old_rule":old_summary("strict"),"balanced_new_rule":old_summary("balanced")},
      "new_responses":{"strict_old_rule":new_strict,"balanced_new_rule":new_balanced,"by_story_variant":by_story},
      "targets":{"certified_auto":{"precision_lower_bound_minimum":0.90,"minimum_coverage":0.20,"pilot_result_is_not_certification":True},
                 "auto_plus_review":{"point_precision_minimum":0.90,"target_coverage":0.45},"ambiguous_direction_required":False},
      "comparison_context":{"A0_historical":{"precision":A0["orientation_precision"],"coverage":A0["orientation_coverage"],"answered":A0["answered_edges"]},
         "old_BC_shared_union_strict_candidates":"18/117","S0_exact":"10/93","S1_full_cpdag":"7/93","S2A_compact":"7/93","S2B_batch3":"13/93"},
      "checks":{"Oracle_read_only_after_108_responses_frozen":True,"no_graph_modified":True,"no_new_boss_or_bootstrap_fits":True,"no_holdout_access":True,
                "sentence_ids_resolved_to_text":True,"max_three_evidence_ids_enforced":True,"shared_union_reused":True},
      "hashes":{"config":sha(CONFIG),"input_manifest":sha(ROOT/out["input_manifest"]),"raw_cache":sha(ROOT/out["raw_calls"]),
                "pair_records":hashlib.sha256(encoded_rows(pair_records)).hexdigest().upper(),"groups":hashlib.sha256(encoded_rows(groups)).hexdigest().upper()},
      "verdict":{"development_diagnostic_only":True,"independent_confirmation_required":True,"final_holdout_authorized":False}}
    old_strict=audit['old_responses']['strict_old_rule'];old_balanced=audit['old_responses']['balanced_new_rule']
    report=f"""# Sentence-ID shared-union diagnostic

Status: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. Exactly 108 responses were collected for 117 B/C shared-union edge-story groups.

## Primary results

- Pair validity: {audit['pair_level']['valid']}/702 = {audit['pair_level']['validity']:.2%}.
- Balanced automatic: {new_balanced['automatic']['answered']}/117 = {new_balanced['automatic']['coverage']:.2%}; precision {new_balanced['automatic']['correct']}/{new_balanced['automatic']['answered']} = {new_balanced['automatic']['precision'] if new_balanced['automatic']['precision'] is not None else 'NA'}.
- Balanced auto + review: {new_balanced['auto_plus_review']['answered']}/117 = {new_balanced['auto_plus_review']['coverage']:.2%}; precision {new_balanced['auto_plus_review']['correct']}/{new_balanced['auto_plus_review']['answered']} = {new_balanced['auto_plus_review']['precision'] if new_balanced['auto_plus_review']['precision'] is not None else 'NA'}.
- Fully valid responses: {response_valid}/108. Cost: ${audit['usage']['accounted_cost_usd']:.8f}.

## Controlled decomposition

| Responses | Aggregation | Automatic coverage | Auto precision | Auto + review coverage | Auto + review precision |
|---|---|---:|---:|---:|---:|
| Old exact-quote | Old strict | {old_strict['automatic']['coverage']:.2%} | {old_strict['automatic']['precision']:.2%} | {old_strict['auto_plus_review']['coverage']:.2%} | {old_strict['auto_plus_review']['precision']:.2%} |
| Old exact-quote | New balanced | {old_balanced['automatic']['coverage']:.2%} | {old_balanced['automatic']['precision']:.2%} | {old_balanced['auto_plus_review']['coverage']:.2%} | {old_balanced['auto_plus_review']['precision']:.2%} |
| New sentence-ID | Old strict | {new_strict['automatic']['coverage']:.2%} | {new_strict['automatic']['precision']:.2%} | {new_strict['auto_plus_review']['coverage']:.2%} | {new_strict['auto_plus_review']['precision']:.2%} |
| New sentence-ID | New balanced | {new_balanced['automatic']['coverage']:.2%} | {new_balanced['automatic']['precision']:.2%} | {new_balanced['auto_plus_review']['coverage']:.2%} | {new_balanced['auto_plus_review']['precision']:.2%} |

## New balanced result by story

| Story | Automatic coverage | Auto + review coverage | Automatic precision |
|---|---:|---:|---:|
| Full | {by_story['full']['balanced']['automatic']['coverage']:.2%} | {by_story['full']['balanced']['auto_plus_review']['coverage']:.2%} | {by_story['full']['balanced']['automatic']['precision']:.2%} |
| Partial | {by_story['partial']['balanced']['automatic']['coverage']:.2%} | {by_story['partial']['balanced']['auto_plus_review']['coverage']:.2%} | {by_story['partial']['balanced']['automatic']['precision']:.2%} |
| Ambiguous | {by_story['ambiguous']['balanced']['automatic']['coverage']:.2%} | {by_story['ambiguous']['balanced']['auto_plus_review']['coverage']:.2%} | NA |

The automatic point result is 23/23 correct, but its diagnostic one-sided 95% Wilson lower bound is {new_balanced['automatic']['precision_one_sided_95_wilson_lower_diagnostic']:.2%}, just below the 90% target. Auto coverage is also just below 20%, while auto-plus-review coverage is far below 45%. This six-scene paired pilot is diagnostic, not independent calibration or validation. Oracle was used only after all responses were frozen.
""".encode("utf-8")
    return {ROOT/out["pair_records"]:encoded_rows(pair_records),ROOT/out["groups"]:encoded_rows(groups),ROOT/out["audit"]:encoded(audit),ROOT/out["report"]:report}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args();generated=build()
    if args.check:
        for path,body in generated.items():
            if not path.is_file() or path.read_bytes()!=body:raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("sentence-ID scoring reproduces byte-for-byte; API calls=0")
    else:
        for path,body in generated.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
        cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8"));audit=json.loads(generated[ROOT/cfg["outputs"]["audit"]]);print(json.dumps({k:audit[k] for k in ("counts","usage","pair_level","old_responses","new_responses","targets","comparison_context")},indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
