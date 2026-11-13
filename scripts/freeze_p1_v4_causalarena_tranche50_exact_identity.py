from __future__ import annotations
import hashlib,json
from collections import Counter
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_exact_identity_and_budget_freeze.yaml'
METHODS=('Single-BOSS','Bootstrap-BOSS','PC','MMPC','FGES','Constrained-BOSS','Constrained-FGES')
def sha_bytes(b): return hashlib.sha256(b).hexdigest().upper()
def sha_file(p): return sha_bytes(p.read_bytes())
def canon(o): return (json.dumps(o,sort_keys=True,separators=(',',':'))+'\n').encode()
def rows(p): return [json.loads(x) for x in p.read_text().splitlines() if x]
def local_path(row):
    base='obs_only_rep000' if row['repeat']==0 else 'obs_only_repeats_001_004'
    name=f"{row['scm_id']}__semantic_obs_only__rep{row['repeat']:03d}.npz"
    return f'data/raw/benchmark_portfolio/causalarena/{base}/{name}'
def enrich(row,index,origin):
    out=dict(row); out.update(source_identity=f"{row['scm_id']}__rep{row['repeat']:03d}",local_source_path=local_path(row),tranche50_index=index,selection_origin=origin)
    return out
def write(path,data): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
def main():
    cfg=yaml.safe_load(CFG.read_text()); srcp=ROOT/cfg['parents']['source_manifest']; oldp=ROOT/cfg['parents']['tranche12_inputs']
    src=rows(srcp); old=rows(oldp); decision=json.loads((ROOT/cfg['parents']['review_decision']).read_text())
    assert len(src)==250 and len({r['scm_id'] for r in src})==50 and Counter(r['scm_id'] for r in src)==Counter({s:5 for s in {r['scm_id'] for r in src}})
    assert len(old)==12 and decision['decision']=='GO_INTERMEDIATE_50_FILES_DO_NOT_AUTHORIZE_FULL250'
    by={(r['scm_id'],r['repeat']):r for r in src}; oldmap={r['scm_id']:r for r in old}; selected=[]
    for scm in sorted({r['scm_id'] for r in src}):
        if scm in oldmap:
            base=by[(scm,oldmap[scm]['repeat'])]; origin='retained_tranche12'
        else:
            rep=int(hashlib.sha256(f"{cfg['selection']['replicate_salt']}|{scm}".encode()).hexdigest(),16)%5
            base=by[(scm,rep)]; origin='deterministic_incremental38'
        selected.append(enrich(base,len(selected),origin))
    inc=[r for r in selected if r['selection_origin']=='deterministic_incremental38']
    for r in selected:
        p=ROOT/r['local_source_path']; assert p.is_file() and sha_file(p)==r['source_sha256'] and p.stat().st_size==r['source_bytes']
    assert len(selected)==50 and len(inc)==38 and len({r['scm_id'] for r in selected})==50
    config_hash=sha_file(CFG)
    def jobs(source_rows):
        out=[]
        for r in source_rows:
            for method in METHODS:
                for repetition in range(200 if method=='Bootstrap-BOSS' else 1):
                    j={k:r[k] for k in ('source_identity','scm_id','repeat','source_relative_path','local_source_path','source_sha256','projected_data_sha256')}
                    j.update(algorithm=method,repetition=repetition,node_order_sha256=r['observed_node_order_sha256'],canonical_nodes=[f'X{i:03d}' for i in range(r['exported_nodes'])],config_sha256=config_hash)
                    j['run_id']=sha_bytes(canon(j)); out.append(j)
        return out
    fulljobs=jobs(selected); incjobs=jobs(inc); assert len(fulljobs)==10300 and len(incjobs)==7828 and len({j['run_id'] for j in fulljobs})==10300
    hashes={k:sha_file(ROOT/v) for k,v in cfg['parents'].items()}
    def plan(js,n,status): return {'schema_version':'fourgraph.p1_v4_causalarena_tranche50_execution_plan.v1','status':status,'config_sha256':config_hash,'parent_hashes':hashes,'files':n,'planned_jobs':len(js),'jobs_by_algorithm':{m:sum(j['algorithm']==m for j in js) for m in METHODS},'jobs':js}
    fullplan=plan(fulljobs,50,'FROZEN_TOTAL50_EXECUTION_IDENTITIES_NO_LIVE_EXECUTION'); incplan=plan(incjobs,38,'FROZEN_INCREMENTAL38_EXECUTION_IDENTITIES_NO_LIVE_EXECUTION')
    budget={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_resource_budget.v1','status':'FROZEN_PLANNING_BUDGET','internal_fits_incremental':7828,'baseline_predictions_incremental':152,**cfg['resources'],'hard_resource_controls':{k:cfg['execution'][k] for k in ('concurrency','worker_timeout_seconds','worker_job_memory_mib','minimum_free_physical_memory_mib','minimum_free_disk_mib','no_automatic_retry')},'full250_authorized':False}
    outs=cfg['outputs']; fullb=b''.join(canon(r) for r in selected); incb=b''.join(canon(r) for r in inc); fpb=canon(fullplan); ipb=canon(incplan); bb=canon(budget)
    write(ROOT/outs['full_inputs'],fullb);write(ROOT/outs['incremental_inputs'],incb);write(ROOT/outs['full_plan'],fpb);write(ROOT/outs['incremental_plan'],ipb);write(ROOT/outs['resource_budget'],bb)
    audit={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_exact_identity_freeze_audit.v1','checkpoint':cfg['checkpoint'],'status':'PASS_EXACT_50_SCENARIOS_AND_INCREMENTAL38_FROZEN','checks':{'source_250_complete':True,'exactly_50_distinct_scenarios':True,'one_file_per_scenario':True,'retained_tranche12':12,'incremental_files':38,'all_source_hashes_match':True,'replicate_selection_deterministic':True,'unique_full_run_ids':10300,'unique_incremental_run_ids':7828,'reference_graph_reads':0,'statistical_fits':0,'baseline_predictions':0,'semantic_api_calls':0,'full250_authorized':False},'hashes':{'config':config_hash,'full_inputs':sha_bytes(fullb),'incremental_inputs':sha_bytes(incb),'full_plan':sha_bytes(fpb),'incremental_plan':sha_bytes(ipb),'resource_budget':sha_bytes(bb)},'replicate_distribution_total':dict(sorted(Counter(str(r['repeat']) for r in selected).items())),'next_gate':'BUILD_AND_DRY_RUN_INCREMENTAL38_RUNNER_THEN_SEPARATE_LIVE_AUTHORIZATION'}
    ab=canon(audit);write(ROOT/outs['audit'],ab)
    report=f"""# CausalArena tranche-50 exact identity and budget freeze\n\nStatus: **{audit['status']}**\n\n- 12 files from the scored tranche are retained unchanged.\n- 38 additional files are frozen deterministically, yielding exactly **50 scenarios / 50 files**.\n- Replicate choice for new scenarios is `SHA256(salt|scm_id) mod 5`; no metric or reference graph informed selection.\n- Total internal plan: **10,300** identities; incremental plan: **7,828** identities.\n- Matched external baselines: **152** incremental predictions (200 total).\n- Projected incremental worker time: **{cfg['resources']['projected_incremental_combined_worker_hours']:.2f} h**; planning ceiling with 1.5x safety: **{cfg['resources']['incremental_combined_worker_hour_ceiling']:.3f} h**.\n- Concurrency remains 1; per-fit limit 600 s / 6 GiB; no automatic retry.\n\nThis checkpoint ran 0 fits, read 0 reference graphs, and does not authorize the full 250-file benchmark.\n\nNext: build/dry-run the incremental-38 runner and freeze a separate live authorization before execution.\n"""
    write(ROOT/outs['report'],report.encode()); print(json.dumps(audit,indent=2))
if __name__=='__main__': main()
