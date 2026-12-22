"""Generate sealed post-publication TEST seed & SHA-256 freeze manifests for OSF Post-DEV Amendment (0 API)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import (  # noqa: E402
    CELL_B_CLASSES,
    allocate_cell_a_strata,
    generate_cohort_scenes,
    select_cell_b_injections,
)

SEALED_POSTPUB_NAMESPACE = "P1V5_POSTPUB_SEALED_SEED_20261209"
SEALED_POSTPUB_COHORT = "SEALED_POSTPUB"

FROZEN_MANIFEST_PATHS: tuple[str, ...] = (
    "data/manifests/p1_v5_step3_1_density_sweep.json",
    "data/manifests/p1_v5_step3_1_dev_topology.json",
    "data/manifests/p1_v5_step3_2_stat_timing.json",
    "data/manifests/p1_v5_step3_2_openai_preflight.json",
    "data/manifests/p1_v5_step3_2_tier2b_preflight.json",
    "data/manifests/p1_v5_dev_statistical_parents/dev_stat_parents.jsonl",
    "data/manifests/p1_v5_dev_statistical_parents/dev_stat_summary.json",
    "data/manifests/p1_v5_test_statistical_parents/test_stat_parents.jsonl",
    "data/manifests/p1_v5_test_statistical_parents/test_stat_summary.json",
    "data/manifests/p1_v5_corpora/dev_cell_a_blocks.jsonl",
    "data/manifests/p1_v5_corpora/dev_corpus_summary.json",
    "data/manifests/p1_v5_corpora/test_cell_a_blocks.jsonl",
    "data/manifests/p1_v5_corpora/test_cell_b_blocks.jsonl",
    "data/manifests/p1_v5_corpora/test_cell_b_injected_blocks.jsonl",
    "data/manifests/p1_v5_corpora/test_corpus_summary.json",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_blind_150.json",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_key_150.json",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_A.jsonl",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_B.jsonl",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_consensus.jsonl",
    "data/manifests/p1_v5_corpora/test_human_audit_r1_score_report.json",
    "data/manifests/p1_v5_step3_3_dev_selection/dev_openai_calls.jsonl",
    "data/manifests/p1_v5_step3_3_dev_selection/dev_selection_summary.json",
    "data/manifests/p1_v5_sealed_postpub_seed_freeze.json",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical_sha256(obj: Any) -> str:
    payload = (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def build_sealed_postpub_freeze() -> dict[str, Any]:
    dev_scenes = generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=10)
    test_scenes = generate_cohort_scenes("TEST", avg_degree=2.5, scenes_per_stratum=20)
    sealed_scenes = generate_cohort_scenes(SEALED_POSTPUB_COHORT, avg_degree=2.5, scenes_per_stratum=20)

    dev_ids = {sc.scene_id for sc in dev_scenes}
    test_ids = {sc.scene_id for sc in test_scenes}
    sealed_ids = {sc.scene_id for sc in sealed_scenes}
    if sealed_ids & dev_ids or sealed_ids & test_ids:
        raise RuntimeError("Scene ID overlap detected between sealed cohort and DEV/TEST")

    cell_a, cell_a_summary = allocate_cell_a_strata(sealed_scenes)
    eligible_counts = {cls: 0 for cls in CELL_B_CLASSES}
    canonical_records: list[dict[str, Any]] = []
    for sc in sealed_scenes:
        inj = select_cell_b_injections(sc, cell_a[sc.scene_id])
        for cls in inj["selected"]:
            eligible_counts[cls] += 1
        canonical_records.append(
            {
                "scene_id": sc.scene_id,
                "stratum_id": sc.stratum_id,
                "node_count": sc.node_count,
                "noise_family": sc.noise_family,
                "dag_directed": sorted([list(e) for e in sc.dag.directed]),
                "oracle_cpdag_directed": sorted([list(e) for e in sc.oracle_cpdag.directed]),
                "oracle_cpdag_undirected": sorted([list(p) for p in sc.oracle_cpdag.undirected]),
                "edge_weights": [[u, v, float(w)] for u, v, w in sc.edge_weights],
                "neutral_aliases": dict(sorted(sc.neutral_aliases.items())),
                "cell_b_selected": inj["selected"],
            }
        )

    return {
        "seed_namespace": SEALED_POSTPUB_NAMESPACE,
        "cohort": SEALED_POSTPUB_COHORT,
        "avg_degree": 2.5,
        "scenes_per_stratum": 20,
        "scene_count": len(sealed_scenes),
        "disjoint_from_dev_and_test": True,
        "never_transmitted_to_external_api": True,
        "cell_a_summary": cell_a_summary,
        "cell_b_eligible_counts": eligible_counts,
        "canonical_topology_sha256": _canonical_sha256(canonical_records),
    }


def main() -> int:
    sealed_payload = build_sealed_postpub_freeze()
    sealed_path = ROOT / "data" / "manifests" / "p1_v5_sealed_postpub_seed_freeze.json"
    sealed_path.write_text(json.dumps(sealed_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    files_table: list[dict[str, Any]] = []
    sha_lines: list[str] = []
    for rel in FROZEN_MANIFEST_PATHS:
        p = ROOT / rel
        if not p.is_file():
            raise FileNotFoundError(f"Missing required pre-TEST frozen artifact: {rel}")
        digest = _sha256_file(p)
        files_table.append({"path": rel, "bytes": p.stat().st_size, "sha256": digest})
        sha_lines.append(f"{digest}  {rel}")

    sha_path = ROOT / "data" / "manifests" / "p1_v5_post_dev_amendment_freeze.sha256"
    sha_path.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    freeze_manifest = {
        "amendment_stage": "POST_DEV_PRE_TEST",
        "locked_parameters": {
            "n_rows": 1000,
            "avg_degree": 2.5,
            "bootstrap_b": 200,
            "selected_m_star": 1,
            "gate_1_status": "GATE_1_FAIL_BENCHMARK_PIVOT",
            "tier_2a_active": False,
            "tier_2b_active": True,
            "tier_2b_model": "anthropic/claude-haiku-5.5",
            "tier_2b_snapshot": "anthropic/claude-haiku-5.5-20261007",
            "tier_2b_provider_route": "Google",
            "tier_2b_upstream_endpoint": "google-vertex/global",
            "tier_2b_zdr": True,
            "tier_2b_data_collection": "deny",
            "tier_2b_fallback_level": "default",
            "tier_2b_40_seed": "P1V5_TIER2B_40_SEED_20261121",
        },
        "sealed_postpub_topology_sha256": sealed_payload["canonical_topology_sha256"],
        "sealed_postpub_cell_b_eligible": sealed_payload["cell_b_eligible_counts"],
        "sha256_manifest_file": "data/manifests/p1_v5_post_dev_amendment_freeze.sha256",
        "sha256_manifest_file_digest": _sha256_file(sha_path),
        "frozen_files": files_table,
    }
    freeze_path = ROOT / "data" / "manifests" / "p1_v5_post_dev_amendment_freeze.json"
    freeze_path.write_text(json.dumps(freeze_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"[POST-DEV FREEZE OK] sealed_scenes={sealed_payload['scene_count']} "
        f"sealed_eligible={sealed_payload['cell_b_eligible_counts']} "
        f"sealed_sha256={sealed_payload['canonical_topology_sha256'][:16]}... "
        f"frozen_files={len(files_table)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

