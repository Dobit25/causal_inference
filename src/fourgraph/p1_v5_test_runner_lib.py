"""Resumable TEST runner shared library for P1V5 v5.6 Tier 1 & Tier 2(b) (0 API in dry-run/offline modes)."""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from fourgraph.p1_v5_llm_extractor import (
    build_llm_only_request_spec,
    build_p1_request_spec,
)
from fourgraph.p1_v5_scm_generator import (
    NODE_STRATA,
    P1V5Scene,
    generate_cohort_scenes,
)
from fourgraph.p1_v5_statistical_pipeline import tie_group_greedy_filter
from fourgraph.partial_graph import Edge, PartialGraph
from fourgraph.semantic_stress_dev_contract import rule_baseline

TIER2B_40_SEED = "P1V5_TIER2B_40_SEED_20261121"


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def _node_stratum_id(node_count: int) -> str:
    for sid, sizes in NODE_STRATA:
        if node_count in sizes:
            return sid
    raise ValueError(f"Node count {node_count} outside preregistered 8-20 range")


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_dotenv_file(env_path: Path) -> None:
    """Load key=value secrets from .env strictly for live execution after gate confirmation."""
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_resumable_jsonl_cache(
    path: Path,
    *,
    key_fields: tuple[str, ...] = ("scene_id", "cell", "method", "sample_idx"),
) -> dict[tuple[Any, ...], dict[str, Any]]:
    """Load completed JSONL call records, dropping any truncated tail and rewriting cleanly."""
    done: dict[tuple[Any, ...], dict[str, Any]] = {}
    if not path.is_file():
        return done
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        key = tuple(obj[f] for f in key_fields)
        done[key] = obj
    normalized = [json.dumps(row, sort_keys=True) for row in done.values()]
    path.write_text("\n".join(normalized) + ("\n" if normalized else ""), encoding="utf-8")
    return done


def append_jsonl_record(handle: Any, rec: Mapping[str, Any]) -> None:
    """Append one record atomically to an open JSONL checkpoint file."""
    handle.write(json.dumps(rec, sort_keys=True) + "\n")
    handle.flush()
    os.fsync(handle.fileno())


def select_tier2b_stratified_scenes(
    scene_stats: Sequence[Mapping[str, Any]],
    *,
    seed: str = TIER2B_40_SEED,
    per_stratum: int = 10,
) -> list[str]:
    """Deterministically select 10 TEST scenes per node stratum (40 total) under Tier 2(b) seed."""
    by_stratum: dict[str, list[str]] = defaultdict(list)
    for st in scene_stats:
        sid = str(st["scene_id"])
        if not sid.startswith("TEST_"):
            raise ValueError(f"Non-TEST scene forbidden in Tier 2(b): {sid}")
        stratum = _node_stratum_id(len(st["nodes"]))
        by_stratum[stratum].append(sid)

    selected: list[str] = []
    for stratum, _ in NODE_STRATA:
        pool = sorted(
            by_stratum.get(stratum, ()),
            key=lambda sid: hashlib.sha256(f"{seed}|{sid}".encode("utf-8")).hexdigest(),
        )
        if len(pool) < per_stratum:
            raise ValueError(f"Stratum {stratum} has only {len(pool)} scenes (< {per_stratum})")
        selected.extend(pool[:per_stratum])
    return sorted(selected)


def _read_jsonl_list(path: Path) -> list[dict[str, Any]]:
    return [json.loads(raw) for raw in path.read_text(encoding="utf-8").splitlines() if raw.strip()]


def load_test_cohort_inputs(
    *,
    stat_path: Path,
    cell_a_path: Path,
    cell_b_path: Path,
) -> dict[str, Any]:
    """Load the 80 TEST statistical parents + paired Cell A/B corpora and build isolated request specs."""
    stats = sorted(_read_jsonl_list(stat_path), key=lambda r: str(r["scene_id"]))
    if len(stats) != 80 or any(not str(st["scene_id"]).startswith("TEST_") for st in stats):
        raise ValueError(f"Expected 80 TEST_* scenes in {stat_path}, got {len(stats)}")

    blocks_by_cell: dict[str, dict[str, list[dict[str, Any]]]] = {"A": defaultdict(list), "B": defaultdict(list)}
    for cell, path in (("A", cell_a_path), ("B", cell_b_path)):
        for blk in _read_jsonl_list(path):
            sid = str(blk["scene_id"])
            if not sid.startswith("TEST_") or str(blk["cell"]) != cell:
                raise ValueError(f"Corpus block identity mismatch in {path}: {(sid, blk.get('cell'))}")
            blocks_by_cell[cell][sid].append(blk)

    scenes_obj: dict[str, P1V5Scene] = {
        sc.scene_id: sc for sc in generate_cohort_scenes("TEST", avg_degree=2.5, scenes_per_stratum=20)
    }

    specs: dict[tuple[str, str], dict[str, Any]] = {}
    for st in stats:
        sid = str(st["scene_id"])
        sc = scenes_obj[sid]
        if list(sc.dag.nodes) != list(st["nodes"]):
            raise RuntimeError(f"Node list mismatch for {sid}")
        true_skeleton = sorted({_canon_pair(str(u), str(v)) for u, v in st["true_directed"]})
        true_skeleton_lists = [[u, v] for u, v in true_skeleton]

        for cell in ("A", "B"):
            blks = blocks_by_cell[cell][sid]
            oracle_spec = build_p1_request_spec(
                scene_id=sid,
                nodes=list(sc.dag.nodes),
                neutral_aliases=dict(sc.neutral_aliases),
                union_skeleton=true_skeleton_lists,
                blocks=blks,
            )
            oracle_spec["method"] = "Skeleton_Oracle"
            specs[(sid, cell)] = {
                "p1_spec": build_p1_request_spec(
                    scene_id=sid,
                    nodes=list(sc.dag.nodes),
                    neutral_aliases=dict(sc.neutral_aliases),
                    union_skeleton=st["union_skeleton"],
                    blocks=blks,
                ),
                "llm_only_spec": build_llm_only_request_spec(
                    scene_id=sid,
                    nodes=list(sc.dag.nodes),
                    neutral_aliases=dict(sc.neutral_aliases),
                    blocks=blks,
                ),
                "oracle_spec": oracle_spec,
            }

    return {
        "scene_stats": stats,
        "scenes_obj": scenes_obj,
        "blocks_by_cell": blocks_by_cell,
        "specs": specs,
    }


def run_rule_baseline_on_test(
    scene_stats: Sequence[Mapping[str, Any]],
    scenes_obj: Mapping[str, P1V5Scene],
    blocks_by_cell: Mapping[str, Mapping[str, Sequence[Mapping[str, Any]]]],
) -> dict[str, Any]:
    """Evaluate frozen P1V4 rule_baseline() on queried Single-BOSS skeleton edges across TEST Cells A & B (0 API)."""
    results: dict[str, Any] = {}
    for cell in ("A", "B"):
        total_published = 0
        total_errors = 0
        compelled_confirmed = 0
        undirected_accepted = 0
        per_scene: dict[str, dict[str, Any]] = {}

        for st in scene_stats:
            sid = str(st["scene_id"])
            sc = scenes_obj[sid]
            nodes = tuple(st["nodes"])
            sb_dir = frozenset((str(e[0]), str(e[1])) for e in st["single_boss"]["directed"])
            sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in st["single_boss"]["undirected"])
            sb_skel = frozenset(_canon_pair(*e) for e in sb_dir) | sb_undir
            sb_cpdag = PartialGraph.build(nodes, directed=sb_dir, undirected=sb_undir)
            true_dir = frozenset((str(e[0]), str(e[1])) for e in st["true_directed"])

            block_by_pair: dict[Edge, Mapping[str, Any]] = {}
            for blk in blocks_by_cell[cell][sid]:
                cp = blk["canonical_pair"]
                block_by_pair[_canon_pair(str(cp[0]), str(cp[1]))] = blk

            predicted_by_pair: dict[Edge, Edge | None] = {}
            raw_statuses: dict[str, str] = {}
            for pair in sorted(sb_skel):
                aa, ab = sc.neutral_aliases[pair[0]], sc.neutral_aliases[pair[1]]
                blk = block_by_pair.get(pair)
                sentences = [{"sentence_id": "S1", "text": str(blk["text"])}] if blk is not None else []
                rb = rule_baseline(
                    {
                        "requested_pair": {"pair_id": f"{pair[0]}__{pair[1]}", "A": aa, "B": ab},
                        "sentences": sentences,
                    }
                )
                raw_statuses[f"{pair[0]}__{pair[1]}"] = str(rb["status"])
                if rb["status"] == "DIRECTED":
                    pred = pair if rb["cause"] == aa else (pair[1], pair[0])
                    predicted_by_pair[pair] = pred
                else:
                    predicted_by_pair[pair] = None

            published_compelled: list[list[str]] = []
            for e in sorted(sb_dir):
                pair = _canon_pair(*e)
                if predicted_by_pair.get(pair) == e:
                    published_compelled.append([e[0], e[1]])

            undir_candidates = [
                (predicted_by_pair[pair], (1,))
                for pair in sorted(sb_undir)
                if predicted_by_pair.get(pair) is not None
            ]
            filtered = tie_group_greedy_filter(sb_cpdag, undir_candidates)  # type: ignore[arg-type]
            published_undir = [[e[0], e[1]] for e, _ in filtered["accepted"]]
            all_pub = [tuple(e) for e in published_compelled + published_undir]
            scene_errs = sum(1 for e in all_pub if e not in true_dir)

            compelled_confirmed += len(published_compelled)
            undirected_accepted += len(published_undir)
            total_published += len(all_pub)
            total_errors += scene_errs
            per_scene[sid] = {
                "published_compelled": published_compelled,
                "published_undirected": published_undir,
                "published_count": len(all_pub),
                "errors": scene_errs,
                "raw_statuses": raw_statuses,
            }

        results[f"cell_{cell}"] = {
            "total_published": total_published,
            "total_errors": total_errors,
            "compelled_confirmed": compelled_confirmed,
            "undirected_accepted": undirected_accepted,
            "per_scene": per_scene,
        }
    return results

