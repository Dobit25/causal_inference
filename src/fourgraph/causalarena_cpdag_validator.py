"""Benchmark-only CPDAG validation beyond the legacy exact 8-node cap.

Use the already hash-pinned Tetrad JAR's DAG→CPDAG transform as an independent
completed-PDAG check. This does not change any P1V4 study validator or output.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from fourgraph.partial_graph import PartialGraph, consistent_extension


JAR_SHA256 = "5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051"


def validate_large_cpdag(parent: PartialGraph, jar_path: Path, jvm_path: Path) -> PartialGraph:
    """Fail closed unless parent equals Tetrad's CPDAG of a consistent DAG extension."""
    import jpype

    jar_path = jar_path.resolve()
    if not jar_path.is_file() or hashlib.sha256(jar_path.read_bytes()).hexdigest().upper() != JAR_SHA256:
        raise ValueError("Frozen Tetrad JAR missing or hash mismatch")
    if not jvm_path.is_file():
        raise ValueError("Pinned Java 21 JVM missing")
    if not jpype.isJVMStarted():
        jpype.startJVM(str(jvm_path), "-ea", "-Xmx2g", classpath=[str(jar_path)])
    java_version = str(jpype.JClass("java.lang.System").getProperty("java.version"))
    if java_version != "21.0.10":
        raise ValueError(f"Unexpected Java runtime: {java_version}")
    GraphNode = jpype.JClass("edu.cmu.tetrad.graph.GraphNode")
    EdgeListGraph = jpype.JClass("edu.cmu.tetrad.graph.EdgeListGraph")
    Edges = jpype.JClass("edu.cmu.tetrad.graph.Edges")
    GraphTransforms = jpype.JClass("edu.cmu.tetrad.graph.GraphTransforms")
    extension = consistent_extension(parent)
    java_graph = EdgeListGraph()
    nodes = {name: GraphNode(name) for name in extension.nodes}
    for name in extension.nodes:
        if not java_graph.addNode(nodes[name]):
            raise ValueError("Tetrad rejected graph node")
    for left, right in sorted(extension.directed):
        if not java_graph.addEdge(Edges.directedEdge(nodes[left], nodes[right])):
            raise ValueError("Tetrad rejected DAG edge")
    completed = GraphTransforms.dagToCpdag(java_graph)
    directed: list[tuple[str, str]] = []
    undirected: list[tuple[str, str]] = []
    for edge in completed.getEdges():
        left = str(edge.getNode1().getName())
        right = str(edge.getNode2().getName())
        endpoint_left = str(edge.getEndpoint1().name())
        endpoint_right = str(edge.getEndpoint2().name())
        if endpoint_left == "TAIL" and endpoint_right == "ARROW":
            directed.append((left, right))
        elif endpoint_left == "ARROW" and endpoint_right == "TAIL":
            directed.append((right, left))
        elif endpoint_left == "TAIL" and endpoint_right == "TAIL":
            undirected.append((left, right))
        else:
            raise ValueError(f"Tetrad produced unsupported CPDAG endpoint: {endpoint_left}-{endpoint_right}")
    result = PartialGraph.build(parent.nodes, directed, undirected)
    if result != parent:
        raise ValueError("Input graph is extendable but not a completed PDAG")
    return extension
