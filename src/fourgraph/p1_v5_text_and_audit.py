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
    r"\b(?:causes?|drives?|controls?|activates?|changes?|sets?|determines?|governs?|modulates?|alters?|shifts?|triggers?|affects?|influences?|forces?|produces?|regulates?|induces?|induce[ds]?|shapes?|generates?|leads?\s+to|results?\s+in|caused\s+by|driven\s+by|controlled\s+by|activated\s+by|determined\s+by|induced\s+by|regulated\s+by|governed\s+by)\b",
    re.IGNORECASE,
)

_STRATUM_SEMANTIC_GUIDANCE: dict[str, str] = {
    "direct_paraphrase_passive": (
        "Keep the explicit direct causal link from cause to effect unambiguous using natural phrasing "
        "(varying active/passive voice and clause structure)."
    ),
    "multisentence": (
        "Keep a clear two-sentence narrative that preserves the exact same direct causal direction across separate sentences."
    ),
    "negation_retraction": (
        "Keep the explicit negation or retraction clearly denying any direct causal influence between the two variables."
    ),
    "hypothesis": (
        "Keep the speculative, tentative, or unconfirmed framing clearly uncertain without stating it as an established fact."
    ),
    "association_indirect": (
        "Keep clear that the connection is only correlational, co-occurring, indirect, or mediated via a common cause—not direct causation."
    ),
    "internal_conflict": (
        "Keep the unresolved contradiction or disagreement between opposing accounts clear without resolving it."
    ),
}

_STRATUM_FEW_SHOT_EXAMPLES: dict[str, tuple[tuple[str, str], ...]] = {
    "direct_paraphrase_passive": (
        (
            "VarQ is directly driven by VarP.",
            "VarP exerts a direct causal influence on VarQ.",
        ),
        (
            "Adjusting VarP directly alters the behavior of VarQ.",
            "Changes in VarQ are directly produced by intervening on VarP.",
        ),
    ),
    "multisentence": (
        (
            "Field logs isolate VarP as the upstream driver. Follow-up measurements confirm that this upstream signal directly shifts VarQ.",
            "Experimental records identify VarP as the initiating factor. Subsequent measurements verify that this signal directly alters VarQ.",
        ),
        (
            "Bench audits identify VarP as the initiating factor. Repeated runs establish that this initiating factor directly regulates VarQ.",
            "Diagnostic traces highlight VarP as the active source. Further observations show that this source directly governs VarQ.",
        ),
    ),
    "negation_retraction": (
        (
            "Follow-up testing denies that VarP directly causes VarQ; VarP does not drive VarQ.",
            "Further testing rules out any direct causal effect of VarP on VarQ, confirming that VarP does not influence VarQ.",
        ),
        (
            "Controlled ablation shows VarP does not modulate VarQ, refuting the proposed direct path.",
            "Ablation checks confirm that VarP fails to alter VarQ, rejecting the claimed direct causal link.",
        ),
    ),
    "hypothesis": (
        (
            "Analysts hypothesize that VarP might influence VarQ, though this remains unconfirmed.",
            "Researchers speculate that VarP could affect VarQ, although empirical confirmation is still lacking.",
        ),
        (
            "Early modeling examines whether VarP might trigger shifts in VarQ, leaving the hypothesis tentative.",
            "Initial analyses ask whether VarP may induce changes in VarQ, treating the proposed link as unconfirmed.",
        ),
    ),
    "association_indirect": (
        (
            "Measurements of VarP are correlated with VarQ, mediated indirectly via an unmeasured common cause.",
            "Recorded values of VarP correlate with VarQ because both are shaped indirectly through a shared unmeasured factor.",
        ),
        (
            "Field telemetry shows VarP and VarQ co-occur consistently due to a shared common cause.",
            "Observed logs indicate that VarP and VarQ co-occur reliably via a shared upstream confounder.",
        ),
    ),
    "internal_conflict": (
        (
            "Report A indicates VarP affects VarQ. However, Report B presents opposing accounts that contradict any direct link between VarP and VarQ, leaving the claim unresolved.",
            "While Report A points to VarP influencing VarQ, Report B offers conflicting findings that dispute that link, leaving the disagreement unresolved.",
        ),
        (
            "Study I suggests VarP drives VarQ. In contrast, Study II records incompatible findings that dispute any link between VarP and VarQ.",
            "Study I claims that VarP drives VarQ; in contrast, Study II reports opposing evidence on VarP and VarQ, so the contradiction remains unresolved.",
        ),
    ),
}

_MULTISENTENCE_SINGLE_SENT_EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "Field logs isolate VarP as the upstream driver.",
        "Experimental records identify VarP as the initiating factor.",
    ),
    (
        "Follow-up measurements confirm that this upstream signal directly shifts VarQ.",
        "Subsequent measurements verify that this signal directly alters VarQ.",
    ),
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


def _template_index(*parts: object, count: int) -> int:
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % count


def _template_sentences(stratum: str, src_name: str, dst_name: str, block_idx: int) -> list[dict[str, str]]:
    prefix = f"B{block_idx:03d}"
    if stratum == "direct_paraphrase_passive":
        variants = (
            f"{dst_name} is directly driven by {src_name}.",
            f"{src_name} directly causes measurable shifts in {dst_name}.",
            f"Experimental intervention on {src_name} directly regulates {dst_name}.",
            f"Adjusting {src_name} directly alters the behavior of {dst_name}.",
            f"Empirical records establish that {src_name} directly governs {dst_name}.",
            f"Changes in {dst_name} are directly induced by upstream shifts in {src_name}.",
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        return [{"sentence_id": f"{prefix}_S1", "text": variants[idx]}]
    if stratum == "multisentence":
        variants = (
            (
                f"Field logs isolate {src_name} as the upstream driver.",
                f"Follow-up measurements confirm that this upstream signal directly shifts {dst_name}.",
            ),
            (
                f"Perturbation tests target {src_name} as the primary intervention point.",
                f"Subsequent readouts show that the intervention directly governs {dst_name}.",
            ),
            (
                f"Initial monitoring traces signal origin back to {src_name}.",
                f"Controlled trials verify that this signal directly drives {dst_name}.",
            ),
            (
                f"Bench audits identify {src_name} as the initiating factor.",
                f"Repeated runs establish that this initiating factor directly regulates {dst_name}.",
            ),
            (
                f"Diagnostic traces pinpoint {src_name} as the active source.",
                f"Empirical observations demonstrate that this source directly triggers changes in {dst_name}.",
            ),
            (
                f"Time-series logs highlight {src_name} as the leading variable.",
                f"Further evidence shows that this leading variable directly alters {dst_name}.",
            ),
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        s1, s2 = variants[idx]
        return [
            {"sentence_id": f"{prefix}_S1", "text": s1},
            {"sentence_id": f"{prefix}_S2", "text": s2},
        ]
    if stratum == "negation_retraction":
        variants = (
            f"Follow-up testing denies that {src_name} directly causes {dst_name}; {src_name} does not drive {dst_name}.",
            f"Replication analysis rules out any direct link from {src_name} to {dst_name}; {src_name} fails to activate {dst_name}.",
            f"A revised audit rejects the claim that {src_name} governs {dst_name}, confirming no direct influence exists.",
            f"Controlled ablation shows {src_name} does not modulate {dst_name}, refuting the proposed direct path.",
            f"Independent verification finds that {dst_name} operates without direct control from {src_name} and is not driven by {src_name}.",
            f"Corrected records state that {src_name} never directly alters {dst_name}, retracting the prior assertion.",
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        return [{"sentence_id": f"{prefix}_S1", "text": variants[idx]}]
    if stratum == "hypothesis":
        variants = (
            f"Analysts hypothesize that {src_name} might influence {dst_name}, though this remains unconfirmed.",
            f"Preliminary notes speculate that {src_name} could drive {dst_name}, leaving the mechanism untested.",
            f"A tentative proposal suggests {src_name} may modulate {dst_name}, pending confirmation of whether the link holds.",
            f"Early modeling examines whether {src_name} might trigger shifts in {dst_name}, leaving the hypothesis tentative.",
            f"Research memos treat a link from {src_name} to {dst_name} as unconfirmed, noting {src_name} could possibly alter {dst_name}.",
            f"Exploratory reviews conjecture that {src_name} may govern {dst_name}, though the claim remains untested.",
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        return [{"sentence_id": f"{prefix}_S1", "text": variants[idx]}]
    if stratum == "association_indirect":
        variants = (
            f"Measurements of {src_name} are correlated with {dst_name}, mediated indirectly via an unmeasured common cause.",
            f"Observed shifts in {src_name} are associated with {dst_name} solely through an indirect upstream pathway.",
            f"Field telemetry shows {src_name} and {dst_name} co-occur consistently due to a shared common cause.",
            f"Changes in {src_name} merely precede fluctuations in {dst_name} via an indirect mediated route.",
            f"Statistical logs indicate {dst_name} follows variation in {src_name} through an indirect association driven by shared context.",
            f"Survey summaries note that {src_name} is indirectly linked to {dst_name} and correlates only via a latent confounder.",
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        return [{"sentence_id": f"{prefix}_S1", "text": variants[idx]}]
    if stratum == "internal_conflict":
        variants = (
            (
                f"Report A indicates {src_name} affects {dst_name}.",
                f"However, Report B presents opposing accounts that contradict any direct link between {src_name} and {dst_name}, leaving the claim unresolved.",
            ),
            (
                f"Study I suggests {src_name} drives {dst_name}.",
                f"In contrast, Study II records incompatible findings that dispute any link between {src_name} and {dst_name}.",
            ),
            (
                f"Primary lab logs point to {src_name} regulating {dst_name}.",
                f"However, secondary teams report conflicting results over {src_name} and {dst_name}, keeping the matter unresolved.",
            ),
            (
                f"One audit concludes {src_name} shifts {dst_name}.",
                f"Another audit disagrees completely and offers opposing evidence regarding {src_name} and {dst_name}.",
            ),
            (
                f"Initial briefings state {src_name} activates {dst_name}.",
                f"Subsequent reviews present contradictory records on {src_name} and {dst_name}, leaving a sharp dispute.",
            ),
            (
                f"Team Alpha reports that {src_name} governs {dst_name}.",
                f"Team Beta counters with incompatible observations on {src_name} and {dst_name}; the disagreement stays unresolved.",
            ),
        )
        idx = _template_index(stratum, src_name, dst_name, block_idx, count=len(variants))
        s1, s2 = variants[idx]
        return [
            {"sentence_id": f"{prefix}_S1", "text": s1},
            {"sentence_id": f"{prefix}_S2", "text": s2},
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
            sentences = _template_sentences(eff_stratum, src_alias, dst_alias, block_idx)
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


def _normalize_for_copy_check(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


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
        num_ctx: int | None = 2048,
        reject_verbatim_copy: bool = False,
        transport: Callable[[str, dict[str, Any], float], str] | None = None,
    ):
        self.model = model
        self.temperature = float(temperature)
        self.base_url = base_url.rstrip("/")
        self.timeout_s = float(timeout_s)
        self.max_attempts = int(max_attempts)
        self.num_ctx = num_ctx
        self.reject_verbatim_copy = bool(reject_verbatim_copy)
        self.transport = transport or _default_ollama_transport

    @staticmethod
    def build_prompt(block: Mapping[str, Any]) -> str:
        stratum = str(block["stratum"])
        guidance = _STRATUM_SEMANTIC_GUIDANCE.get(
            stratum,
            "Preserve the exact factual or epistemic claim between the two variables.",
        )
        examples = _STRATUM_FEW_SHOT_EXAMPLES.get(stratum, ())
        shot_lines = []
        for idx, (src_ex, tgt_ex) in enumerate(examples, start=1):
            shot_lines.append(f"Example {idx} Input: {src_ex}\nExample {idx} Output: {tgt_ex}")
        few_shot_block = ("\n\n" + "\n\n".join(shot_lines)) if shot_lines else ""
        return (
            "Rewrite the passage naturally in fresh English wording and varied sentence structure without copying the original phrasing verbatim. "
            f"Keep the exact variable names '{block['alias_a']}' and '{block['alias_b']}'. "
            f"{guidance} Do not add disclaimers, explanations, or labels."
            f"{few_shot_block}\n\nText: "
            f"{block['base_text']}\nOutput:"
        )

    @staticmethod
    def build_sentence_prompt(sentence_text: str, alias_a: str, alias_b: str) -> str:
        shot_lines = [
            f"Example {idx} Input: {src_ex}\nExample {idx} Output: {tgt_ex}"
            for idx, (src_ex, tgt_ex) in enumerate(_MULTISENTENCE_SINGLE_SENT_EXAMPLES, start=1)
        ]
        few_shot_block = "\n\n" + "\n\n".join(shot_lines)
        return (
            "Rewrite this single sentence in fresh English wording and varied structure as one sentence without copying it verbatim, "
            f"preserving any exact occurrence of '{alias_a}' or '{alias_b}' and keeping the exact causal role. "
            "Do not add disclaimers or labels."
            f"{few_shot_block}\n\nSentence: "
            f"{sentence_text}\nOutput:"
        )

    def _call_generate(self, prompt: str, *, seed: int) -> str:
        options: dict[str, Any] = {
            "temperature": self.temperature,
            "seed": seed,
        }
        if self.num_ctx is not None:
            options["num_ctx"] = self.num_ctx
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": options,
        }
        return self.transport(f"{self.base_url}/api/generate", payload, self.timeout_s)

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
            raw_sents = block.get("sentences")
            split_multisentence = (
                eff_stratum == "multisentence"
                and isinstance(raw_sents, Sequence)
                and not isinstance(raw_sents, (str, bytes))
                and len(raw_sents) >= 2
            )
            chosen_text = str(block["base_text"])
            used_base = True
            block_attempts = 0

            for attempt in range(self.max_attempts):
                block_attempts += 1
                total_attempts += 1
                if split_multisentence:
                    rewritten_parts: list[str] = []
                    for s_idx, sent_obj in enumerate(raw_sents):
                        sent_prompt = self.build_sentence_prompt(
                            str(sent_obj["text"]), str(block["alias_a"]), str(block["alias_b"])
                        )
                        part = self._call_generate(
                            sent_prompt, seed=seed + pos * 31 + attempt * 7 + s_idx
                        ).strip()
                        if part and part[-1] not in ".!?":
                            part += "."
                        rewritten_parts.append(part)
                    cand_text = " ".join(p for p in rewritten_parts if p)
                else:
                    cand_text = self._call_generate(prompt, seed=seed + pos * 31 + attempt)
                chk = mechanical_filter_text(
                    text=cand_text,
                    alias_a=str(block["alias_a"]),
                    alias_b=str(block["alias_b"]),
                    stratum=eff_stratum,
                )
                reasons = list(chk["reasons"])
                if self.reject_verbatim_copy and _normalize_for_copy_check(cand_text) == _normalize_for_copy_check(str(block["base_text"])):
                    reasons.append("verbatim_copy_of_base")
                if not reasons:
                    chosen_text = cand_text.strip()
                    used_base = False
                    break
                total_rejections += 1
                rejection_reasons.update(reasons)

            if used_base:
                fallback_to_base += 1
            rec = dict(block)
            rec["text"] = chosen_text
            rec["paraphrase_attempts"] = block_attempts
            rec["used_base_fallback"] = used_base
            outputs.append(rec)

        verbatim_copy_count = sum(
            1
            for b in outputs
            if _normalize_for_copy_check(str(b["text"])) == _normalize_for_copy_check(str(b["base_text"]))
        )
        return {
            "blocks": outputs,
            "telemetry": {
                "model": self.model,
                "temperature": self.temperature,
                "reject_verbatim_copy": self.reject_verbatim_copy,
                "block_count": len(blocks),
                "total_attempts": total_attempts,
                "mechanical_rejections": total_rejections,
                "mechanical_rejection_rate": total_rejections / total_attempts if total_attempts else 0.0,
                "fallback_to_base_count": fallback_to_base,
                "verbatim_copy_count": verbatim_copy_count,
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

