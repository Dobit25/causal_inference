import csv
import importlib.util
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.causalarena_observational_adapter import observational_view  # noqa: E402
from fourgraph.statistical_ensemble import PRIMARY_METHODS, primary_majority_skeleton  # noqa: E402


def fixture(tmp_path: Path, n_observed: int = 10, *, bad_mask=False, intervention=False):
    source = tmp_path / "source.npz"
    table = tmp_path / "nodes.csv"
    ids = [f"N{i:03d}" for i in range(n_observed + 1)]
    with table.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["scm_id", "node_id", "observed", "mechanism_summary"])
        writer.writeheader()
        for i, node in enumerate(ids):
            writer.writerow({"scm_id": "fixture", "node_id": node,
                             "observed": str(i < n_observed),
                             "mechanism_summary": "SECRET_GRAPH_EDGE"})
    x = np.zeros((1000, len(ids), 2), dtype=np.float32)
    x[:, :, 0] = np.arange(len(ids), dtype=np.float32)
    x[:, -1, 0] = 99999  # latent value may not enter the projected input
    mask = np.ones((1000, len(ids)), dtype=np.float32)
    if bad_mask:
        mask[0, 0] = 0
    if intervention:
        x[0, 0, 1] = 1
    np.savez(source, x=x, node_ids=np.asarray(ids), n_obs=np.asarray([1000]),
             n_int=np.asarray([0]), mask=mask, g=np.ones((len(ids), len(ids))),
             metadata_json=np.asarray("SECRET_GRAPH_EDGE"))
    return source, table


def test_projection_excludes_reference_latents_and_mechanism_text(tmp_path):
    source, table = fixture(tmp_path)
    data, ids = observational_view(source, table, "fixture")
    assert data.shape == (1000, 10)
    assert len(ids) == 10 and ids[-1] == "N009"
    assert 99999 not in data and not data.flags.writeable
    # A malformed graph-only member proves it is never decoded.
    other = tmp_path / "bad_graph.npz"
    with zipfile.ZipFile(source) as archive, zipfile.ZipFile(other, "w") as output:
        for name in archive.namelist():
            if name != "g.npy":
                output.writestr(name, archive.read(name))
        output.writestr("g.npy", b"NOT_AN_NPY_FILE")
    again, _ = observational_view(other, table, "fixture")
    np.testing.assert_array_equal(data, again)


def test_node_scope_25_passes_and_26_fails(tmp_path):
    source, table = fixture(tmp_path, 25)
    assert observational_view(source, table, "fixture")[0].shape == (1000, 25)
    source2, table2 = fixture(tmp_path, 26)
    with pytest.raises(ValueError, match="10–25"):
        observational_view(source2, table2, "fixture")


@pytest.mark.parametrize("size,expected_pairs", [(10, 45), (25, 300)])
def test_method_level_skeleton_vote_scales_without_pair_truncation(size, expected_pairs):
    nodes = [f"N{i:03d}" for i in range(size)]
    pairs = [(nodes[i], nodes[j]) for i in range(size) for j in range(i + 1, size)]
    votes = {method: pairs for method in PRIMARY_METHODS}
    assert len(primary_majority_skeleton(votes, nodes)) == expected_pairs


@pytest.mark.parametrize("fault", ["bad_mask", "intervention"])
def test_malformed_observation_fails_closed(tmp_path, fault):
    source, table = fixture(tmp_path, **{fault: True})
    with pytest.raises(ValueError):
        observational_view(source, table, "fixture")


def test_frozen_protocol_replays_exactly():
    spec = importlib.util.spec_from_file_location(
        "arena_freeze", ROOT / "scripts/freeze_p1_v4_causalarena_statistical_benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows, audit = module.build()
    assert len(rows) == 250 and audit["counts"]["verified_rep000"] == 50
    assert audit["status"] == "PASS_PROTOCOL_FREEZE_EXECUTION_BLOCKED"
    assert (ROOT / "data/manifests/p1_v4_causalarena_semantic_obs_only_250_identities.jsonl").read_bytes() == module.jsonl_bytes(rows)
    assert module.AUDIT.read_bytes() == module.json_bytes(audit)
