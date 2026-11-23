from copy import deepcopy

import pytest

from fourgraph.p1_v5_provenance_contract import (
    AUDIT_QUOTAS, select_audit_blocks, validate_audit_lineage,
)
from fourgraph.p1_v5_scoring_replay import digest


def test_registered_quota_sampling_and_two_rater_lineage():
    frame = [dict(cell=c, scene=f"FIXTURE_{i}", block_id=s, stratum=s)
             for (c,s), n in AUDIT_QUOTAS.items() for i in range(n+1)]
    sample = select_audit_blocks(frame)
    assert len(sample) == 150 and sum(k[0] == "A" for k in sample) == 143
    assert sample == select_audit_blocks(frame[::-1])
    roster = ["fixture_alpha", "fixture_beta"]
    votes, decisions = [], []
    for (cell, scene, block), h in sample.items():
        key = dict(cell=cell, scene=scene, block_id=block, block_sha256=h)
        pair = [dict(**key, rater=r, label=label) for r,label in zip(roster, ("NEGATED", "A_TO_B_DIRECT"))]
        votes.extend(pair)
        decisions.append(dict(**key, mode="discussion", participants=roster, label="NEGATED",
                              vote_sha256=sorted(map(digest, pair))))
    def validate(v, d):
        return validate_audit_lineage(sample, v, d, roster, {"NEGATED", "A_TO_B_DIRECT"})
    assert len(validate(votes[::-1], decisions[::-1])) == 150
    with pytest.raises(ValueError, match="grid"):
        validate(votes[1:], decisions)
    decoy = next(r for r in frame if (r["cell"],r["scene"],r["block_id"]) not in sample)
    with pytest.raises(ValueError, match="grid"):
        validate(votes + [dict(decoy, rater=roster[0])], decisions)
    wrong = deepcopy(decisions)
    wrong[0]["vote_sha256"] = wrong[1]["vote_sha256"]
    with pytest.raises(ValueError, match="binding"):
        validate(votes, wrong)
    with pytest.raises(ValueError, match="roster"):
        validate_audit_lineage(sample, votes, decisions, [roster[0]]*2, {"NEGATED"})
