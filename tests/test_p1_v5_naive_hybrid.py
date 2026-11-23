from copy import deepcopy
import pytest
from fourgraph.p1_v5_naive_hybrid import coin, fixture_aliases, publish
from fourgraph.p1_v5_scoring_replay import digest


def test_naive_three_sources_and_cycle():
    s="FIXTURE_NAIVE"
    (a,b),bit=coin(s,["A","B"])
    assert coin(s,["B","A"]) == ([a,b],bit)
    pairs=[([a,b],None,None),([b,"C"],None,[b,"C"]),
           (["C",a],None,["C",a]),(["D","F"],["D","F"],["F","D"]),
           (["E","F"],["E","F"],None)]
    parent=dict(scene=s,method="single_boss",edges=[dict(pair=p,compelled=c) for p,c,d in pairs])
    reader=dict(scene=s,parent_sha256=digest(parent),pairs=[
        dict(pair=p,direction=d,status="direction" if d else "no_unique_direction") for p,c,d in pairs])
    result=publish(parent,reader,digest(parent),digest(reader))
    assert result["source_counts"] == dict(llm_direction=3,parent_compelled_fallback=1,hash_coin=1)
    assert (result["compelled_overrides"],result["cyclic_graphs"],result["cyclic_edges"]) == (1,1,3)
    assert result==publish(parent,reader,digest(parent),digest(reader))
    for defect in ("missing","invalid","wrong_scene","other_pair","tamper"):
        bad=deepcopy(reader)
        if defect=="missing": bad["pairs"].pop()
        elif defect=="invalid": bad["pairs"][0]["status"]="invalid"
        elif defect=="wrong_scene": bad["scene"]="FIXTURE_OTHER"
        elif defect=="other_pair": bad["pairs"][1]["direction"]=["Q","Z"]
        else: bad["pairs"].reverse()
        with pytest.raises(ValueError):
            publish(parent,bad,digest(parent),digest(reader if defect=="tamper" else bad))
    print("Naive hybrid output SHA-256:", digest(result))


def test_aliases_do_not_consume_causal_order():
    ids=["opaque-k","opaque-z","opaque-u"]
    assert fixture_aliases("FIXTURE_N",ids)==fixture_aliases("FIXTURE_N",ids[::-1])
