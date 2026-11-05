import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.causalarena_exported_table_adapter import exported_observation_view  # noqa: E402
from fourgraph.causalarena_cpdag_conversion import seeded_consistent_extension  # noqa: E402
from fourgraph.partial_graph import PartialGraph  # noqa: E402



@pytest.mark.parametrize("nodes", [17, 25])
def test_exported_table_keeps_frozen_node_universe_and_ignores_bad_graph(tmp_path, nodes):
    path = tmp_path / "fixture.npz"
    array = np.zeros((1000, nodes, 2), dtype=np.float32)
    array[0, -1, 0] = 123.0
    with zipfile.ZipFile(path, "w") as archive:
        values = {"x": array, "node_ids": np.asarray([f"N{i:03d}" for i in range(nodes)]),
                  "n_obs": np.asarray([1000]), "n_int": np.asarray([0]),
                  "mask": np.ones((1000, nodes), dtype=np.float32)}
        for key, value in values.items():
            output = io.BytesIO()
            np.save(output, value, allow_pickle=False)
            archive.writestr(key + ".npy", output.getvalue())
        archive.writestr("g.npy", b"NOT_A_VALID_ARRAY")
        archive.writestr("metadata_json.npy", b"GRAPH_SECRET")
    data, order = exported_observation_view(path)
    assert data.shape == (1000, nodes)
    assert len(order) == nodes and data[0, -1] == 123.0
    assert not data.flags.writeable


def test_seeded_completion_deterministic_without_changing_compelled_arrows():
    parent = PartialGraph.build(["A", "B", "C"], [("A", "B"), ("C", "B")])
    a = seeded_consistent_extension(parent, "revision", "file.npz")
    b = seeded_consistent_extension(parent, "revision", "file.npz")
    assert a == b and not a[1] and a[0] == parent
    chain = PartialGraph.build([f"N{i:03d}" for i in range(25)],
                               undirected=[(f"N{i:03d}", f"N{i+1:03d}") for i in range(24)])
    dag, arbitrary, seed = seeded_consistent_extension(chain, "revision", "file.npz")
    assert len(dag.directed) == len(arbitrary) == 24
    assert dag.skeleton == chain.skeleton and len(seed) == 64


def test_large_validator_matches_exact_small_graphs_and_accepts_25():
    result = subprocess.run([sys.executable,
                             str(ROOT / "scripts/check_p1_v4_causalarena_large_cpdag_fixture.py")],
                            capture_output=True, text=True, timeout=60, check=True)
    audit = json.loads(result.stdout)
    assert audit["status"] == "PASS"
    assert audit["small_exact_crosschecks"] == 3
    assert audit["valid_25_node_cpdag"] == 1
    assert audit["invalid_pdag_rejected"] == 1


def test_all_250_sources_and_audit_replay():
    result = subprocess.run([sys.executable, str(ROOT / "scripts/audit_p1_v4_causalarena_pre_smoke.py"), "--check"],
                            capture_output=True, text=True, timeout=120, check=True)
    audit = json.loads(result.stdout)
    assert audit["counts"]["source_files"] == 250
    assert audit["smoke_authorized"] is False
    assert audit["checks"]["new_tetrad_cpdag_validator_25_nodes_pass"] is True
