"""Pure replay/scoring kernels. No files, provider, discovery or Oracle loader."""
from __future__ import annotations
import json
import numpy as np
from .partial_graph import PartialGraph, validate_cpdag
from .evidence_annotated_partial import validate_evidence_annotated_overlay
from .p1_stories import DIRECTIONAL_CLAUSE, SYMMETRIC_CLAUSE
from .semantic_sentence_id_contract import number_story

POLICIES = ('six_prompt_reference', 'parser_only', 'one_prompt_P1', 'naive_P1', 'confirmation_off')

def parser_candidates(story, aliases):
    result = {}
    for p, (a,b) in aliases.items():
        directions, ambiguous = set(), False
        for s in number_story(story):
            m = DIRECTIONAL_CLAUSE.fullmatch(s.text)
            if m and {m['source'],m['target']} == {a,b}:
                directions.add((m['source'],m['target']))
            m = SYMMETRIC_CLAUSE.fullmatch(s.text)
            if m and {m['left'],m['right']} == {a,b}:
                ambiguous = True
        result[p] = next(iter(directions)) if len(directions)==1 and not ambiguous else None
    return result

def naive_candidates(raw_text, aliases):
    """Schema/mapping checks only; deliberately no evidence validation."""
    result = dict.fromkeys(aliases)
    try:
        response = json.loads(raw_text)
    except (ValueError,TypeError):
        return result
    if not isinstance(response,dict) or set(response)!={'schema_version','judgments'} or response['schema_version']!='fourgraph.semantic_sentence_id_response.v1' or not isinstance(response['judgments'],list):
        return result
    rows = response['judgments']
    for pid, names in aliases.items():
        found = [r for r in rows if isinstance(r,dict) and r.get('pair_id')==pid]
        if len(found)!=1:
            continue
        r = found[0]
        if set(r)!={'pair_id','status','cause','effect','evidence_sentence_ids'}:
            continue
        ids = r['evidence_sentence_ids']
        if not isinstance(ids,list) or len(ids)>3 or any(not isinstance(x,str) for x in ids) or len(ids)!=len(set(ids)):
            continue
        a,b = r['cause'],r['effect']
        if r['status']=='DIRECTED' and isinstance(a,str) and isinstance(b,str) and a!=b and {a,b}==set(names):
            result[pid]=(a,b)
    return result

def replay(parent, pairs, aliases, groups, p1_votes, story, raw_p1, policy):
    if policy not in POLICIES:
        raise ValueError('unregistered policy')
    validate_cpdag(parent)
    by_edge = {tuple(sorted(e)):p for p,e in pairs.items()}
    if len(by_edge)!=len(pairs) or not parent.skeleton.issubset(by_edge):
        raise ValueError('BLOCKED missing parent pair')
    # Missing observations are not model abstentions.
    if any(p not in groups or p not in p1_votes or p not in aliases for p in by_edge.values()):
        raise ValueError('BLOCKED missing cached observation')
    text_candidates = parser_candidates(story,aliases) if policy=='parser_only' else naive_candidates(raw_p1,aliases) if policy=='naive_P1' else {}
    selected = {}
    for p,(a,b) in pairs.items():
        if policy in ('parser_only','naive_P1'):
            value = text_candidates[p]
            selected[p] = None if value is None else (a,b) if value==tuple(aliases[p]) else (b,a)
        elif policy=='one_prompt_P1':
            v=p1_votes[p]
            direction=v.get('direction') if v.get('pair_valid') and v.get('validator_status')=='VALID' and v.get('model_status')=='DIRECTED' else None
            selected[p]=(a,b) if direction=='A_TO_B' else (b,a) if direction=='B_TO_A' else None
        else:
            g=groups[p]
            direction=g.get('candidate_direction') if g.get('automatic_candidate') and g.get('agreement') in ('VERY_HIGH','HIGH') else None
            selected[p]=(a,b) if direction=='A_TO_B' else (b,a) if direction=='B_TO_A' else None
    semantic = {selected[by_edge[e]] for e in parent.undirected if selected[by_edge[e]] is not None}
    checked = validate_evidence_annotated_overlay(parent,semantic)
    # Same conservative all-semantic-step suppression as frozen reference.
    accepted = semantic if checked.valid else set()
    records=[]
    for e in sorted(parent.skeleton):
        pid=by_edge[e]
        compelled = e if e in parent.directed else (e[1],e[0]) if (e[1],e[0]) in parent.directed else None
        if compelled:
            published=compelled if policy in ('naive_P1','confirmation_off') or selected[pid]==compelled else None
            state='certified_compelled' if published else 'parent_compelled_unconfirmed'
        else:
            published=selected[pid] if selected[pid] in accepted else None
            state='certified_semantic_orientation' if published else 'unresolved_parent_undirected'
        records.append({'pair_id':pid,'edge':list(e),'parent_state':'compelled' if compelled else 'undirected',
            'publication_state':state,'published_direction':list(published) if published else None})
    return {'records':records,'semantic_conflict':not checked.valid,'conflict_reason':checked.reason,
            'parent':parent.to_dict(),'parent_immutable':True,'closure':False}

def score_counts(overlay, truth):
    """Truth is supplied only by a separately authorized caller."""
    published=[tuple(r['published_direction']) for r in overlay['records'] if r['published_direction']]
    edges={tuple(r['edge']) for r in overlay['records']}
    gold={tuple(sorted(e)) for e in truth}
    correct=sum(e in truth for e in published)
    return {'eligible':len(edges),'published':len(published),'correct':correct,'gold_edges':len(gold),
            'oriented_false_adjacency':sum(tuple(sorted(e)) not in gold for e in published),
            'skeleton_tp':len(edges & gold),'skeleton_fp':len(edges-gold),'skeleton_fn':len(gold-edges)}

def metrics(rows):
    """Micro ratios; macro undefined values excluded and counted explicitly."""
    def ratio(a,b): return a/b if b else None
    def one(r):
        coverage=ratio(r['published'],r['eligible'])
        return {'precision':ratio(r['correct'],r['published']),'coverage':coverage,
                'abstention':None if coverage is None else 1-coverage,
                'reference_recall':ratio(r['correct'],r['gold_edges'])}
    micro=one({k:sum(r[k] for r in rows) for k in ('eligible','published','correct','gold_edges')})
    each=[one(r) for r in rows]
    return {'micro':micro,'macro':{k:float(np.mean([r[k] for r in each if r[k] is not None])) if any(r[k] is not None for r in each) else None for k in micro},
            'undefined_scenes':{k:sum(r[k] is None for r in each) for k in micro}}

def paired_intervals(left, right, repetitions=10000, seed=2026111501):
    if len(left)!=len(right) or not left:
        raise ValueError('paired nonempty scene rows required')
    rng=np.random.default_rng(seed)
    draws={k:[] for k in metrics(left)['micro']}
    for _ in range(repetitions):
        idx=rng.integers(0,len(left),len(left))
        a=metrics([left[i] for i in idx])['micro']; b=metrics([right[i] for i in idx])['micro']
        for k in draws:
            if a[k] is not None and b[k] is not None: draws[k].append(a[k]-b[k])
    tail=0.05/12/2
    a,b=metrics(left)['micro'],metrics(right)['micro']
    return {k:{'point_difference':a[k]-b[k] if a[k] is not None and b[k] is not None else None,
               'pointwise_95':np.quantile(v,[.025,.975]).tolist() if v else None,
               'familywise_12':np.quantile(v,[tail,1-tail]).tolist() if v else None,
               'defined_repetitions':len(v)} for k,v in draws.items()}
