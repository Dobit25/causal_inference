"""Isolated-JVM fixture smoke for 3–25 node CPDAG validation; no data fits."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.causalarena_cpdag_validator import validate_large_cpdag  # noqa: E402
from fourgraph.partial_graph import PartialGraph, dag_to_cpdag_exact  # noqa: E402

JAR = ROOT / "data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar"
JVM = Path("D:/Coding/Anaconda/envs/cau/Library/lib/jvm/bin/server/jvm.dll")


def main() -> dict:
    small = [
        [("A", "B"), ("C", "B")],
        [("A", "B"), ("B", "C")],
        [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")],
    ]
    accepted = 0
    for edges in small:
        nodes = sorted({node for edge in edges for node in edge})
        cpdag = dag_to_cpdag_exact(PartialGraph.build(nodes, edges))
        validate_large_cpdag(cpdag, JAR, JVM)
        accepted += 1
    chain = PartialGraph.build([f"N{i:03d}" for i in range(25)],
                               undirected=[(f"N{i:03d}", f"N{i+1:03d}") for i in range(24)])
    validate_large_cpdag(chain, JAR, JVM)
    invalid = PartialGraph.build(["A", "B", "C"], [("A", "B")], [("B", "C")])
    try:
        validate_large_cpdag(invalid, JAR, JVM)
    except ValueError:
        rejected = True
    else:
        rejected = False
    if not rejected:
        raise RuntimeError("Extendable non-completed PDAG was accepted")
    return {"status": "PASS", "small_exact_crosschecks": accepted,
            "valid_25_node_cpdag": 1, "invalid_pdag_rejected": 1,
            "statistical_fits": 0, "oracle_graphs_read": 0}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
