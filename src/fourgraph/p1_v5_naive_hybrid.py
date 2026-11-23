"""Descriptive RQ1 fixture path. No SCM input or feasibility filter."""
from .p1_v5_scoring_replay import digest

COIN = "P1V5|NAIVE|COIN|1"
ALIAS = "P1V5|NAIVE|ALIAS|1"


def fixture_aliases(scene, opaque_ids):
    if len(set(opaque_ids)) != len(opaque_ids):
        raise ValueError("duplicate node")
    return {node: f"X{i:03}" for i,node in enumerate(sorted(
        opaque_ids, key=lambda x: (digest([ALIAS, scene, x]), x)), 1)}


def coin(scene, pair):
    a,b = sorted(pair)
    bit = int(digest([COIN,scene,a,b])[:2], 16) & 1
    return ([b,a] if bit else [a,b]), bit


def publish(parent, reader, parent_sha256, reader_sha256):
    if digest(parent) != parent_sha256 or digest(reader) != reader_sha256:
        raise ValueError("artifact hash mismatch")
    scene = parent["scene"]
    if not scene.startswith("FIXTURE_") or parent["method"] != "single_boss":
        raise ValueError("wrong scope")
    if reader["scene"] != scene or reader["parent_sha256"] != parent_sha256:
        raise ValueError("reader identity mismatch")
    def index(rows):
        out = {}
        for r in rows:
            key = tuple(sorted(r["pair"]))
            if len(key)!=2 or key[0]==key[1] or key in out:
                raise ValueError("invalid pair")
            out[key] = r
        return out
    edges, responses = index(parent["edges"]), index(reader["pairs"])
    if edges.keys() != responses.keys():
        raise ValueError("incomplete reader inventory")
    ledger, counts = [], dict.fromkeys(("llm_direction","parent_compelled_fallback","hash_coin"),0)
    inversions = 0
    for key in sorted(edges):
        p,r = edges[key],responses[key]
        old, proposal = p["compelled"],r["direction"]
        for direction in (old, proposal):
            if direction is not None and tuple(sorted(direction)) != key:
                raise ValueError("direction identity mismatch")
        if r["status"] != ("direction" if proposal is not None else "no_unique_direction"):
            raise ValueError("invalid reader status")
        bit = None
        if proposal is not None:
            direction, source = proposal, "llm_direction"
            inversions += int(old is not None and list(old) != list(direction))
        elif old is not None:
            direction, source = old, "parent_compelled_fallback"
        else:
            direction,bit = coin(scene,key)
            source = "hash_coin"
        counts[source] += 1
        ledger.append(dict(pair=list(key),compelled=old,proposal=proposal,source=source,
                           direction=list(direction),coin_bit=bit,parent_row_sha256=digest(p),
                           reader_row_sha256=digest(r)))
    adj = {}
    for row in ledger:
        a,b = row["direction"]
        adj.setdefault(a,set()).add(b)
    def returns(a,b):
        seen, todo = set(), [b]
        while todo:
            node = todo.pop()
            if node == a:
                return True
            if node not in seen:
                seen.add(node)
                todo.extend(adj.get(node,()))
        return False
    for row in ledger:
        row["in_cycle"] = returns(*row["direction"])
    cyclic_edges = sum(row["in_cycle"] for row in ledger)
    return dict(schema="p1v5.naive.v1",scene=scene,parent_sha256=parent_sha256,
                reader_sha256=reader_sha256,edges=ledger,source_counts=counts,
                compelled_overrides=inversions,cyclic_graphs=int(bool(cyclic_edges)),
                cyclic_edges=cyclic_edges)
