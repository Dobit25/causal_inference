"""P1V5 v5.6 statistical discovery pipeline, tie-group consistency filter, and LLM-as-prior runner (0 API)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from typing import Any, Callable, Iterable, Mapping, Sequence

import numpy as np

from fourgraph.bootstrap_boss import iter_bootstrap_indices, standardize_bootstrap_sample
from fourgraph.causalds_scd import CandidateSpec, SceneData, TetradBackend
from fourgraph.p1_generation import standardize
from fourgraph.p1_v5_scm_generator import P1V5Scene, sample_p1v5_observations
from fourgraph.partial_graph import (
    Edge,
    PartialGraph,
    consistent_extension,
    unshielded_colliders,
)
from fourgraph.statistical_ensemble import primary_majority_skeleton

ROOT = Path(__file__).resolve().parents[2]
TETRAD_JAR_REL = Path("data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar")
TETRAD_JAR_SHA256 = "5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051"

BOSS_PARAMS: dict[str, Any] = {"penalty_discount": 1.0, "truncation_limit": 3}
PC_PARAMS: dict[str, Any] = {"alpha": 0.01, "depth": -1, "stable_fas": True}
FGES_PARAMS: dict[str, Any] = {
    "penalty_discount": 1.0,
    "max_degree": -1,
    "symmetric_first_step": False,
    "faithfulness_assumed": False,
}
MMPC_PARAMS: dict[str, Any] = {"test": "zf", "alpha": 0.01, "max_sx": None, "undirected": True}
BOOTSTRAP_ADJACENCY_THRESHOLD = 0.80
PRIOR_THRESHOLD_LABELS: tuple[str, ...] = ("L1", "L2", "L3", "L4", "L5")


@dataclass(frozen=True)
class P1V5StatisticalEnv:
    java_home: Path = Path(r"D:\Coding\Anaconda\envs\cau\Library\lib\jvm")
    tetrad_jar: Path = ROOT / TETRAD_JAR_REL
    tetrad_jar_sha256: str = TETRAD_JAR_SHA256
    rscript: Path = Path(r"D:\Coding\R44\R-4.4.3\bin\Rscript.exe")
    r_library: Path = Path(r"D:\Coding\R44\library")
    bnlearn_version: str = "5.3-20260901"


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def _sha256_file_upper(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _overlay_is_feasible(
    base_cpdag: PartialGraph,
    extra_directed: Iterable[Edge],
    target_colliders: frozenset[tuple[str, str, str]],
) -> PartialGraph | None:
    directed = set(base_cpdag.directed)
    undirected = set(base_cpdag.undirected)
    for u, v in extra_directed:
        pair = _canon_pair(u, v)
        if (v, u) in directed:
            return None
        if pair not in base_cpdag.skeleton:
            return None
        undirected.discard(pair)
        directed.add((u, v))
    try:
        pdag = PartialGraph.build(base_cpdag.nodes, directed=directed, undirected=undirected)
        ext = consistent_extension(pdag)
    except ValueError:
        return None
    if unshielded_colliders(ext) != target_colliders:
        return None
    return pdag


def tie_group_greedy_filter(
    parent_cpdag: PartialGraph,
    scored_candidates: Sequence[tuple[Edge, tuple[Any, ...]]],
) -> dict[str, Any]:
    """Accept descending tie groups jointly if valid DAG extension exists without propagating Meek."""
    target_colliders = unshielded_colliders(parent_cpdag)
    seen_pairs: set[Edge] = set()
    by_score: dict[tuple[Any, ...], list[Edge]] = defaultdict(list)
    abstained: list[tuple[Edge, tuple[Any, ...], str]] = []

    for edge, score in scored_candidates:
        pair = _canon_pair(*edge)
        if pair in seen_pairs:
            raise ValueError(f"Duplicate candidate pair in scored list: {pair}")
        seen_pairs.add(pair)
        if pair not in parent_cpdag.skeleton:
            abstained.append((edge, tuple(score), "outside_parent_skeleton"))
        elif pair not in parent_cpdag.undirected:
            reason = "already_compelled_same" if edge in parent_cpdag.directed else "contradicts_compelled"
            abstained.append((edge, tuple(score), reason))
        else:
            by_score[tuple(score)].append(edge)

    current = parent_cpdag
    accepted: list[tuple[Edge, tuple[Any, ...]]] = []

    for score in sorted(by_score, reverse=True):
        group = sorted(by_score[score])
        joint = _overlay_is_feasible(current, group, target_colliders)
        if joint is not None:
            current = joint
            accepted.extend((edge, score) for edge in group)
            continue

        individually_valid: list[Edge] = []
        for edge in group:
            if _overlay_is_feasible(current, [edge], target_colliders) is None:
                abstained.append((edge, score, "conflict_with_accepted_prefix"))
            else:
                individually_valid.append(edge)

        if len(individually_valid) == 1:
            only_edge = individually_valid[0]
            nxt = _overlay_is_feasible(current, [only_edge], target_colliders)
            if nxt is not None:
                current = nxt
                accepted.append((only_edge, score))
            else:
                abstained.append((only_edge, score, "conflict_with_accepted_prefix"))
        elif len(individually_valid) > 1:
            subset_joint = _overlay_is_feasible(current, individually_valid, target_colliders)
            if subset_joint is not None:
                current = subset_joint
                accepted.extend((edge, score) for edge in individually_valid)
            else:
                # Minimal conflict resolution among exact ties is non-unique: abstain entire subset.
                for edge in individually_valid:
                    abstained.append((edge, score, "ambiguous_tie_group_conflict"))

    return {"accepted": accepted, "abstained": abstained, "overlay": current}


def aggregate_bootstrap_cpdag_stats(
    nodes: Sequence[str],
    boot_cpdags: Sequence[PartialGraph],
    *,
    adjacency_threshold: float = BOOTSTRAP_ADJACENCY_THRESHOLD,
) -> dict[str, Any]:
    """Compute per-pair Bootstrap-BOSS adjacency stability s_ij and unconditional CPDAG frequencies."""
    b_total = len(boot_cpdags)
    if b_total <= 0:
        raise ValueError("boot_cpdags must be non-empty")
    node_tuple = tuple(sorted(nodes))
    counts: dict[Edge, dict[str, int]] = {}
    for i, u in enumerate(node_tuple):
        for v in node_tuple[i + 1 :]:
            counts[(u, v)] = {"absent": 0, "undirected": 0, "a_to_b": 0, "b_to_a": 0}

    for g in boot_cpdags:
        if g.nodes != node_tuple:
            raise ValueError("Bootstrap CPDAG node universe mismatch")
        for (a, b), bucket in counts.items():
            state = g.edge_state(a, b)
            if state == "absent":
                bucket["absent"] += 1
            elif state == "undirected":
                bucket["undirected"] += 1
            elif state == "forward":
                bucket["a_to_b"] += 1
            else:
                bucket["b_to_a"] += 1

    edge_stats: dict[Edge, dict[str, Any]] = {}
    skeleton: set[Edge] = set()
    for pair, bucket in counts.items():
        present = b_total - bucket["absent"]
        s_ij = present / b_total
        f_ab = bucket["a_to_b"] / b_total
        f_ba = bucket["b_to_a"] / b_total
        edge_stats[pair] = {
            "s_ij": s_ij,
            "f_a_to_b": f_ab,
            "f_b_to_a": f_ba,
            "counts": dict(bucket),
        }
        if s_ij >= adjacency_threshold:
            skeleton.add(pair)

    return {"repetitions": b_total, "skeleton": frozenset(skeleton), "edge_stats": edge_stats}


def bootstrap_cpdag_directional_baseline(
    single_boss_cpdag: PartialGraph,
    boot_stats: Mapping[Edge, Mapping[str, Any]],
) -> dict[str, Any]:
    """Run P1V5 Contrast 1 comparator (Bootstrap-BOSS CPDAG directional frequency)."""
    candidates: list[tuple[Edge, tuple[float]]] = []
    abstained_equal: list[Edge] = []
    for a, b in sorted(single_boss_cpdag.undirected):
        st = boot_stats[(a, b)]
        f_ab = float(st["f_a_to_b"])
        f_ba = float(st["f_b_to_a"])
        if f_ab > f_ba:
            candidates.append(((a, b), (f_ab,)))
        elif f_ba > f_ab:
            candidates.append(((b, a), (f_ba,)))
        else:
            abstained_equal.append((a, b))

    filtered = tie_group_greedy_filter(single_boss_cpdag, candidates)
    return {
        "accepted": filtered["accepted"],
        "abstained": filtered["abstained"] + [((e[0], e[1]), (0.0,), "equal_directional_frequency") for e in abstained_equal],
        "overlay": filtered["overlay"],
    }


def _normalize_sample_dir(pair: Edge, direction: str | Sequence[str] | None) -> Edge | None:
    if direction is None or direction == "":
        return None
    a, b = pair
    if isinstance(direction, str):
        if direction == "a_to_b":
            return (a, b)
        if direction == "b_to_a":
            return (b, a)
        raise ValueError(f"Unknown direction string {direction!r}")
    if len(direction) != 2:
        raise ValueError(f"Invalid direction tuple {direction!r}")
    u, v = str(direction[0]), str(direction[1])
    if (u, v) == (a, b) or (u, v) == (b, a):
        return (u, v)
    raise ValueError(f"Direction {(u, v)} does not match pair {pair}")


def _acyclic_tie_filter(nodes: Sequence[str], scored: Sequence[tuple[Edge, tuple[Any, ...]]]) -> list[Edge]:
    by_score: dict[tuple[Any, ...], list[Edge]] = defaultdict(list)
    for edge, score in scored:
        by_score[tuple(score)].append(edge)

    accepted: list[Edge] = []
    for score in sorted(by_score, reverse=True):
        group = sorted(by_score[score])
        try:
            PartialGraph.build(nodes, directed=[*accepted, *group])
            accepted.extend(group)
            continue
        except ValueError:
            pass
        indiv = []
        for e in group:
            try:
                PartialGraph.build(nodes, directed=[*accepted, e])
                indiv.append(e)
            except ValueError:
                continue
        if len(indiv) == 1:
            accepted.append(indiv[0])
        elif len(indiv) > 1:
            try:
                PartialGraph.build(nodes, directed=[*accepted, *indiv])
                accepted.extend(indiv)
            except ValueError:
                pass
    return sorted(accepted)


def build_llm_prior_thresholds(
    nodes: Sequence[str],
    m_star: int,
    edge_samples: Mapping[Edge, Sequence[tuple[str | Sequence[str] | None, int]]],
) -> dict[str, list[Edge]]:
    """Construct acyclic nested 5-threshold LLM-as-prior sets L1..L5 for m* in {1, 2, 3}."""
    if m_star not in (1, 2, 3):
        raise ValueError(f"m_star must be in {{1, 2, 3}}, got {m_star}")

    scored_by_label: dict[str, list[tuple[Edge, tuple[int, float]]]] = {lbl: [] for lbl in PRIOR_THRESHOLD_LABELS}
    for raw_pair, samples in sorted(edge_samples.items()):
        pair = _canon_pair(*raw_pair)
        if len(samples) < m_star:
            raise ValueError(f"Pair {pair} has only {len(samples)} samples for m_star={m_star}")
        sub = samples[:m_star]
        ab_tiers: list[int] = []
        ba_tiers: list[int] = []
        for raw_dir, tier in sub:
            d = _normalize_sample_dir(pair, raw_dir)
            if d is None:
                continue
            t = int(tier)
            if not 1 <= t <= 5:
                raise ValueError(f"Verbalized tier must be in 1..5, got {t}")
            if d == pair:
                ab_tiers.append(t)
            else:
                ba_tiers.append(t)

        win_edge: Edge | None = None
        agree = 0
        v_bar = 0.0
        passes: dict[str, bool] = {lbl: False for lbl in PRIOR_THRESHOLD_LABELS}

        if m_star == 1:
            if len(ab_tiers) == 1:
                win_edge, agree, v_bar = pair, 1, float(ab_tiers[0])
            elif len(ba_tiers) == 1:
                win_edge, agree, v_bar = (pair[1], pair[0]), 1, float(ba_tiers[0])
            if win_edge is not None:
                passes = {
                    "L1": v_bar >= 5.0, "L2": v_bar >= 4.0, "L3": v_bar >= 3.0,
                    "L4": v_bar >= 2.0, "L5": v_bar >= 1.0,
                }
        elif m_star == 2:
            if len(ab_tiers) == 2:
                win_edge, agree, v_bar = pair, 2, sum(ab_tiers) / 2.0
            elif len(ba_tiers) == 2:
                win_edge, agree, v_bar = (pair[1], pair[0]), 2, sum(ba_tiers) / 2.0
            elif len(ab_tiers) == 1 and len(ba_tiers) == 1:
                if ab_tiers[0] > ba_tiers[0]:
                    win_edge, agree, v_bar = pair, 1, float(ab_tiers[0])
                elif ba_tiers[0] > ab_tiers[0]:
                    win_edge, agree, v_bar = (pair[1], pair[0]), 1, float(ba_tiers[0])
            elif len(ab_tiers) == 1:
                win_edge, agree, v_bar = pair, 1, float(ab_tiers[0])
            elif len(ba_tiers) == 1:
                win_edge, agree, v_bar = (pair[1], pair[0]), 1, float(ba_tiers[0])
            if win_edge is not None:
                passes = {
                    "L1": agree == 2 and v_bar >= 4.5,
                    "L2": agree == 2 and v_bar >= 3.5,
                    "L3": agree == 2,
                    "L4": agree == 2 or (agree == 1 and v_bar >= 4.0),
                    "L5": agree >= 1,
                }
        else:  # m_star == 3
            if len(ab_tiers) >= 2:
                win_edge, agree, v_bar = pair, len(ab_tiers), sum(ab_tiers) / len(ab_tiers)
            elif len(ba_tiers) >= 2:
                win_edge, agree, v_bar = (pair[1], pair[0]), len(ba_tiers), sum(ba_tiers) / len(ba_tiers)
            if win_edge is not None:
                passes = {
                    "L1": agree == 3 and v_bar >= 4.5,
                    "L2": agree == 3 and v_bar >= 3.5,
                    "L3": agree == 3,
                    "L4": agree == 3 or (agree == 2 and v_bar >= 4.0),
                    "L5": agree >= 2,
                }

        if win_edge is not None:
            for lbl, ok in passes.items():
                if ok:
                    scored_by_label[lbl].append((win_edge, (agree, v_bar)))

    return {lbl: _acyclic_tie_filter(nodes, scored_by_label[lbl]) for lbl in PRIOR_THRESHOLD_LABELS}


def deduplicate_prior_thresholds(
    cohort_priors: Mapping[str, Mapping[str, Sequence[Edge]]],
) -> tuple[str, ...]:
    """Deduplicate thresholds yielding identical edge sets across all scenes, retaining strictest."""
    seen_signatures: set[tuple[tuple[str, tuple[Edge, ...]], ...]] = set()
    retained: list[str] = []
    scene_ids = sorted(cohort_priors)
    for lbl in PRIOR_THRESHOLD_LABELS:
        sig = tuple((sid, tuple(sorted(cohort_priors[sid][lbl]))) for sid in scene_ids)
        if sig not in seen_signatures:
            seen_signatures.add(sig)
            retained.append(lbl)
    return tuple(retained)


class TetradP1V5Runner:
    """Wrapper around pinned Tetrad JAR for BOSS, Bootstrap-BOSS, PC, FGES, Constrained-BOSS, and Prior-BOSS."""

    def __init__(self, env: P1V5StatisticalEnv | None = None):
        self.env = env or P1V5StatisticalEnv()
        if not self.env.tetrad_jar.is_file():
            raise RuntimeError(f"Tetrad JAR missing: {self.env.tetrad_jar}")
        actual = _sha256_file_upper(self.env.tetrad_jar)
        if actual != self.env.tetrad_jar_sha256.upper():
            raise RuntimeError(f"Tetrad JAR SHA-256 mismatch: {actual} != {self.env.tetrad_jar_sha256}")
        jvm_dll = self.env.java_home / "bin" / "server" / "jvm.dll"
        if not jvm_dll.is_file():
            raise RuntimeError(f"JVM DLL missing: {jvm_dll}")
        os.environ["JAVA_HOME"] = str(self.env.java_home)
        os.environ["PATH"] = str(self.env.java_home.parent / "bin") + os.pathsep + os.environ.get("PATH", "")

        self.backend = TetradBackend(self.env.tetrad_jar, self.env.tetrad_jar_sha256)
        from jpype import JClass

        self.FisherZ = JClass("edu.cmu.tetrad.algcomparison.independence.FisherZ")
        self.SemBicScore = JClass("edu.cmu.tetrad.algcomparison.score.SemBicScore")
        self.Fges = JClass("edu.cmu.tetrad.algcomparison.algorithm.oracle.cpdag.Fges")
        self.Knowledge = JClass("edu.cmu.tetrad.data.Knowledge")

    @staticmethod
    def _to_scene_data(scene: P1V5Scene, values: np.ndarray) -> SceneData:
        return SceneData(
            scene_id=scene.scene_id,
            anonymous_names=scene.dag.nodes,
            binary_flags=(False,) * scene.node_count,
            values=np.asarray(values, dtype="<f8"),
        )

    @staticmethod
    def _parse_cpdag(nodes: Sequence[str], java_graph: Any) -> PartialGraph:
        directed: list[Edge] = []
        undirected: list[Edge] = []
        for edge in java_graph.getEdges():
            left = str(edge.getNode1().getName())
            right = str(edge.getNode2().getName())
            m1 = str(edge.getEndpoint1().name())
            m2 = str(edge.getEndpoint2().name())
            if m1 == "TAIL" and m2 == "ARROW":
                directed.append((left, right))
            elif m1 == "ARROW" and m2 == "TAIL":
                directed.append((right, left))
            elif m1 == "TAIL" and m2 == "TAIL":
                undirected.append(_canon_pair(left, right))
            else:
                raise RuntimeError(f"Non-CPDAG marks returned by Tetrad: {m1}-{m2}")
        return PartialGraph.build(nodes, directed=directed, undirected=undirected)

    def _boss_params(self) -> Any:
        import jpype

        params = self.backend.Parameters()
        params.set(self.backend.Params.DEPTH, jpype.JInt(-1))
        params.set(self.backend.Params.PENALTY_DISCOUNT, jpype.JDouble(BOSS_PARAMS["penalty_discount"]))
        params.set(self.backend.Params.TRUNCATION_LIMIT, jpype.JInt(BOSS_PARAMS["truncation_limit"]))
        params.set(self.backend.Params.SINGULARITY_LAMBDA, jpype.JDouble(0.0))
        params.set(self.backend.Params.DO_ONE_EQUATION_ONLY, jpype.JBoolean(False))
        params.set(self.backend.Params.NUM_STARTS, jpype.JInt(1))
        params.set(self.backend.Params.USE_BES, jpype.JBoolean(False))
        params.set(self.backend.Params.USE_DATA_ORDER, jpype.JBoolean(True))
        params.set(self.backend.Params.OUTPUT_CPDAG, jpype.JBoolean(True))
        return params

    def run_single_boss(self, scene: P1V5Scene, values: np.ndarray) -> tuple[PartialGraph, float]:
        t0 = time.perf_counter()
        ds = self.backend.to_java_dataset(self._to_scene_data(scene, values))
        spec = CandidateSpec("single_boss", "boss_basis_bic", True, dict(BOSS_PARAMS))
        graph, _ = self.backend.run(ds, spec)
        return graph, time.perf_counter() - t0

    def run_pc(self, scene: P1V5Scene, values: np.ndarray) -> tuple[PartialGraph, float]:
        import jpype

        t0 = time.perf_counter()
        ds = self.backend.to_java_dataset(self._to_scene_data(scene, values))
        params = self.backend.Parameters()
        params.set(self.backend.Params.DEPTH, jpype.JInt(PC_PARAMS["depth"]))
        params.set(self.backend.Params.ALPHA, jpype.JDouble(PC_PARAMS["alpha"]))
        params.set(self.backend.Params.STABLE_FAS, jpype.JBoolean(PC_PARAMS["stable_fas"]))
        searcher = self.backend.Pc(self.FisherZ())
        return self._parse_cpdag(scene.dag.nodes, searcher.search(ds, params)), time.perf_counter() - t0

    def run_fges(self, scene: P1V5Scene, values: np.ndarray) -> tuple[PartialGraph, float]:
        import jpype

        t0 = time.perf_counter()
        ds = self.backend.to_java_dataset(self._to_scene_data(scene, values))
        params = self.backend.Parameters()
        params.set(self.backend.Params.DEPTH, jpype.JInt(-1))
        params.set(self.backend.Params.PENALTY_DISCOUNT, jpype.JDouble(FGES_PARAMS["penalty_discount"]))
        params.set(self.backend.Params.MAX_DEGREE, jpype.JInt(FGES_PARAMS["max_degree"]))
        params.set(self.backend.Params.SYMMETRIC_FIRST_STEP, jpype.JBoolean(FGES_PARAMS["symmetric_first_step"]))
        params.set(self.backend.Params.FAITHFULNESS_ASSUMED, jpype.JBoolean(FGES_PARAMS["faithfulness_assumed"]))
        searcher = self.Fges(self.SemBicScore())
        return self._parse_cpdag(scene.dag.nodes, searcher.search(ds, params)), time.perf_counter() - t0

    def run_constrained_boss(
        self, scene: P1V5Scene, values: np.ndarray, allowed_edges: Iterable[Edge],
    ) -> tuple[PartialGraph, float]:
        allowed = {_canon_pair(*e) for e in allowed_edges}
        nodes = scene.dag.nodes
        knowledge = self.Knowledge()
        for i, u in enumerate(nodes):
            for v in nodes[i + 1 :]:
                if (u, v) not in allowed:
                    knowledge.setForbidden(u, v)
                    knowledge.setForbidden(v, u)
        t0 = time.perf_counter()
        ds = self.backend.to_java_dataset(self._to_scene_data(scene, values))
        searcher = self.backend.Boss(self.backend.BasisFunctionBicScore())
        searcher.setKnowledge(knowledge)
        graph = self._parse_cpdag(nodes, searcher.search(ds, self._boss_params()))
        if not graph.skeleton.issubset(allowed):
            raise RuntimeError("Constrained-BOSS violated skeleton mask")
        return graph, time.perf_counter() - t0

    def run_boss_with_prior(
        self, scene: P1V5Scene, values: np.ndarray, required_directed_edges: Iterable[Edge],
    ) -> tuple[PartialGraph, float]:
        req = sorted(set((str(u), str(v)) for u, v in required_directed_edges))
        PartialGraph.build(scene.dag.nodes, directed=req)  # fail closed if prior has cycles
        knowledge = self.Knowledge()
        for u, v in req:
            knowledge.setRequired(u, v)
            knowledge.setForbidden(v, u)
        t0 = time.perf_counter()
        ds = self.backend.to_java_dataset(self._to_scene_data(scene, values))
        searcher = self.backend.Boss(self.backend.BasisFunctionBicScore())
        searcher.setKnowledge(knowledge)
        graph = self._parse_cpdag(scene.dag.nodes, searcher.search(ds, self._boss_params()))
        for u, v in req:
            if (v, u) in graph.directed:
                raise RuntimeError(f"Prior-BOSS reversed required edge {(u, v)}")
            if _canon_pair(u, v) in graph.undirected:
                raise RuntimeError(f"Prior-BOSS left required edge undirected {(u, v)}")
        return graph, time.perf_counter() - t0


class MMPCP1V5Runner:
    """Fail-closed wrapper around R 4.4.3 / bnlearn 5.3-20260901 MMPC."""

    def __init__(self, env: P1V5StatisticalEnv | None = None):
        self.env = env or P1V5StatisticalEnv()
        self._rscript = str(self.env.rscript)
        if not self.env.rscript.is_file() and shutil.which(self._rscript) is None:
            raise RuntimeError(f"Rscript missing: {self._rscript}")
        probe = subprocess.run(
            [self._rscript, "-e", "cat(as.character(packageVersion('bnlearn')))"],
            env=self._r_env(),
            capture_output=True,
            text=True,
            timeout=60,
        )
        observed = probe.stdout.strip().replace("-", ".")
        expected = self.env.bnlearn_version.strip().replace("-", ".")
        if probe.returncode != 0 or observed != expected:
            raise RuntimeError(f"bnlearn version mismatch: {probe.stdout!r} != {self.env.bnlearn_version!r} ({probe.stderr})")

    def _r_env(self) -> dict[str, str]:
        env = dict(os.environ)
        env["R_LIBS_USER"] = self.env.r_library.as_posix()
        return env

    def run(self, scene: P1V5Scene, values: np.ndarray) -> tuple[frozenset[Edge], float]:
        t0 = time.perf_counter()
        matrix = np.asarray(values, dtype=float)
        with tempfile.TemporaryDirectory(prefix="p1v5_mmpc_") as tmp:
            tmp_dir = Path(tmp)
            data_path = tmp_dir / "data.tsv"
            out_path = tmp_dir / "result.txt"
            script_path = tmp_dir / "run_mmpc.R"
            np.savetxt(data_path, matrix, delimiter="\t")
            r_code = "\n".join(
                [
                    "args <- commandArgs(trailingOnly=TRUE)",
                    "d <- as.data.frame(read.table(args[[1]], header=FALSE, sep='\\t', check.names=FALSE))",
                    "names(d) <- paste0('X', sprintf('%03d', seq_len(ncol(d))-1))",
                    (
                        f"fit <- bnlearn::mmpc(d, test={MMPC_PARAMS['test']!r}, "
                        f"alpha={MMPC_PARAMS['alpha']!r}, max.sx=NULL, undirected=TRUE)"
                    ),
                    "a <- bnlearn::amat(fit)",
                    "if (!all(a == t(a))) stop('asymmetric MMPC adjacency; fail closed')",
                    "edges <- character(0)",
                    "for (i in seq_len(nrow(a))) for (j in seq_len(ncol(a))) if (i < j && a[i,j] != 0) edges <- c(edges, paste0(colnames(a)[i], '|', colnames(a)[j]))",
                    "writeLines(c(paste(colnames(a), collapse='|'), edges), args[[2]])",
                ]
            )
            script_path.write_text(r_code, encoding="utf-8")
            proc = subprocess.run(
                [self._rscript, script_path.as_posix(), data_path.as_posix(), out_path.as_posix()],
                env=self._r_env(),
                capture_output=True,
                text=True,
                timeout=300,
            )
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip() or "bnlearn::mmpc failed")
            lines = out_path.read_text(encoding="utf-8").splitlines()
            if not lines or lines[0].split("|") != list(scene.dag.nodes):
                raise RuntimeError("MMPC output node mismatch")
            edges = frozenset(_canon_pair(*line.split("|")) for line in lines[1:] if line)
        return edges, time.perf_counter() - t0


def run_scene_statistical_parents(
    scene: P1V5Scene,
    values: np.ndarray | None = None,
    *,
    tetrad: Any,
    mmpc: Any,
    bootstrap_b: int = 200,
    on_bootstrap_step: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    """Execute full P1V5 statistical parent discovery + Bootstrap-BOSS + 3/5 Constrained-BOSS."""
    raw_obs = sample_p1v5_observations(scene, standardize_cols=False) if values is None else np.asarray(values, dtype="<f8")
    std_obs = standardize(raw_obs)

    timings: dict[str, float] = {}
    single_boss, timings["single_boss_s"] = tetrad.run_single_boss(scene, std_obs)
    pc_cpdag, timings["pc_s"] = tetrad.run_pc(scene, std_obs)
    fges_cpdag, timings["fges_s"] = tetrad.run_fges(scene, std_obs)
    mmpc_skel, timings["mmpc_s"] = mmpc.run(scene, raw_obs)

    t_boot0 = time.perf_counter()
    boot_cpdags: list[PartialGraph] = []
    for rep, idxs in iter_bootstrap_indices(
        scene.scene_id, row_count=raw_obs.shape[0], sample_size=raw_obs.shape[0], repetitions=bootstrap_b,
    ):
        boot_vals = standardize_bootstrap_sample(raw_obs, idxs)
        g_rep, _ = tetrad.run_single_boss(scene, boot_vals)
        boot_cpdags.append(g_rep)
        if on_bootstrap_step is not None:
            on_bootstrap_step(rep + 1, bootstrap_b)
    timings["bootstrap_boss_s"] = time.perf_counter() - t_boot0

    boot_agg = aggregate_bootstrap_cpdag_stats(
        scene.dag.nodes, boot_cpdags, adjacency_threshold=BOOTSTRAP_ADJACENCY_THRESHOLD,
    )
    majority_3_of_5 = primary_majority_skeleton(
        {
            "single_boss": sorted(single_boss.skeleton),
            "bootstrap_boss": sorted(boot_agg["skeleton"]),
            "pc": sorted(pc_cpdag.skeleton),
            "mmpc": sorted(mmpc_skel),
            "fges": sorted(fges_cpdag.skeleton),
        },
        scene.dag.nodes,
    )
    constrained_boss, timings["constrained_boss_s"] = tetrad.run_constrained_boss(
        scene, std_obs, majority_3_of_5,
    )
    boot_directional = bootstrap_cpdag_directional_baseline(single_boss, boot_agg["edge_stats"])
    union_skeleton = frozenset(single_boss.skeleton | constrained_boss.skeleton)

    return {
        "scene_id": scene.scene_id,
        "node_count": scene.node_count,
        "bootstrap_b": bootstrap_b,
        "single_boss": single_boss,
        "constrained_boss": constrained_boss,
        "pc_cpdag": pc_cpdag,
        "fges_cpdag": fges_cpdag,
        "mmpc_skeleton": mmpc_skel,
        "majority_3_of_5": majority_3_of_5,
        "union_skeleton": union_skeleton,
        "bootstrap_stats": boot_agg,
        "bootstrap_directional_baseline": boot_directional,
        "timings_s": timings,
    }

