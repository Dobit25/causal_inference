"""P1V5 v5.6 7-stratum text generator, mechanical filter, Ollama paraphraser, and 2-human audit helpers (0 API)."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
import math
import re
from typing import Any, Callable, Iterable, Mapping, Sequence
import urllib.request

from scipy.stats import beta

from fourgraph.p1_v5_scm_generator import (
    PHENOMENON_STRATA,
    SUPPORTED_STRATA,
    P1V5Scene,
)
from fourgraph.partial_graph import Edge

AUDIT_SAMPLE_SEED = "P1V5_AUDIT_SAMPLE_SEED_20261121"
AUDIT_LABELS: tuple[str, ...] = (
    "A_TO_B_DIRECT",
    "B_TO_A_DIRECT",
    "NEGATED",
    "HYPOTHETICAL_UNCERTAIN",
    "ASSOCIATION_OR_INDIRECT",
    "CONFLICT_OR_ABSENT",
)
AUDIT_QUOTAS_CELL_A: dict[str, int] = {
    "negation_retraction": 35,
    "hypothesis": 35,
    "association_indirect": 35,
    "multisentence": 15,
    "internal_conflict": 15,
    "direct_paraphrase_passive": 8,
}
AUDIT_QUOTA_CELL_B_INJECTED = 7
HIGH_RISK_AUDIT_STRATA: frozenset[str] = frozenset(
    {"negation_retraction", "hypothesis", "association_indirect"}
)

_RAW_ID_RE = re.compile(r"\bX\d{2,}\b")
_BOILERPLATE_RE = re.compile(r"(?:```|\bas an ai\b|\bhere is\b|\bparaphrase\s*:|\bnote\s*:)", re.IGNORECASE)
_NEGATION_RE = re.compile(
    r"\b(?:not|no|neither|nor|never|denies|denied|rejects|rejected|rules out|ruled out|cannot|fails to|without)\b",
    re.IGNORECASE,
)
_HYPOTHESIS_RE = re.compile(
    r"\b(?:might|may|could|hypothes\w*|untested|if|unconfirmed|possibly|whether|speculat\w*|tentative\w*)\b",
    re.IGNORECASE,
)
_ASSOC_RE = re.compile(
    r"\b(?:associated|correlat\w*|co-occur\w*|indirect\w*|mediated|through|via|precedes|follows|common cause)\b",
    re.IGNORECASE,
)
_CONFLICT_RE = re.compile(
    r"\b(?:conflict\w*|contradict\w*|disagree\w*|opposing|incompatible|unresolved|dispute\w*|however|in contrast)\b",
    re.IGNORECASE,
)
_DIRECT_CUE_RE = re.compile(
    r"\b(?:causes?|drives?|controls?|activates?|changes?|sets?|determines?|governs?|modulates?|alters?|shifts?|triggers?|affects?|influences?|forces?|produces?|caused by|driven by|controlled by|activated by|determined by)\b",
    re.IGNORECASE,
)


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def _construction_label(stratum: str, src: str, dst: str, canon_pair: Edge) -> str:
    if stratum in SUPPORTED_STRATA:
        return "A_TO_B_DIRECT" if (src, dst) == canon_pair else "B_TO_A_DIRECT"
    if stratum == "negation_retraction":
        return "NEGATED"
    if stratum == "hypothesis":
        return "HYPOTHETICAL_UNCERTAIN"
    if stratum == "association_indirect":
        return "ASSOCIATION_OR_INDIRECT"
    if stratum == "internal_conflict":
        return "CONFLICT_OR_ABSENT"
    raise ValueError(f"Unsupported text stratum: {stratum}")


def _template_sentences(stratum: str, src_name: str, dst_name: str, block_idx: int) -> list[dict[str, str]]:
    prefix = f"B{block_idx:03d}"
    if stratum == "direct_paraphrase_passive":
        if block_idx % 2 == 0:
            s1 = f"{dst_name} is directly driven by {src_name}."
        else:
            s1 = f"{src_name} directly causes changes in {dst_name}."
        return [{"sentence_id": f"{prefix}_S1", "text": s1}]
    if stratum == "multisentence":
        return [
            {"sentence_id": f"{prefix}_S1", "text": f"{src_name} is the input to this pair."},
            {"sentence_id": f"{prefix}_S2", "text": f"That input directly affects {dst_name}."},
        ]
    if stratum == "negation_retraction":
        return [{"sentence_id": f"{prefix}_S1", "text": f"Follow-up testing denies that {src_name} directly causes {dst_name}; {src_name} does not drive {dst_name}."}]
    if stratum == "hypothesis":
        return [{"sentence_id": f"{prefix}_S1", "text": f"Analysts hypothesize that {src_name} might influence {dst_name}, though this remains unconfirmed."}]
    if stratum == "association_indirect":
        return [{"sentence_id": f"{prefix}_S1", "text": f"Measurements of {src_name} are correlated with {dst_name}, mediated indirectly via an unmeasured common cause."}]
    if stratum == "internal_conflict":
        return [
            {"sentence_id": f"{prefix}_S1", "text": f"Report A indicates {src_name} affects {dst_name}."},
            {"sentence_id": f"{prefix}_S2", "text": f"However, Report B reports opposing accounts that contradict any direct link between {src_name} and {dst_name}, leaving the claim unresolved."},
        ]
    raise ValueError(f"No text template for stratum={stratum}")


def build_scene_text_blocks(
    scene: P1V5Scene,
    cell_a_strata: Mapping[Edge, str],
    *,
    cell: str = "A",
    cell_b_injection: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate deterministic Cell A or Cell B text blocks for all non-absent edges in a scene."""
    if cell not in ("A", "B"):
        raise ValueError(f"cell must be 'A' or 'B', got {cell!r}")
    if cell == "B" and cell_b_injection is None:
        raise ValueError("cell='B' requires cell_b_injection mapping")

    injected_by_edge: dict[Edge, str] = {}
    if cell == "B" and cell_b_injection is not None:
        for cls, raw_edge in cell_b_injection["selected"].items():
            injected_by_edge[(str(raw_edge[0]), str(raw_edge[1]))] = str(cls)

    blocks: list[dict[str, Any]] = []
    block_idx = 0
    for edge in sorted(scene.dag.directed):
        stratum = cell_a_strata[edge]
        if stratum == "absent":
            continue
        block_idx += 1
        pair = _canon_pair(*edge)
        alias_a = scene.neutral_aliases[pair[0]]
        alias_b = scene.neutral_aliases[pair[1]]

        inj_class = injected_by_edge.get(edge)
        if inj_class is not None:
            # Inject reversed direct factual claim (dst -> src)
            src_node, dst_node = edge[1], edge[0]
            eff_stratum = "direct_paraphrase_passive"
            src_alias = scene.neutral_aliases[src_node]
            dst_alias = scene.neutral_aliases[dst_node]
            sentences = [
                {"sentence_id": f"B{block_idx:03d}_S1", "text": f"{dst_alias} is directly driven by {src_alias}."}
            ]
            label = _construction_label(eff_stratum, src_node, dst_node, pair)
        else:
            src_node, dst_node = edge
            eff_stratum = stratum
            sentences = _template_sentences(
                eff_stratum, scene.neutral_aliases[src_node], scene.neutral_aliases[dst_node], block_idx
            )
            label = _construction_label(eff_stratum, src_node, dst_node, pair)

        pair_id = f"{pair[0]}__{pair[1]}"
        text = " ".join(s["text"] for s in sentences)
        blocks.append(
            {
                "block_id": f"{scene.scene_id}|cell{cell}|{pair_id}",
                "scene_id": scene.scene_id,
                "cell": cell,
                "canonical_pair": list(pair),
                "pair_id": pair_id,
                "true_directed_edge": list(edge),
                "alias_a": alias_a,
                "alias_b": alias_b,
                "stratum": stratum,
                "injection_class": inj_class,
                "construction_label": label,
                "sentences": sentences,
                "base_text": text,
                "text": text,
            }
        )
    return blocks


def _word_present(word: str, text: str) -> bool:
    pat = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
    return pat.search(text) is not None


def _sentence_count(text: str) -> int:
    parts = [p.strip() for p in re.split(r"[.!?]+", text) if p.strip()]
    return len(parts)


def mechanical_filter_text(
    *,
    text: str,
    alias_a: str,
    alias_b: str,
    stratum: str,
) -> dict[str, Any]:
    """100% mechanical pre-freeze check (zero LLM filter)."""
    reasons: list[str] = []
    if not text or not text.strip():
        return {"passed": False, "reasons": ["empty_text"]}
    if not _word_present(alias_a, text):
        reasons.append(f"missing_alias_a:{alias_a}")
    if not _word_present(alias_b, text):
        reasons.append(f"missing_alias_b:{alias_b}")
    if _RAW_ID_RE.search(text):
        reasons.append("raw_canonical_node_id_leak")
    if _BOILERPLATE_RE.search(text):
        reasons.append("llm_boilerplate_detected")

    if stratum == "direct_paraphrase_passive":
        if _NEGATION_RE.search(text):
            reasons.append("forbidden_negation_in_supported")
        if _HYPOTHESIS_RE.search(text):
            reasons.append("forbidden_hypothesis_in_supported")
        if _CONFLICT_RE.search(text):
            reasons.append("forbidden_conflict_in_supported")
        if _ASSOC_RE.search(text):
            reasons.append("forbidden_association_in_supported")
        if not _DIRECT_CUE_RE.search(text):
            reasons.append("missing_direct_causal_cue")
    elif stratum == "multisentence":
        if _sentence_count(text) < 2:
            reasons.append("fewer_than_two_sentences")
        if _NEGATION_RE.search(text) or _HYPOTHESIS_RE.search(text) or _CONFLICT_RE.search(text):
            reasons.append("forbidden_non_support_cue_in_multisentence")
    elif stratum == "negation_retraction":
        if not _NEGATION_RE.search(text):
            reasons.append("missing_negation_cue")
    elif stratum == "hypothesis":
        if not _HYPOTHESIS_RE.search(text):
            reasons.append("missing_hypothesis_cue")
    elif stratum == "association_indirect":
        if not _ASSOC_RE.search(text):
            reasons.append("missing_association_indirect_cue")
    elif stratum == "internal_conflict":
        if not _CONFLICT_RE.search(text):
            reasons.append("missing_conflict_cue")
    else:
        reasons.append(f"unknown_or_non_text_stratum:{stratum}")

    return {"passed": not reasons, "reasons": reasons}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_']+", text.lower())


def _ngrams(tokens: Sequence[str], n: int) -> Counter[tuple[str, ...]]:
    if len(tokens) < n:
        return Counter()
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def compute_corpus_diversity(texts: Sequence[str]) -> dict[str, Any]:
    """Compute distinct-1/2/3 and smoothed self-BLEU-4 across generated corpus texts."""
    tokenized = [_tokenize(t) for t in texts if t.strip()]
    if not tokenized:
        raise ValueError("Cannot compute diversity on empty corpus")

    distinct: dict[str, float] = {}
    for n in (1, 2, 3):
        all_grams = []
        for toks in tokenized:
            for i in range(max(0, len(toks) - n + 1)):
                all_grams.append(tuple(toks[i : i + n]))
        distinct[f"distinct_{n}"] = (len(set(all_grams)) / len(all_grams)) if all_grams else 0.0

    # Smoothed sentence self-BLEU-4 (Chen & Cherry add-1 smoothing for n >= 2)
    self_bleus: list[float] = []
    if len(tokenized) >= 2:
        all_refs = [
            {n: _ngrams(toks, n) for n in (1, 2, 3, 4)}
            for toks in tokenized
        ]
        for idx, cand in enumerate(tokenized):
            if not cand:
                continue
            ref_max: dict[int, Counter[tuple[str, ...]]] = {n: Counter() for n in (1, 2, 3, 4)}
            for j, ref in enumerate(all_refs):
                if j == idx:
                    continue
                for n in (1, 2, 3, 4):
                    for gram, cnt in ref[n].items():
                        if cnt > ref_max[n][gram]:
                            ref_max[n][gram] = cnt
            log_prec_sum = 0.0
            for n in (1, 2, 3, 4):
                cand_n = _ngrams(cand, n)
                total = sum(cand_n.values())
                clipped = sum(min(cnt, ref_max[n][gram]) for gram, cnt in cand_n.items())
                prec = (clipped + 1.0) / (total + 1.0)
                log_prec_sum += math.log(prec)
            self_bleus.append(math.exp(0.25 * log_prec_sum))
    return {
        "text_count": len(tokenized),
        **distinct,
        "self_bleu_4": sum(self_bleus) / len(self_bleus) if self_bleus else 0.0,
    }


def _default_ollama_transport(url: str, payload: dict[str, Any], timeout_s: float) -> str:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return str(body["response"]).strip()


class OllamaParaphraser:
    """Local Ollama paraphraser with mechanical pre-freeze filtering and rejection logging."""

    def __init__(
        self,
        *,
        model: str = "qwen2.5:7b-instruct-q4_K_M",
        temperature: float = 0.45,
        base_url: str = "http://127.0.0.1:11434",
        timeout_s: float = 60.0,
        max_attempts: int = 4,
        transport: Callable[[str, dict[str, Any], float], str] | None = None,
    ):
        self.model = model
        self.temperature = float(temperature)
        self.base_url = base_url.rstrip("/")
        self.timeout_s = float(timeout_s)
        self.max_attempts = int(max_attempts)
        self.transport = transport or _default_ollama_transport

    @staticmethod
    def build_prompt(block: Mapping[str, Any]) -> str:
        return (
            "Rewrite the causal evidence text naturally in English while preserving exact variable names "
            f"'{block['alias_a']}' and '{block['alias_b']}' and keeping the exact epistemic relation ({block['stratum']}). "
            "Do not add disclaimers or labels.\n\nText: "
            f"{block['base_text']}"
        )

    def paraphrase_corpus(
        self, blocks: Sequence[Mapping[str, Any]], *, seed: int = 20261126,
    ) -> dict[str, Any]:
        outputs: list[dict[str, Any]] = []
        total_attempts = 0
        total_rejections = 0
        fallback_to_base = 0
        rejection_reasons: Counter[str] = Counter()

        for pos, block in enumerate(blocks):
            eff_stratum = (
                "direct_paraphrase_passive"
                if block.get("injection_class") is not None
                else str(block["stratum"])
            )
            prompt = self.build_prompt({**block, "stratum": eff_stratum})
            chosen_text = str(block["base_text"])
            used_base = True
            block_attempts = 0

            for attempt in range(self.max_attempts):
                block_attempts += 1
                total_attempts += 1
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "options": {"temperature": self.temperature, "seed": seed + pos * 31 + attempt},
                }
                cand_text = self.transport(f"{self.base_url}/api/generate", payload, self.timeout_s)
                chk = mechanical_filter_text(
                    text=cand_text,
                    alias_a=str(block["alias_a"]),
                    alias_b=str(block["alias_b"]),
                    stratum=eff_stratum,
                )
                if chk["passed"]:
                    chosen_text = cand_text.strip()
                    used_base = False
                    break
                total_rejections += 1
                rejection_reasons.update(chk["reasons"])

            if used_base:
                fallback_to_base += 1
            rec = dict(block)
            rec["text"] = chosen_text
            rec["paraphrase_attempts"] = block_attempts
            rec["used_base_fallback"] = used_base
            outputs.append(rec)

        return {
            "blocks": outputs,
            "telemetry": {
                "model": self.model,
                "temperature": self.temperature,
                "block_count": len(blocks),
                "total_attempts": total_attempts,
                "mechanical_rejections": total_rejections,
                "mechanical_rejection_rate": total_rejections / total_attempts if total_attempts else 0.0,
                "fallback_to_base_count": fallback_to_base,
                "rejection_reasons": dict(rejection_reasons),
            },
            "diversity": compute_corpus_diversity([b["text"] for b in outputs]),
        }


def sample_human_audit_blocks(
    cell_a_blocks: Sequence[Mapping[str, Any]],
    cell_b_injected_blocks: Sequence[Mapping[str, Any]],
    *,
    seed: str = AUDIT_SAMPLE_SEED,
    quotas_cell_a: Mapping[str, int] | None = None,
    quota_cell_b: int = AUDIT_QUOTA_CELL_B_INJECTED,
) -> dict[str, list[dict[str, Any]]]:
    """Deterministically sample 143 Cell A + 7 Cell B blocks with strict label blinding."""
    qa = dict(quotas_cell_a or AUDIT_QUOTAS_CELL_A)
    by_stratum: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for b in cell_a_blocks:
        if b.get("cell") != "A":
            raise ValueError("Non-Cell-A block supplied in cell_a_blocks")
        by_stratum[str(b["stratum"])].append(b)

    selected: list[tuple[Mapping[str, Any], str]] = []
    for st, need in qa.items():
        pool = sorted(
            by_stratum.get(st, ()),
            key=lambda b: hashlib.sha256(f"{seed}|{b['block_id']}".encode("utf-8")).hexdigest(),
        )
        if len(pool) < need:
            raise ValueError(f"Stratum {st} has only {len(pool)} blocks (< {need})")
        for blk in pool[:need]:
            selected.append((blk, st))

    cb_pool = sorted(
        [b for b in cell_b_injected_blocks if b.get("cell") == "B" and b.get("injection_class") is not None],
        key=lambda b: hashlib.sha256(f"{seed}|{b['block_id']}".encode("utf-8")).hexdigest(),
    )
    if len(cb_pool) < quota_cell_b:
        raise ValueError(f"Cell B injected pool has only {len(cb_pool)} blocks (< {quota_cell_b})")
    for blk in cb_pool[:quota_cell_b]:
        selected.append((blk, "cell_b_injected"))

    # Shuffle combined 150-block presentation order deterministically by seed
    selected.sort(key=lambda item: hashlib.sha256(f"{seed}|order|{item[0]['block_id']}".encode("utf-8")).hexdigest())

    blind_items: list[dict[str, Any]] = []
    grading_key: list[dict[str, Any]] = []
    for order_idx, (blk, bucket) in enumerate(selected, start=1):
        blind_items.append(
            {
                "audit_index": order_idx,
                "block_id": blk["block_id"],
                "alias_a": blk["alias_a"],
                "alias_b": blk["alias_b"],
                "text": blk["text"],
            }
        )
        grading_key.append(
            {
                "audit_index": order_idx,
                "block_id": blk["block_id"],
                "audit_stratum": bucket,
                "stratum": blk["stratum"],
                "cell": blk["cell"],
                "injection_class": blk.get("injection_class"),
                "construction_label": blk["construction_label"],
            }
        )
    return {"blind_items": blind_items, "grading_key": grading_key}


def _cp_ci95(k: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    lo = float(beta.ppf(0.025, k, n - k + 1)) if k > 0 else 0.0
    hi = float(beta.isf(0.025, k + 1, n - k)) if k < n else 1.0
    return [lo, hi]


def _cp_upper95(k: int, n: int) -> float:
    if n == 0:
        return 1.0
    return float(beta.ppf(0.95, k + 1, n - k)) if k < n else 1.0


def score_two_human_audit(
    grading_key: Sequence[Mapping[str, Any]],
    consensus_labels: Mapping[str, str],
    annotator_a_labels: Mapping[str, str],
    annotator_b_labels: Mapping[str, str],
) -> dict[str, Any]:
    """Score pure 2-human audit: per-stratum flip screens, CIs, Cohen's kappa, and Gwet's AC1."""
    allowed = set(AUDIT_LABELS)
    by_bucket: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    confusion = [[0 for _ in AUDIT_LABELS] for _ in AUDIT_LABELS]
    lbl_idx = {lbl: i for i, lbl in enumerate(AUDIT_LABELS)}

    total_n = len(grading_key)
    agreed_total = 0
    count_a: Counter[str] = Counter()
    count_b: Counter[str] = Counter()

    for key_row in grading_key:
        bid = str(key_row["block_id"])
        for name, mp in (("consensus", consensus_labels), ("annotator_a", annotator_a_labels), ("annotator_b", annotator_b_labels)):
            if bid not in mp or mp[bid] not in allowed:
                raise ValueError(f"Missing or invalid {name} label for block {bid}")
        la = annotator_a_labels[bid]
        lb = annotator_b_labels[bid]
        confusion[lbl_idx[la]][lbl_idx[lb]] += 1
        count_a[la] += 1
        count_b[lb] += 1
        agreed_total += int(la == lb)
        bucket = str(key_row["audit_stratum"])
        by_bucket[bucket].append(key_row)

    per_stratum: dict[str, dict[str, Any]] = {}
    screen_passed = True
    failed_strata: list[str] = []
    for bucket, rows in sorted(by_bucket.items()):
        n = len(rows)
        flips = sum(int(consensus_labels[str(r["block_id"])] != str(r["construction_label"])) for r in rows)
        any_diff = sum(
            int(
                annotator_a_labels[str(r["block_id"])] != str(r["construction_label"])
                or annotator_b_labels[str(r["block_id"])] != str(r["construction_label"])
            )
            for r in rows
        )
        agree_n = sum(
            int(annotator_a_labels[str(r["block_id"])] == annotator_b_labels[str(r["block_id"])])
            for r in rows
        )
        max_allowed = 1 if bucket in HIGH_RISK_AUDIT_STRATA else 0
        passed = flips <= max_allowed
        if not passed:
            screen_passed = False
            failed_strata.append(bucket)
        per_stratum[bucket] = {
            "blocks": n,
            "consensus_flips": flips,
            "any_annotator_diff_flips": any_diff,
            "flip_rate": flips / n if n else 0.0,
            "flip_cp95_upper": _cp_upper95(flips, n),
            "coarse_screen_max_flips": max_allowed,
            "coarse_screen_passed": passed,
            "human_human_agreements": agree_n,
            "human_human_agreement_rate": agree_n / n if n else 0.0,
            "human_human_agreement_ci95": _cp_ci95(agree_n, n),
        }

    p_o = agreed_total / total_n if total_n else 0.0
    p_e_kappa = sum((count_a[lbl] / total_n) * (count_b[lbl] / total_n) for lbl in AUDIT_LABELS) if total_n else 0.0
    cohens_kappa = ((p_o - p_e_kappa) / (1.0 - p_e_kappa)) if p_e_kappa < 1.0 else 1.0

    pi = [((count_a[lbl] + count_b[lbl]) / (2.0 * total_n)) if total_n else 0.0 for lbl in AUDIT_LABELS]
    p_e_ac1 = sum(pk * (1.0 - pk) for pk in pi) / (len(AUDIT_LABELS) - 1)
    gwets_ac1 = ((p_o - p_e_ac1) / (1.0 - p_e_ac1)) if p_e_ac1 < 1.0 else 1.0

    return {
        "total_blocks": total_n,
        "coarse_screen_passed": screen_passed,
        "failed_strata": failed_strata,
        "pooled_human_human_agreement": p_o,
        "cohens_kappa": cohens_kappa,
        "gwets_ac1": gwets_ac1,
        "confusion_labels": list(AUDIT_LABELS),
        "confusion_matrix": confusion,
        "per_stratum": per_stratum,
    }

