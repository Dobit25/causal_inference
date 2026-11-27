"""Zero-API resumable Ollama corpus builder for P1V5 DEV (40 scenes) and TEST (80 paired scenes)."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from typing import Any
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import (  # noqa: E402
    CELL_B_CLASSES,
    MIN_ELIGIBLE_SCENES_PER_CLASS,
    allocate_cell_a_strata,
    generate_cohort_scenes,
    select_cell_b_injections,
)
from fourgraph.p1_v5_text_and_audit import (  # noqa: E402
    AUDIT_SAMPLE_SEED,
    OllamaParaphraser,
    build_scene_text_blocks,
    compute_corpus_diversity,
    sample_human_audit_blocks,
)
from fourgraph.semantic_stress_dev_contract import rule_baseline  # noqa: E402


def _seed32(*parts: object) -> int:
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_scene_checkpoints(path: Path) -> dict[str, dict[str, Any]]:
    done: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return done
    valid_lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        done[str(obj["scene_id"])] = obj
        valid_lines.append(json.dumps(obj, sort_keys=True))
    path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")
    return done


def _fetch_ollama_version(base_url: str = "http://127.0.0.1:11434") -> str:
    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/api/version", timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return str(data.get("version", "unknown"))
    except Exception:
        return "unknown"


def _paraphrase_scenes_resumable(
    scenes: list[Any],
    scene_raw_blocks: dict[str, list[dict[str, Any]]],
    *,
    cohort: str,
    cell_tag: str,
    ckpt_jsonl: Path,
    paraphraser: OllamaParaphraser,
) -> dict[str, Any]:
    done = _load_scene_checkpoints(ckpt_jsonl)
    pending = [sc for sc in scenes if sc.scene_id not in done]
    print(f"[{cohort} {cell_tag}] total_scenes={len(scenes)} completed={len(done)} pending={len(pending)}")
    t0 = time.perf_counter()
    if pending:
        with ckpt_jsonl.open("a", encoding="utf-8") as handle:
            for sc in pending:
                raw_blocks = scene_raw_blocks[sc.scene_id]
                sc_seed = _seed32("P1V5_PARA", cohort, cell_tag, sc.scene_id)
                res = paraphraser.paraphrase_corpus(raw_blocks, seed=sc_seed) if raw_blocks else {
                    "blocks": [],
                    "telemetry": {
                        "total_attempts": 0,
                        "mechanical_rejections": 0,
                        "fallback_to_base_count": 0,
                        "verbatim_copy_count": 0,
                        "rejection_reasons": {},
                    },
                }
                rec = {
                    "scene_id": sc.scene_id,
                    "blocks": res["blocks"],
                    "telemetry": res["telemetry"],
                }
                handle.write(json.dumps(rec, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
                done[sc.scene_id] = rec
                tel = res["telemetry"]
                if len(done) % 5 == 0 or len(done) == len(scenes):
                    elapsed = time.perf_counter() - t0
                    print(
                        f"  [{cohort} {cell_tag} {len(done):2d}/{len(scenes)}] "
                        f"last={sc.scene_id} blocks={len(res['blocks'])} "
                        f"fallback={tel['fallback_to_base_count']} elapsed={elapsed:.1f}s"
                    )

    wall_s = time.perf_counter() - t0
    ordered_blocks: list[dict[str, Any]] = []
    agg_reasons: Counter[str] = Counter()
    total_attempts = 0
    total_rejections = 0
    fallback_count = 0
    verbatim_count = 0
    first_pass_count = 0

    for sc in scenes:
        rec = done[sc.scene_id]
        tel = rec["telemetry"]
        total_attempts += int(tel["total_attempts"])
        total_rejections += int(tel["mechanical_rejections"])
        fallback_count += int(tel["fallback_to_base_count"])
        verbatim_count += int(tel["verbatim_copy_count"])
        agg_reasons.update(tel.get("rejection_reasons", {}))
        for blk in rec["blocks"]:
            ordered_blocks.append(blk)
            if not blk["used_base_fallback"] and int(blk["paraphrase_attempts"]) == 1:
                first_pass_count += 1

    n_blocks = len(ordered_blocks)
    return {
        "blocks": ordered_blocks,
        "wall_elapsed_s": wall_s,
        "telemetry": {
            "model": paraphraser.model,
            "temperature": paraphraser.temperature,
            "num_ctx": paraphraser.num_ctx,
            "reject_verbatim_copy": paraphraser.reject_verbatim_copy,
            "block_count": n_blocks,
            "total_attempts": total_attempts,
            "mechanical_rejections": total_rejections,
            "mechanical_rejection_rate": total_rejections / total_attempts if total_attempts else 0.0,
            "first_attempt_pass_count": first_pass_count,
            "first_attempt_pass_rate": first_pass_count / n_blocks if n_blocks else 0.0,
            "accepted_count": n_blocks - fallback_count,
            "accepted_rate": (n_blocks - fallback_count) / n_blocks if n_blocks else 0.0,
            "fallback_to_base_count": fallback_count,
            "verbatim_copy_count": verbatim_count,
            "rejection_reasons": dict(agg_reasons),
        },
        "base_diversity": compute_corpus_diversity([b["base_text"] for b in ordered_blocks]),
        "paraphrase_diversity": compute_corpus_diversity([b["text"] for b in ordered_blocks]),
    }


def _write_blocks_jsonl(path: Path, blocks: list[dict[str, Any]]) -> str:
    with path.open("w", encoding="utf-8") as handle:
        for blk in blocks:
            handle.write(json.dumps(blk, sort_keys=True) + "\n")
    return _sha256_file(path)


def _run_rule_baseline_diagnostic(blocks: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    stats: dict[str, dict[str, int]] = {}
    for b in blocks:
        st = str(b["stratum"])
        row = stats.setdefault(st, {"n": 0, "directed": 0, "correct_dir": 0, "uncertain": 0, "no_ev": 0})
        row["n"] += 1
        rb = rule_baseline(
            {
                "requested_pair": {"pair_id": b["pair_id"], "A": b["alias_a"], "B": b["alias_b"]},
                "sentences": [{"sentence_id": "S1", "text": b["text"]}],
            }
        )
        if rb["status"] == "DIRECTED":
            row["directed"] += 1
            true_src = b["alias_a"] if b["true_directed_edge"][0] == b["canonical_pair"][0] else b["alias_b"]
            if rb["cause"] == true_src:
                row["correct_dir"] += 1
        elif rb["status"] == "PROCESSING_UNCERTAIN":
            row["uncertain"] += 1
        else:
            row["no_ev"] += 1
    return dict(sorted(stats.items()))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build resumable Ollama-paraphrased DEV/TEST corpora (0 external API).")
    parser.add_argument("--cohort", required=True, choices=("DEV", "TEST"), help="Cohort to generate and paraphrase")
    parser.add_argument("--model", default="qwen2.5:7b-instruct-q4_K_M", help="Local Ollama model tag")
    parser.add_argument("--temperature", type=float, default=0.45, help="Paraphrase temperature (default: 0.45)")
    parser.add_argument("--num-ctx", type=int, default=2048, help="Ollama context window")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-request timeout seconds")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_corpora",
        help="Output directory for corpora and checkpoints",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    paraphraser = OllamaParaphraser(
        model=args.model,
        temperature=args.temperature,
        num_ctx=args.num_ctx,
        reject_verbatim_copy=True,
        timeout_s=args.timeout,
    )
    ollama_version = _fetch_ollama_version()

    if args.cohort == "DEV":
        scenes = list(generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=10))
        cell_a_alloc, a_summary = allocate_cell_a_strata(scenes)
        raw_by_scene = {
            sc.scene_id: build_scene_text_blocks(sc, cell_a_alloc[sc.scene_id], cell="A")
            for sc in scenes
        }
        res_a = _paraphrase_scenes_resumable(
            scenes,
            raw_by_scene,
            cohort="DEV",
            cell_tag="CELL_A",
            ckpt_jsonl=args.out_dir / "dev_cell_a_scenes.ckpt.jsonl",
            paraphraser=paraphraser,
        )
        blocks_path = args.out_dir / "dev_cell_a_blocks.jsonl"
        blocks_sha = _write_blocks_jsonl(blocks_path, res_a["blocks"])
        rb_diag = _run_rule_baseline_diagnostic(res_a["blocks"])
        summary = {
            "cohort": "DEV",
            "scene_count": len(scenes),
            "ollama_version": ollama_version,
            "cell_a_allocation": a_summary,
            "telemetry": res_a["telemetry"],
            "wall_elapsed_s": res_a["wall_elapsed_s"],
            "base_diversity": res_a["base_diversity"],
            "paraphrase_diversity": res_a["paraphrase_diversity"],
            "rule_baseline_diagnostic": rb_diag,
            "files": {"dev_cell_a_blocks": str(blocks_path), "dev_cell_a_blocks_sha256": blocks_sha},
        }
        summary_path = args.out_dir / "dev_corpus_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"[DEV CORPUS DONE] blocks={len(res_a['blocks'])} fallback={res_a['telemetry']['fallback_to_base_count']} sha256={blocks_sha}")
        return 0

    # TEST cohort (80 scenes, paired Cell A + Cell B, strictly zero external API)
    scenes = list(generate_cohort_scenes("TEST", avg_degree=2.5, scenes_per_stratum=20))
    cell_a_alloc, a_summary = allocate_cell_a_strata(scenes)
    cell_b_inj_map = {sc.scene_id: select_cell_b_injections(sc, cell_a_alloc[sc.scene_id]) for sc in scenes}
    eligible_counts = {
        cls: sum(1 for inj in cell_b_inj_map.values() if cls in inj["selected"])
        for cls in CELL_B_CLASSES
    }
    if not all(eligible_counts[cls] >= MIN_ELIGIBLE_SCENES_PER_CLASS for cls in CELL_B_CLASSES):
        raise RuntimeError(f"TEST Cell B eligibility below {MIN_ELIGIBLE_SCENES_PER_CLASS}: {eligible_counts}")

    raw_a_by_scene = {
        sc.scene_id: build_scene_text_blocks(sc, cell_a_alloc[sc.scene_id], cell="A")
        for sc in scenes
    }
    res_a = _paraphrase_scenes_resumable(
        scenes,
        raw_a_by_scene,
        cohort="TEST",
        cell_tag="CELL_A",
        ckpt_jsonl=args.out_dir / "test_cell_a_scenes.ckpt.jsonl",
        paraphraser=paraphraser,
    )

    raw_b_all_by_scene = {
        sc.scene_id: build_scene_text_blocks(
            sc, cell_a_alloc[sc.scene_id], cell="B", cell_b_injection=cell_b_inj_map[sc.scene_id]
        )
        for sc in scenes
    }
    raw_b_inj_by_scene = {
        sid: [b for b in blks if b["injection_class"] is not None]
        for sid, blks in raw_b_all_by_scene.items()
    }
    res_b_inj = _paraphrase_scenes_resumable(
        scenes,
        raw_b_inj_by_scene,
        cohort="TEST",
        cell_tag="CELL_B_INJ",
        ckpt_jsonl=args.out_dir / "test_cell_b_inj_scenes.ckpt.jsonl",
        paraphraser=paraphraser,
    )

    # Assemble paired Cell B corpus reusing exact Cell A paraphrased text on non-injected edges
    cell_a_lookup = {(b["scene_id"], b["pair_id"]): b for b in res_a["blocks"]}
    cell_b_inj_lookup = {(b["scene_id"], b["pair_id"]): b for b in res_b_inj["blocks"]}
    test_cell_b_blocks: list[dict[str, Any]] = []
    for sc in scenes:
        for b in raw_b_all_by_scene[sc.scene_id]:
            k = (b["scene_id"], b["pair_id"])
            if b["injection_class"] is not None:
                test_cell_b_blocks.append(cell_b_inj_lookup[k])
            else:
                paired = dict(cell_a_lookup[k])
                paired["cell"] = "B"
                paired["block_id"] = b["block_id"]
                test_cell_b_blocks.append(paired)

    path_a = args.out_dir / "test_cell_a_blocks.jsonl"
    path_b_inj = args.out_dir / "test_cell_b_injected_blocks.jsonl"
    path_b = args.out_dir / "test_cell_b_blocks.jsonl"
    sha_a = _write_blocks_jsonl(path_a, res_a["blocks"])
    sha_b_inj = _write_blocks_jsonl(path_b_inj, res_b_inj["blocks"])
    sha_b = _write_blocks_jsonl(path_b, test_cell_b_blocks)

    audit_r1 = sample_human_audit_blocks(res_a["blocks"], res_b_inj["blocks"], seed=AUDIT_SAMPLE_SEED)
    blind_path = args.out_dir / "test_human_audit_r1_blind_150.json"
    key_path = args.out_dir / "test_human_audit_r1_key_150.json"
    blind_path.write_text(json.dumps(audit_r1["blind_items"], indent=2) + "\n", encoding="utf-8")
    key_path.write_text(json.dumps(audit_r1["grading_key"], indent=2) + "\n", encoding="utf-8")

    summary = {
        "cohort": "TEST",
        "scene_count": len(scenes),
        "ollama_version": ollama_version,
        "cell_a_allocation": a_summary,
        "cell_b_eligible_counts": eligible_counts,
        "cell_a_telemetry": res_a["telemetry"],
        "cell_b_injected_telemetry": res_b_inj["telemetry"],
        "cell_a_base_diversity": res_a["base_diversity"],
        "cell_a_paraphrase_diversity": res_a["paraphrase_diversity"],
        "audit_r1": {
            "seed": AUDIT_SAMPLE_SEED,
            "blind_count": len(audit_r1["blind_items"]),
            "audited_fraction_of_cell_a": 143 / len(res_a["blocks"]) if res_a["blocks"] else 0.0,
            "blind_path": str(blind_path),
            "blind_sha256": _sha256_file(blind_path),
            "key_path": str(key_path),
            "key_sha256": _sha256_file(key_path),
        },
        "files": {
            "test_cell_a_blocks": str(path_a),
            "test_cell_a_blocks_sha256": sha_a,
            "test_cell_b_injected_blocks": str(path_b_inj),
            "test_cell_b_injected_blocks_sha256": sha_b_inj,
            "test_cell_b_blocks": str(path_b),
            "test_cell_b_blocks_sha256": sha_b,
        },
    }
    summary_path = args.out_dir / "test_corpus_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"[TEST CORPUS DONE] cell_a={len(res_a['blocks'])} (fallback={res_a['telemetry']['fallback_to_base_count']}) "
        f"cell_b_inj={len(res_b_inj['blocks'])} (fallback={res_b_inj['telemetry']['fallback_to_base_count']}) "
        f"audit_r1_blind={len(audit_r1['blind_items'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

