"""Offline end-to-end tests for P1V5 v5.6 text, filter, audit, and frozen scorer wiring (0 API)."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from fourgraph.p1_v5_scm_generator import (
    NODE_STRATA,
    PHENOMENON_STRATA,
    SUPPORTED_STRATA,
    allocate_cell_a_strata,
    generate_cohort_scenes,
    select_cell_b_injections,
)
from fourgraph.p1_v5_scoring_replay import digest, llm_only_acyclic, score_simulation_fixture
from fourgraph.p1_v5_statistical_pipeline import (
    build_llm_prior_thresholds,
    tie_group_greedy_filter,
)
from fourgraph.p1_v5_text_and_audit import (
    AUDIT_LABELS,
    AUDIT_QUOTAS_CELL_A,
    OllamaParaphraser,
    _template_sentences,
    build_scene_text_blocks,
    compute_corpus_diversity,
    mechanical_filter_text,
    sample_human_audit_blocks,
    score_two_human_audit,
)
from fourgraph.partial_graph import PartialGraph
from fourgraph.semantic_stress_dev_contract import rule_baseline


def test_text_generation_mechanical_filter_and_diversity() -> None:
    scenes = generate_cohort_scenes("TXT", avg_degree=2.5, scenes_per_stratum=1)
    cell_a, _ = allocate_cell_a_strata(scenes)

    all_blocks_a = []
    all_blocks_b = []
    for sc in scenes:
        ba = build_scene_text_blocks(sc, cell_a[sc.scene_id], cell="A")
        all_blocks_a.extend(ba)
        inj = select_cell_b_injections(sc, cell_a[sc.scene_id])
        bb = build_scene_text_blocks(sc, cell_a[sc.scene_id], cell="B", cell_b_injection=inj)
        all_blocks_b.extend(bb)

    # Absent edges emit 0 blocks; every non-absent edge passes mechanical filter on its base text
    expected_non_absent = sum(
        1 for sc in scenes for st in cell_a[sc.scene_id].values() if st != "absent"
    )
    assert len(all_blocks_a) == expected_non_absent
    for blk in all_blocks_a:
        res = mechanical_filter_text(
            text=blk["base_text"],
            alias_a=blk["alias_a"],
            alias_b=blk["alias_b"],
            stratum=blk["stratum"],
        )
        assert res["passed"], f"Base text failed mechanical filter: {blk} -> {res}"

    # Verify filter rejects boilerplate, raw node IDs, missing aliases, and negation inside supported
    bad_raw = mechanical_filter_text(
        text="X000 directly drives Bramin.", alias_a="Aethel", alias_b="Bramin", stratum="direct_paraphrase_passive",
    )
    assert not bad_raw["passed"] and "raw_canonical_node_id_leak" in bad_raw["reasons"]
    bad_neg = mechanical_filter_text(
        text="Aethel does not cause Bramin.", alias_a="Aethel", alias_b="Bramin", stratum="direct_paraphrase_passive",
    )
    assert not bad_neg["passed"] and "forbidden_negation_in_supported" in bad_neg["reasons"]

    # Cell B injected blocks use direct reversed statements & pass direct filter
    injected_only = [b for b in all_blocks_b if b["injection_class"] is not None]
    assert len(injected_only) >= 1
    for blk in injected_only:
        assert mechanical_filter_text(
            text=blk["base_text"],
            alias_a=blk["alias_a"],
            alias_b=blk["alias_b"],
            stratum="direct_paraphrase_passive",
        )["passed"]

    div = compute_corpus_diversity([b["base_text"] for b in all_blocks_a])
    assert 0.0 < div["distinct_1"] <= 1.0
    assert 0.0 <= div["self_bleu_4"] <= 1.0

    # Ensure all 6 template variants across every text-bearing stratum pass mechanical_filter_text
    # and prompts never leak raw internal stratum identifiers
    for st in PHENOMENON_STRATA[:-1]:
        seen_texts = set()
        for idx in range(1, 60):
            sents = _template_sentences(st, "Aethel", "Bramin", idx)
            joined = " ".join(s["text"] for s in sents)
            seen_texts.add(joined)
            assert mechanical_filter_text(
                text=joined, alias_a="Aethel", alias_b="Bramin", stratum=st,
            )["passed"], f"Template failed mechanical filter for {st}: {joined}"
        assert len(seen_texts) == 6, f"Expected 6 distinct variants for {st}, got {len(seen_texts)}"

        prompt = OllamaParaphraser.build_prompt(
            {"alias_a": "Aethel", "alias_b": "Bramin", "stratum": st, "base_text": next(iter(seen_texts))}
        )
        instruction = prompt.split("Example 1 Input:")[0]
        assert st not in instruction, f"Prompt instruction leaked raw stratum name {st!r}: {instruction}"
        assert "Example 1 Input:" in prompt and "Example 2 Output:" in prompt
    sent_prompt = OllamaParaphraser.build_sentence_prompt("Field logs isolate Aethel as the driver.", "Aethel", "Bramin")
    assert "Example 1 Input:" in sent_prompt and "Example 2 Output:" in sent_prompt


def test_ollama_paraphraser_retry_telemetry_and_fallback() -> None:
    scenes = generate_cohort_scenes("OLL", avg_degree=2.5, scenes_per_stratum=1)
    cell_a, _ = allocate_cell_a_strata(scenes[:1])
    blocks = build_scene_text_blocks(scenes[0], cell_a[scenes[0].scene_id], cell="A")[:2]

    calls = {"n": 0}

    def mock_transport(url: str, payload: dict, timeout_s: float) -> str:
        calls["n"] += 1
        assert payload["think"] is False
        # First attempt returns boilerplate (rejected mechanically), second succeeds
        if calls["n"] == 1:
            return f"Here is a paraphrase: {blocks[0]['base_text']}"
        return f"Observational records confirm that {blocks[1]['base_text']}" if calls["n"] > 2 else blocks[0]["base_text"]

    paraphraser = OllamaParaphraser(max_attempts=2, transport=mock_transport)
    out = paraphraser.paraphrase_corpus(blocks)
    assert out["telemetry"]["block_count"] == 2
    assert out["telemetry"]["mechanical_rejections"] >= 1
    assert out["telemetry"]["fallback_to_base_count"] == 0

    # Verify reject_verbatim_copy=True forces retry on exact copy before accepting genuine rewrite
    copy_calls = {"n": 0}
    sample_blk = {
        "block_id": "COPY_TEST",
        "alias_a": "Aethel",
        "alias_b": "Bramin",
        "stratum": "direct_paraphrase_passive",
        "base_text": "Bramin is directly driven by Aethel.",
    }

    def copy_then_rewrite(url: str, payload: dict, timeout_s: float) -> str:
        copy_calls["n"] += 1
        if copy_calls["n"] == 1:
            return "Bramin is directly driven by Aethel."
        return "Empirical tests demonstrate that Aethel directly regulates Bramin."

    strict_para = OllamaParaphraser(max_attempts=2, reject_verbatim_copy=True, transport=copy_then_rewrite)
    strict_out = strict_para.paraphrase_corpus([sample_blk])
    assert strict_out["telemetry"]["fallback_to_base_count"] == 0
    assert strict_out["telemetry"]["verbatim_copy_count"] == 0
    assert strict_out["telemetry"]["rejection_reasons"]["verbatim_copy_of_base"] == 1


def test_human_audit_sampling_scoring_and_cli(tmp_path: Path) -> None:
    scenes = generate_cohort_scenes("AUD", avg_degree=2.5, scenes_per_stratum=12)
    cell_a, _ = allocate_cell_a_strata(scenes)
    blocks_a = []
    blocks_b = []
    for sc in scenes:
        blocks_a.extend(build_scene_text_blocks(sc, cell_a[sc.scene_id], cell="A"))
        inj = select_cell_b_injections(sc, cell_a[sc.scene_id])
        blocks_b.extend(build_scene_text_blocks(sc, cell_a[sc.scene_id], cell="B", cell_b_injection=inj))

    sampled = sample_human_audit_blocks(blocks_a, blocks_b)
    blind, key = sampled["blind_items"], sampled["grading_key"]
    assert len(blind) == 150 and len(key) == 150
    for item in blind:
        assert set(item) == {"audit_index", "block_id", "alias_a", "alias_b", "text"}

    # Verify non-interactive audit CLI validator succeeds on blind payload
    blind_path = tmp_path / "blind_audit.json"
    out_jsonl = tmp_path / "annotator_A.jsonl"
    blind_path.write_text(json.dumps(blind), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve().parents[1] / "scripts" / "run_p1_v5_human_audit.py"),
            "--input", str(blind_path),
            "--annotator", "A",
            "--out", str(out_jsonl),
            "--verify-input",
        ],
        capture_output=True, text=True, check=True,
    )
    assert "[AUDIT INPUT OK] items=150" in proc.stdout

    # Score near-perfect 2-human annotations (1 flip in hypothesis passes <=1/35)
    cons = {r["block_id"]: r["construction_label"] for r in key}
    ann_a = dict(cons)
    ann_b = dict(cons)
    hyp_row = next(r for r in key if r["audit_stratum"] == "hypothesis")
    cons[hyp_row["block_id"]] = "A_TO_B_DIRECT"
    ann_a[hyp_row["block_id"]] = "A_TO_B_DIRECT"
    ann_b[hyp_row["block_id"]] = "A_TO_B_DIRECT"

    scored = score_two_human_audit(key, cons, ann_a, ann_b)
    assert scored["total_blocks"] == 150
    assert scored["coarse_screen_passed"] is True
    assert scored["per_stratum"]["hypothesis"]["consensus_flips"] == 1
    assert scored["cohens_kappa"] > 0.95
    assert scored["gwets_ac1"] > 0.95


def test_end_to_end_offline_integration_into_frozen_scorer() -> None:
    """Connect SCM generator + 7-stratum text + pinned rule_baseline() + calibrated p1_v5 scorer (0 API)."""
    scenes = generate_cohort_scenes("E2E", avg_degree=2.5, scenes_per_stratum=20)
    cell_a, _ = allocate_cell_a_strata(scenes)

    records = []
    priors = []
    for idx, sc in enumerate(scenes):
        fixture_scene = f"FIXTURE_{idx:03d}"
        nodes = list(sc.dag.nodes)
        scm_edges = [list(e) for e in sorted(sc.dag.directed)]
        # Align parent skeleton cleanly on true skeleton so unit test stays pure Python (0 JVM/R)
        parent_cpdag = sc.oracle_cpdag
        queried_pairs = [list(p) for p in sorted(parent_cpdag.skeleton)]
        parent_pairs = [list(p) for p in sorted(parent_cpdag.skeleton)]
        supported = [
            list(tuple(sorted(e)))
            for e, st in sorted(cell_a[sc.scene_id].items())
            if st in SUPPORTED_STRATA and tuple(sorted(e)) in parent_cpdag.skeleton
        ]

        blocks = build_scene_text_blocks(sc, cell_a[sc.scene_id], cell="A")
        by_pair = {tuple(b["canonical_pair"]): b for b in blocks}

        # Pinned non-templated rule_baseline() predictions on queried skeleton edges
        parser_cands = []
        for a, b in sorted(parent_cpdag.skeleton):
            blk = by_pair.get((a, b))
            if blk is None:
                continue
            task = {
                "requested_pair": {"pair_id": blk["pair_id"], "A": blk["alias_a"], "B": blk["alias_b"]},
                "sentences": blk["sentences"],
            }
            rb = rule_baseline(task)
            if rb["status"] == "DIRECTED":
                edge = (a, b) if rb["cause"] == blk["alias_a"] else (b, a)
                if (a, b) in parent_cpdag.undirected:
                    parser_cands.append((edge, (1,)))
        parser_res = tie_group_greedy_filter(parent_cpdag, parser_cands)
        parser_pub = [list(e) for e in sorted(parent_cpdag.directed)] + [list(e) for e, _ in parser_res["accepted"]]
        parser_scores = [(2, 100) for _ in sorted(parent_cpdag.directed)] + [(1, 50) for _ in parser_res["accepted"]]

        # Primary p1v5 & bootstrap & llm_only synthetic candidates filtered through tie_group_greedy_filter
        p1_cands = [(e, (5, 100)) for e in sorted(sc.dag.directed) if _pair_in_undir(e, parent_cpdag)]
        p1_res = tie_group_greedy_filter(parent_cpdag, p1_cands)
        p1_pub = [list(e) for e in sorted(parent_cpdag.directed)] + [list(e) for e, _ in p1_res["accepted"]]
        p1_scores = [(6, 100) for _ in sorted(parent_cpdag.directed)] + [(5, 90) for _ in p1_res["accepted"]]

        boot_pub = [list(e) for e in sorted(parent_cpdag.directed)]
        boot_scores = [(5, 80) for _ in boot_pub]

        # Give llm_only distinct acyclic error behavior on reversed edges so score_cell_a triggers realistically
        llm_only_edges = list(sorted(sc.dag.directed))
        for i, e in enumerate(list(llm_only_edges)):
            if i % 3 == 0 and cell_a[sc.scene_id][e] not in SUPPORTED_STRATA:
                llm_only_edges[i] = (e[1], e[0])
                if not llm_only_acyclic(nodes, llm_only_edges):
                    llm_only_edges[i] = e
        llm_only_pub = [list(e) for e in llm_only_edges]
        llm_only_scores = [(4 - (i % 2),) for i, _ in enumerate(llm_only_pub)]

        method_payloads = {
            "p1v5": (parent_pairs, p1_pub, p1_scores),
            "bootstrap": (parent_pairs, boot_pub, boot_scores),
            "llm_only": (None, llm_only_pub, llm_only_scores),
            "parser": (parent_pairs, parser_pub, parser_scores),
        }
        p1v5_ctx_sha = None
        for method, (pp, pub, sc_vals) in method_payloads.items():
            ctx = {
                "scene": fixture_scene,
                "method": method,
                "nodes": nodes,
                "scm_edges": scm_edges,
                "supported": supported,
                "queried_pairs": queried_pairs,
                "parent_pairs": pp,
            }
            csha = digest(ctx)
            if method == "p1v5":
                p1v5_ctx_sha = csha
            records.append(
                {
                    "context": ctx,
                    "prediction": {
                        "scene": fixture_scene,
                        "method": method,
                        "context_sha256": csha,
                        "published": pub,
                        "scores": sc_vals,
                    },
                }
            )

        # Nested 5-threshold LLM-as-prior sets (m* = 1) matching priors schema
        prior_samples = {
            tuple(sorted(e)): [(e, 5 - (i % 5))]
            for i, e in enumerate(sorted(parent_cpdag.skeleton))
        }
        prior_sets = build_llm_prior_thresholds(nodes, 1, prior_samples)
        for t_idx, lbl in enumerate(("L1", "L2", "L3", "L4", "L5"), start=1):
            req = [list(e) for e in prior_sets[lbl]]
            priors.append(
                {
                    "threshold": t_idx,
                    "scene": fixture_scene,
                    "context_sha256": p1v5_ctx_sha,
                    "required": req,
                    "published": req,
                }
            )

    rng = np.random.default_rng(12345)
    base_draws = rng.integers(0, len(scenes), size=(200, len(scenes)), dtype=np.int64)
    draws = np.repeat(base_draws, 50, axis=0)
    scored = score_simulation_fixture(
        records,
        priors,
        draws,
        tail_sets={
            "calibrated": (Fraction(9, 10), {"rq2_llm_only": Fraction(1, 40), "rq2_parser": Fraction(1, 40)}),
            "nominal": (Fraction(1), {"rq2_llm_only": Fraction(1, 40), "rq2_parser": Fraction(1, 40)}),
        },
    )
    assert set(scored) == {"calibrated", "nominal"}
    assert scored["calibrated"]["rq1_bootstrap"]["alpha"] == "3/200"
    assert scored["nominal"]["rq1_bootstrap"]["alpha"] == "1/60"
    assert scored["calibrated"]["rq2_parser"]["alpha"] == "1/40"


def _pair_in_undir(edge: tuple[str, str], cpdag: PartialGraph) -> bool:
    pair = (edge[0], edge[1]) if edge[0] < edge[1] else (edge[1], edge[0])
    return pair in cpdag.undirected
