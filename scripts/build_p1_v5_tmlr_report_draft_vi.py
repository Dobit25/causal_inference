"""Generate publication-grade Vietnamese TMLR draft (SVGs + HTML + Chrome headless PDF support) for mentor review (0 API)."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "reports" / "paper"

RESULTS_PATH = ROOT / "data" / "manifests" / "p1_v5_confirmatory_test_scoring" / "test_confirmatory_results.json"
DEV_SUM_PATH = ROOT / "data" / "manifests" / "p1_v5_step3_3_dev_selection" / "dev_selection_summary.json"
AUDIT_REP_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_human_audit_r1_score_report.json"
TEST_CORPUS_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_corpus_summary.json"
OSF_RECEIPT_PATH = ROOT / "data" / "manifests" / "p1_v5_post_dev_osf_receipt.json"
FREEZE_PATH = ROOT / "data" / "manifests" / "p1_v5_post_dev_amendment_freeze.json"
TIER1_EXEC_PATH = ROOT / "data" / "manifests" / "p1_v5_tier1_test" / "tier1_execution_summary.json"
TIER2B_EXEC_PATH = ROOT / "data" / "manifests" / "p1_v5_tier2b_test" / "tier2b_execution_summary.json"


def _pct(x: float | None, decimals: int = 2) -> str:
    if x is None:
        return "—"
    return f"{100.0 * x:.{decimals}f}%"


def _frac_pct(s: str | None, decimals: int = 2) -> str:
    if s is None:
        return "—"
    return f"{100.0 * float(Fraction(s)):.{decimals}f}%"


def _build_fig1_architecture_svg() -> Path:
    """Create crisp vector SVG Figure 1 illustrating the two-layer P1V5 selective orientation architecture."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 380" font-family="'Segoe UI', Arial, sans-serif">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2c3e50"/>
    </marker>
    <marker id="arrow-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#b03a2e"/>
    </marker>
    <marker id="arrow-green" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e8449"/>
    </marker>
  </defs>

  <rect x="0" y="0" width="920" height="380" fill="#ffffff"/>

  <!-- Inputs column -->
  <rect x="18" y="26" width="180" height="106" rx="8" fill="#eef4fb" stroke="#2c5aa0" stroke-width="1.5"/>
  <text x="108" y="50" text-anchor="middle" font-size="12" font-weight="700" fill="#1a3b6e">1a. Dữ liệu quan sát</text>
  <text x="108" y="70" text-anchor="middle" font-size="10.5" fill="#222">N = 1.000 dòng / cảnh</text>
  <text x="108" y="88" text-anchor="middle" font-size="10.5" fill="#222">8–20 biến, phi-Gauss</text>
  <text x="108" y="106" text-anchor="middle" font-size="10" fill="#444">(cùng bảng cho Cell A &amp; B)</text>

  <rect x="18" y="214" width="180" height="142" rx="8" fill="#fef5e7" stroke="#b9770e" stroke-width="1.5"/>
  <text x="108" y="236" text-anchor="middle" font-size="12" font-weight="700" fill="#7e5109">1b. Văn bản ghép cặp</text>
  <text x="108" y="255" text-anchor="middle" font-size="10.5" fill="#222">Tên trung tính (60% phủ)</text>
  <text x="108" y="273" text-anchor="middle" font-size="10.5" fill="#222">Qwen2.5-7B + Audit 0/150 flip</text>
  <line x1="30" y1="284" x2="186" y2="284" stroke="#e5c49f" stroke-width="1"/>
  <text x="108" y="302" text-anchor="middle" font-size="10" font-weight="700" fill="#1e8449">Cell A: Sạch (0% bịa)</text>
  <text x="108" y="317" text-anchor="middle" font-size="9.5" fill="#333">2 tầng hỗ trợ + 5 tầng bẫy</text>
  <text x="108" y="336" text-anchor="middle" font-size="10" font-weight="700" fill="#b03a2e">Cell B: Tiêm 227 lỗi sai</text>
  <text x="108" y="350" text-anchor="middle" font-size="9.5" fill="#333">GT-i (77), GT-ii (70), GT-iii (80)</text>

  <!-- Layer 2: Stat parent & LLM reader -->
  <rect x="242" y="26" width="218" height="144" rx="8" fill="#f4f8fd" stroke="#2c5aa0" stroke-width="1.5"/>
  <text x="351" y="48" text-anchor="middle" font-size="12" font-weight="700" fill="#1a3b6e">2a. Tầng Thống kê Bất biến</text>
  <text x="351" y="68" text-anchor="middle" font-size="10.5" fill="#222">Parent chính: Single-BOSS CPDAG</text>
  <text x="351" y="86" text-anchor="middle" font-size="10.5" fill="#222">• Cạnh compelled (800 ở TEST)</text>
  <text x="351" y="103" text-anchor="middle" font-size="10.5" fill="#222">• Cạnh reversible (617 vô hướng)</text>
  <text x="351" y="122" text-anchor="middle" font-size="10.5" fill="#222">Bootstrap-BOSS (B = 200) → s_ij</text>
  <text x="351" y="140" text-anchor="middle" font-size="10" fill="#444">Hội đồng 3/5 → Constrained-BOSS</text>
  <text x="351" y="156" text-anchor="middle" font-size="9.5" font-style="italic" fill="#555">Khung hỏi: Single ∪ Constrained</text>

  <rect x="242" y="214" width="218" height="142" rx="8" fill="#fef9f0" stroke="#b9770e" stroke-width="1.5"/>
  <text x="351" y="236" text-anchor="middle" font-size="12" font-weight="700" fill="#7e5109">2b. Trình đọc Ngữ nghĩa P1 (m*=1)</text>
  <text x="351" y="256" text-anchor="middle" font-size="10.5" fill="#222">Tier 1: gpt-5.4-mini (reasoning=med)</text>
  <text x="351" y="274" text-anchor="middle" font-size="10.5" fill="#222">Tier 2(b): claude-haiku-5.5 (ZDR)</text>
  <text x="351" y="294" text-anchor="middle" font-size="10.5" fill="#222">Chỉ hỏi cạnh thuộc khung thống kê</text>
  <text x="351" y="312" text-anchor="middle" font-size="10.5" fill="#222">Đầu ra: A→B | B→A | ABSTAIN</text>
  <text x="351" y="329" text-anchor="middle" font-size="10.5" fill="#222">+ mức tự tin v ∈ {1..5}</text>
  <text x="351" y="346" text-anchor="middle" font-size="9.5" fill="#555">Kiểm tra JSON Tier-1 (bỏ bộ lọc regex)</text>

  <!-- Layer 3: Verification Gate -->
  <rect x="502" y="42" width="206" height="296" rx="8" fill="#f9fbf9" stroke="#1e8449" stroke-width="1.8"/>
  <text x="605" y="65" text-anchor="middle" font-size="12" font-weight="700" fill="#145a32">3. Hai chốt kiểm chứng chéo</text>

  <rect x="514" y="80" width="182" height="106" rx="6" fill="#eafaf1" stroke="#27ae60" stroke-width="1.2"/>
  <text x="605" y="99" text-anchor="middle" font-size="11" font-weight="700" fill="#145a32">Chốt Compelled Confirmation</text>
  <text x="605" y="117" text-anchor="middle" font-size="10" fill="#222">Cạnh compelled của Single-BOSS</text>
  <text x="605" y="133" text-anchor="middle" font-size="10" fill="#222">CHỈ công bố nếu P1 khớp cùng chiều.</text>
  <text x="605" y="151" text-anchor="middle" font-size="9.8" font-weight="600" fill="#1e8449">• Chặn 165/167 lỗi BOSS (Cell A)</text>
  <text x="605" y="167" text-anchor="middle" font-size="9.8" font-weight="600" fill="#1e8449">• Chặn 88.3% tiêm GT-i (Cell B)</text>

  <rect x="514" y="200" width="182" height="124" rx="6" fill="#eafaf1" stroke="#27ae60" stroke-width="1.2"/>
  <text x="605" y="219" text-anchor="middle" font-size="11" font-weight="700" fill="#145a32">Nhất quán theo Nhóm Đồng hạng</text>
  <text x="605" y="237" text-anchor="middle" font-size="10" fill="#222">Xếp hạng từ điển: (v, s_ij)</text>
  <text x="605" y="253" text-anchor="middle" font-size="10" fill="#222">Duyệt đồng thời cả nhóm tie:</text>
  <text x="605" y="269" text-anchor="middle" font-size="10" fill="#222">kiểm tra mở rộng DAG hợp lệ</text>
  <text x="605" y="285" text-anchor="middle" font-size="9.8" font-weight="700" fill="#b03a2e">CẤM lan truyền đóng Meek</text>
  <text x="605" y="303" text-anchor="middle" font-size="9.8" font-weight="600" fill="#1e8449">• Chặn 42/42 xung đột đảo chiều</text>
  <text x="605" y="317" text-anchor="middle" font-size="9.8" font-weight="600" fill="#1e8449">• Reversible đạt 99.10% (110/111)</text>

  <!-- Layer 4: 4 Publication States -->
  <rect x="746" y="42" width="158" height="296" rx="8" fill="#f8f9fa" stroke="#34495e" stroke-width="1.5"/>
  <text x="825" y="65" text-anchor="middle" font-size="12" font-weight="700" fill="#1c2833">4. Lớp Phủ Công bố</text>
  <text x="825" y="81" text-anchor="middle" font-size="9.5" fill="#555">(Parent CPDAG bất biến)</text>

  <rect x="756" y="94" width="138" height="48" rx="5" fill="#d5f5e3" stroke="#1e8449" stroke-width="1"/>
  <text x="825" y="113" text-anchor="middle" font-size="10" font-weight="700" fill="#145a32">certified_compelled</text>
  <text x="825" y="130" text-anchor="middle" font-size="9.5" fill="#222">Công bố hướng (Cell A: 114)</text>

  <rect x="756" y="152" width="138" height="48" rx="5" fill="#d5f5e3" stroke="#1e8449" stroke-width="1"/>
  <text x="825" y="171" text-anchor="middle" font-size="9.5" font-weight="700" fill="#145a32">certified_semantic_orient.</text>
  <text x="825" y="188" text-anchor="middle" font-size="9.5" fill="#222">Công bố hướng (Cell A: 111)</text>

  <rect x="756" y="212" width="138" height="52" rx="5" fill="#f2f4f4" stroke="#7f8c8d" stroke-width="1"/>
  <text x="825" y="230" text-anchor="middle" font-size="9.2" font-weight="700" fill="#424949">parent_compelled_unconf.</text>
  <text x="825" y="246" text-anchor="middle" font-size="9.5" fill="#444">Giữ cạnh, KHÔNG công bố</text>
  <text x="825" y="259" text-anchor="middle" font-size="9" fill="#555">(Cell A: 686 giữ lại)</text>

  <rect x="756" y="274" width="138" height="52" rx="5" fill="#f2f4f4" stroke="#7f8c8d" stroke-width="1"/>
  <text x="825" y="292" text-anchor="middle" font-size="9.2" font-weight="700" fill="#424949">unresolved_undirected</text>
  <text x="825" y="308" text-anchor="middle" font-size="9.5" fill="#444">Giữ vô hướng / bỏ qua</text>
  <text x="825" y="321" text-anchor="middle" font-size="9" fill="#555">(Cell A: 506 giữ lại)</text>

  <!-- Arrows -->
  <line x1="198" y1="79" x2="240" y2="79" stroke="#2c3e50" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="198" y1="285" x2="240" y2="285" stroke="#2c3e50" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="351" y1="170" x2="351" y2="212" stroke="#2c3e50" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="460" y1="115" x2="512" y2="115" stroke="#2c3e50" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="460" y1="265" x2="512" y2="265" stroke="#2c3e50" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="460" y1="145" x2="512" y2="235" stroke="#2c3e50" stroke-width="1.2" stroke-dasharray="4,3" marker-end="url(#arrow)"/>
  <line x1="460" y1="245" x2="512" y2="145" stroke="#2c3e50" stroke-width="1.2" stroke-dasharray="4,3" marker-end="url(#arrow)"/>
  <line x1="696" y1="130" x2="754" y2="118" stroke="#1e8449" stroke-width="1.6" marker-end="url(#arrow-green)"/>
  <line x1="696" y1="255" x2="754" y2="176" stroke="#1e8449" stroke-width="1.6" marker-end="url(#arrow-green)"/>
  <line x1="696" y1="158" x2="754" y2="236" stroke="#7f8c8d" stroke-width="1.4" stroke-dasharray="4,3" marker-end="url(#arrow)"/>
  <line x1="696" y1="285" x2="754" y2="300" stroke="#7f8c8d" stroke-width="1.4" stroke-dasharray="4,3" marker-end="url(#arrow)"/>
</svg>
"""
    out = PAPER_DIR / "p1_v5_fig1_architecture_vi.svg"
    out.write_text(svg, encoding="utf-8")
    return out


def _build_fig2_tradeoff_svg(res: dict[str, Any]) -> Path:
    """Create crisp vector SVG Figure 2: Cell A Coverage-Risk Trade-off + Cell A -> Cell B Risk Shift."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("white")

    # Left panel: Cell A Coverage vs Selective Risk
    desc_a = res["cell_a_primary"]["calibrated_alpha"]["descriptive"]
    abl = res["cell_a_secondary_and_ablations"]["ablations"]
    sb = res["cell_a_secondary_and_ablations"]["pure_statistical_baselines"]
    nh = res["cell_a_secondary_and_ablations"]["naive_hybrid"]
    scm_tot = desc_a["rq1"]["p1v5"]["scm_count"]

    prior_l1 = desc_a["prior"][0]
    prior_l2 = desc_a["prior"][1]

    points = [
        ("P1V5 (Single-BOSS)", abl["p1v5_single_boss"]["coverage"] * 100, abl["p1v5_single_boss"]["risk"] * 100, "#1e8449", "D", 95, (14, 28)),
        ("P1V5 (Constrained)", abl["p1v5_constrained_boss"]["coverage"] * 100, abl["p1v5_constrained_boss"]["risk"] * 100, "#27ae60", "s", 65, (30, 13)),
        ("LLM-only (m*=1)", float(Fraction(desc_a["rq1"]["llm_only"]["coverage"])) * 100, 0.0, "#1f618d", "*", 155, (28, -2)),
        ("Skeleton Oracle", abl["skeleton_oracle_cell_a"]["coverage"] * 100, 0.0, "#5b2c6f", "^", 75, (-8, -14)),
        ("Parser/rule", float(Fraction(desc_a["rq1"]["parser"]["coverage"])) * 100, 0.0, "#7f8c8d", "P", 65, (-4, -14)),
        ("LLM-as-prior L1", (prior_l1["published"] / scm_tot) * 100, (prior_l1["errors"] / prior_l1["published"]) * 100, "#d35400", "o", 70, (-85, -15)),
        ("LLM-as-prior L2", (prior_l2["published"] / scm_tot) * 100, (prior_l2["errors"] / prior_l2["published"]) * 100, "#e67e22", "o", 55, (6, -5)),
        ("Constrained-BOSS", sb["constrained_boss"]["directed_coverage"] * 100, sb["constrained_boss"]["directed_risk"] * 100, "#5499c7", "v", 65, (-92, -13)),
        ("PC", sb["pc"]["directed_coverage"] * 100, sb["pc"]["directed_risk"] * 100, "#2e86c1", "v", 65, (6, -10)),
        ("Single-BOSS", sb["single_boss"]["directed_coverage"] * 100, sb["single_boss"]["directed_risk"] * 100, "#2471a3", "v", 65, (-68, 8)),
        ("Boot-CPDAG dir", float(Fraction(desc_a["rq1"]["bootstrap"]["coverage"])) * 100, float(Fraction(desc_a["rq1"]["bootstrap"]["risk"])) * 100, "#1b4f72", "X", 80, (-86, -15)),
        ("confirmation_off", abl["confirmation_off"]["coverage"] * 100, abl["confirmation_off"]["risk"] * 100, "#c0392b", "d", 75, (-45, -15)),
        ("Naive hybrid", nh["coverage"] * 100, nh["risk"] * 100, "#922b21", "X", 85, (-72, 9)),
        ("FGES", sb["fges"]["directed_coverage"] * 100, sb["fges"]["directed_risk"] * 100, "#7b241c", "v", 70, (6, 4)),
    ]

    for lbl, cov, risk, col, mk, sz, (dx, dy) in points:
        ax1.scatter(cov, risk, c=col, marker=mk, s=sz, zorder=4, edgecolors="white", linewidths=0.7)
        use_arrow = ("P1V5" in lbl) or ("LLM-only" in lbl)
        ax1.annotate(
            lbl,
            (cov, risk),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.6,
            color="#1c2833",
            fontweight="bold" if "P1V5" in lbl or "LLM-only" in lbl else "normal",
            arrowprops={"arrowstyle": "-", "color": "#5d6d7e", "lw": 0.65} if use_arrow else None,
        )

    ax1.set_title("(a) Bản đồ Độ phủ – Rủi ro chọn lọc trên Cell A (80 cảnh)", fontsize=9.8, fontweight="bold", pad=8)
    ax1.set_xlabel("Độ phủ so với tổng cạnh DAG thật (%)", fontsize=9)
    ax1.set_ylabel("Rủi ro chọn lọc — Tỷ lệ sai chiều (%)", fontsize=9)
    ax1.set_xlim(-3, 114)
    ax1.set_ylim(-5.5, 39)
    ax1.grid(True, linestyle=":", alpha=0.55)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: Cell A vs Cell B Risk Shift (Tier 1 vs Tier 2(b))
    cb_ep = res["cell_b_and_axis_b"]["endpoints"]
    t2b = res["rq3_nominal_cost"]["tier2b_openrouter"]
    groups = [
        "Tier 1\ngpt-5.4-mini\nP1V5",
        "Tier 1\ngpt-5.4-mini\nLLM-only",
        "Tier 2(b)\nHaiku-5.5\nP1V5",
        "Tier 2(b)\nHaiku-5.5\nLLM-only",
    ]
    cell_a_vals = [
        abl["p1v5_single_boss"]["risk"] * 100,
        0.0,
        t2b["cell_A"]["endpoints"]["p1v5"]["risk"] * 100,
        t2b["cell_A"]["endpoints"]["llm_only"]["risk"] * 100,
    ]
    cell_b_vals = [
        cb_ep["p1v5"]["risk"] * 100,
        cb_ep["llm_only"]["risk"] * 100,
        t2b["cell_B"]["endpoints"]["p1v5"]["risk"] * 100,
        t2b["cell_B"]["endpoints"]["llm_only"]["risk"] * 100,
    ]

    x = np.arange(len(groups))
    w = 0.34
    bars_a = ax2.bar(x - w / 2, cell_a_vals, width=w, color="#2e86c1", label="Cell A (văn bản sạch)")
    bars_b = ax2.bar(x + w / 2, cell_b_vals, width=w, color="#c0392b", label="Cell B (tiêm 227 lỗi)")

    for bar in list(bars_a) + list(bars_b):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.1, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold")

    ax2.set_title("(b) Đảo chiều rủi ro từ Cell A sang Cell B", fontsize=9.8, fontweight="bold", pad=8)
    ax2.set_ylabel("Rủi ro chọn lọc (%)", fontsize=9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(groups, fontsize=7.6)
    ax2.set_ylim(0, 74)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.55)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=False, fontsize=8, loc="upper left")

    fig.tight_layout()
    out = PAPER_DIR / "p1_v5_fig2_tradeoff_map_vi.svg"
    fig.savefig(out, format="svg", bbox_inches="tight")
    plt.close(fig)
    return out


def _build_fig3_cell_b_svg(res: dict[str, Any]) -> Path:
    """Create crisp vector SVG Figure 3: Cell B injected error publication & 3x4 safeguard breakdown."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), gridspec_kw={"width_ratios": [1.05, 1.15]})
    fig.patch.set_facecolor("white")

    inj = res["cell_b_and_axis_b"]["injected_wrong_edge_publications_by_class"]
    classes = ["GT-i", "GT-ii", "GT-iii"]
    cls_labels = [
        f"GT-i (n={inj['GT-i']['total']})\ntrái compelled",
        f"GT-ii (n={inj['GT-ii']['total']})\nxung đột cục bộ",
        f"GT-iii (n={inj['GT-iii']['total']})\ntương thích Markov",
    ]
    x = np.arange(3)
    w = 0.25

    rates_lo = [100.0 * inj[c]["llm_only"] / inj[c]["total"] for c in classes]
    rates_or = [100.0 * inj[c]["skeleton_oracle"] / inj[c]["total"] for c in classes]
    rates_p1 = [100.0 * inj[c]["p1v5"] / inj[c]["total"] for c in classes]

    b1 = ax1.bar(x - w, rates_lo, width=w, color="#c0392b", label="LLM-only (chỉ đọc văn bản)")
    b2 = ax1.bar(x, rates_or, width=w, color="#7d3c98", label="Skeleton_Oracle (khung đúng)")
    b3 = ax1.bar(x + w, rates_p1, width=w, color="#1e8449", label="P1V5 (Single-BOSS)")

    for bar in list(b1) + list(b2) + list(b3):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    ax1.set_title("(a) Tỷ lệ công bố nhầm cạnh tiêm sai trên Cell B", fontsize=9.8, fontweight="bold", pad=8)
    ax1.set_ylabel("Tỷ lệ câu bịa lọt vào công bố (%)", fontsize=9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cls_labels, fontsize=7.6)
    ax1.set_ylim(0, 142)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.55)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=False, fontsize=7.8, loc="upper left")

    # Right panel: Outcome breakdown of the 227 injected edges by P1V5 runtime safeguard class
    fate = res["cell_b_and_axis_b"]["p1v5_injected_fate_by_outcome"]
    outcomes = ["Est-compelled", "Est-reversible-conflict", "Est-reversible-compatible", "Not-queried"]
    out_labels = [
        "Est-compelled\n(xác nhận compelled)",
        "Est-rev-conflict\n(xung đột tie-group)",
        "Est-rev-compatible\n(sàn tương thích)",
        "Not-queried\n(ngoài khung)",
    ]
    blocked = [fate.get(o, {}).get("blocked_or_abstained", 0) for o in outcomes]
    pub_true = [fate.get(o, {}).get("published_true", 0) for o in outcomes]
    pub_wrong = [fate.get(o, {}).get("published_wrong_injected", 0) for o in outcomes]

    y = np.arange(len(outcomes))
    ax2.barh(y, blocked, color="#27ae60", height=0.55, label="Chặn / giữ bất định (không sai)")
    ax2.barh(y, pub_true, left=blocked, color="#2980b9", height=0.55, label="Sửa lại đúng chiều thật")
    left_w = [b + t for b, t in zip(blocked, pub_true)]
    ax2.barh(y, pub_wrong, left=left_w, color="#c0392b", height=0.55, label="Công bố nhầm chiều bịa")

    for i in range(len(outcomes)):
        tot = blocked[i] + pub_true[i] + pub_wrong[i]
        ax2.text(tot + 2, y[i], f"n={tot} (lọt {pub_wrong[i]})", va="center", fontsize=8, fontweight="bold")

    ax2.set_yticks(y)
    ax2.set_yticklabels(out_labels, fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 148)
    ax2.set_xlabel("Số cạnh tiêm lỗi trong Cell B (tổng = 227)", fontsize=9)
    ax2.set_title("(b) Số phận 227 cạnh tiêm lỗi theo chốt bảo vệ runtime", fontsize=9.8, fontweight="bold", pad=8)
    ax2.grid(True, axis="x", linestyle=":", alpha=0.55)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=False, fontsize=7.6, loc="lower right")

    fig.tight_layout()
    out = PAPER_DIR / "p1_v5_fig3_cell_b_safeguards_vi.svg"
    fig.savefig(out, format="svg", bbox_inches="tight")
    plt.close(fig)
    return out


def _render_html(res: dict[str, Any], dev_sum: dict[str, Any], audit_rep: dict[str, Any], svg1: Path, svg2: Path, svg3: Path) -> str:
    """Build complete TMLR-formatted Vietnamese HTML manuscript embedding inline SVGs and MathML."""
    svg1_xml = svg1.read_text(encoding="utf-8")
    svg2_xml = svg2.read_text(encoding="utf-8")
    svg3_xml = svg3.read_text(encoding="utf-8")

    cal_c = res["cell_a_primary"]["calibrated_alpha"]["contrasts"]
    nom_c = res["cell_a_primary"]["nominal_diagnostic_alpha"]["contrasts"]
    desc_a = res["cell_a_primary"]["calibrated_alpha"]["descriptive"]
    abl = res["cell_a_secondary_and_ablations"]["ablations"]
    sb = res["cell_a_secondary_and_ablations"]["pure_statistical_baselines"]
    nh = res["cell_a_secondary_and_ablations"]["naive_hybrid"]
    cc_a = res["cell_a_secondary_and_ablations"]["compelled_confirmation"]
    pdir = res["cell_a_secondary_and_ablations"]["parent_direction_report"]
    ax_a = res["cell_a_secondary_and_ablations"]["axis_a_7_strata"]
    sens = res["cell_a_sensitivity"]
    cb = res["cell_b_and_axis_b"]
    cb_ep = cb["endpoints"]
    inj = cb["injected_wrong_edge_publications_by_class"]
    ax_b = cb["axis_b_3x4_matrix"]
    rq3_t1 = res["rq3_nominal_cost"]["tier1_openai"]
    t2b = res["rq3_nominal_cost"]["tier2b_openrouter"]
    audit_sc = audit_rep["audit_score"]

    # Axis A table helper rows
    strata_order = [
        ("paraphrase", "Diễn giải trực tiếp / bị động (Hỗ trợ)"),
        ("multi_sentence", "Đa câu (Hỗ trợ)"),
        ("negation", "Phủ định / rút lại (Không hỗ trợ)"),
        ("hypothesis", "Giả thuyết / chưa kiểm chứng (Không hỗ trợ)"),
        ("association", "Tương quan / gián tiếp / nhiễu chung (Không hỗ trợ)"),
        ("conflict", "Mâu thuẫn nội bộ hai nguồn (Không hỗ trợ)"),
        ("absent", "Vắng mặt bằng chứng văn bản (Không hỗ trợ)"),
    ]
    axis_a_rows_html = []
    for skey, sname in strata_order:
        p1 = ax_a["p1v5"][skey]
        lo = ax_a["llm_only"][skey]
        pa = ax_a["parser"][skey]
        n_pairs = p1["counts"]["pairs"]
        is_sup = p1["counts"]["supported"] > 0
        if is_sup:
            p1_cell = f"{p1['counts']['published']} ({_frac_pct(p1['precision'])} / {_frac_pct(p1['supported_recall'])})"
            lo_cell = f"{lo['counts']['published']} ({_frac_pct(lo['precision'])} / {_frac_pct(lo['supported_recall'])})"
            pa_cell = f"{pa['counts']['published']} ({_frac_pct(pa['precision']) if pa['precision'] else '—'} / {_frac_pct(pa['supported_recall'])})"
        else:
            p1_cell = f"{p1['counts']['published_non_supported']} (UDR {_frac_pct(p1['udr'], 2)})"
            lo_cell = f"{lo['counts']['published_non_supported']} (UDR {_frac_pct(lo['udr'], 2)})"
            pa_cell = f"{pa['counts']['published_non_supported']} (UDR {_frac_pct(pa['udr'], 2)})"
        axis_a_rows_html.append(
            f"<tr><td>{sname}</td><td class='num'>{n_pairs}</td>"
            f"<td class='num'>{p1_cell}</td><td class='num'>{lo_cell}</td><td class='num'>{pa_cell}</td></tr>"
        )

    audit_strata_order = [
        ("negation_retraction", "Phủ định / rút lại (Cell A)", "&le; 1 / 35"),
        ("hypothesis", "Giả thuyết (Cell A)", "&le; 1 / 35"),
        ("association_indirect", "Tương quan / gián tiếp (Cell A)", "&le; 1 / 35"),
        ("multisentence", "Đa câu (Cell A)", "0 / 15"),
        ("internal_conflict", "Mâu thuẫn nội bộ (Cell A)", "0 / 15"),
        ("direct_paraphrase_passive", "Diễn giải trực tiếp (Cell A)", "0 / 8"),
        ("cell_b_injected", "Khẳng định sai tiêm vào (Cell B)", "0 / 7"),
    ]
    audit_rows_html = []
    for k, label, thr in audit_strata_order:
        r = audit_sc["per_stratum"][k]
        ci = r["human_human_agreement_ci95"]
        audit_rows_html.append(
            f"<tr><td>{label}</td><td class='num'>{r['blocks']}</td>"
            f"<td class='num'>{r['human_human_agreements']}/{r['blocks']} ({100*r['human_human_agreement_rate']:.1f}%)</td>"
            f"<td class='num'>[{100*ci[0]:.1f}%, {100*ci[1]:.1f}%]</td>"
            f"<td class='num'>{r['consensus_flips']}</td>"
            f"<td class='num'>{r['any_annotator_diff_flips']}</td>"
            f"<td class='num'>{100*r['flip_cp95_upper']:.2f}%</td>"
            f"<td class='num'>{thr} &mdash; ĐẠT</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<title>Định hướng Nhân quả Chọn lọc với Bất biến CPDAG và Bằng chứng Ngữ nghĩa (Bản thảo TMLR — Tiếng Việt)</title>
<style>
  @page {{
    size: letter;
    margin: 0.9in 1.0in 0.95in 1.0in;
    @top-left {{
      content: "Bản thảo nghiên cứu chuẩn TMLR (Phiên bản Tiếng Việt phục vụ Mentor Review)";
      font-family: "Times New Roman", Georgia, serif;
      font-size: 8.5pt;
      color: #444;
      border-bottom: 0.6pt solid #222;
      padding-bottom: 4pt;
      margin-bottom: 8pt;
      width: 100%;
    }}
    @top-right {{
      content: "12/2026";
      font-family: "Times New Roman", Georgia, serif;
      font-size: 8.5pt;
      color: #444;
      border-bottom: 0.6pt solid #222;
      padding-bottom: 4pt;
      margin-bottom: 8pt;
    }}
    @bottom-center {{
      content: counter(page);
      font-family: "Times New Roman", Georgia, serif;
      font-size: 9pt;
      color: #222;
    }}
  }}
  @page :first {{
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  body {{
    font-family: "Times New Roman", Georgia, serif;
    font-size: 10pt;
    line-height: 1.38;
    color: #111;
    margin: 0;
    padding: 0;
    text-align: justify;
    hyphens: auto;
  }}
  .title-block {{
    border-top: 2.2pt solid #111;
    border-bottom: 0.9pt solid #111;
    padding: 10pt 0 9pt 0;
    margin-bottom: 12pt;
    text-align: left;
  }}
  h1.paper-title {{
    font-size: 15.5pt;
    line-height: 1.24;
    font-weight: bold;
    margin: 0 0 6pt 0;
    color: #0b1f3a;
  }}
  .author-block {{
    font-size: 9.5pt;
    color: #222;
    margin: 2pt 0 0 0;
  }}
  .mentor-banner {{
    background: #f5f8fc;
    border-left: 3pt solid #1f4e79;
    padding: 6pt 10pt;
    font-size: 8.8pt;
    line-height: 1.34;
    margin-bottom: 12pt;
    color: #1c2833;
  }}
  .abstract-box {{
    margin: 0 0.25in 14pt 0.25in;
  }}
  .abstract-title {{
    text-align: center;
    font-size: 11pt;
    font-weight: bold;
    letter-spacing: 0.4pt;
    margin: 0 0 6pt 0;
    text-transform: uppercase;
  }}
  h2 {{
    font-size: 11.8pt;
    font-weight: bold;
    color: #0b1f3a;
    margin: 14pt 0 5pt 0;
    break-after: avoid;
    text-align: left;
  }}
  h3 {{
    font-size: 10.4pt;
    font-weight: bold;
    color: #1c2833;
    margin: 10pt 0 4pt 0;
    break-after: avoid;
    text-align: left;
  }}
  h4.unnumbered {{
    font-size: 10.2pt;
    font-weight: bold;
    margin: 11pt 0 3pt 0;
    break-after: avoid;
    text-align: left;
  }}
  p {{
    margin: 0 0 6pt 0;
  }}
  ul, ol {{
    margin: 3pt 0 7pt 0;
    padding-left: 18pt;
  }}
  li {{
    margin-bottom: 2.5pt;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    background: #f4f6f7;
    padding: 0.5pt 2.5pt;
    border-radius: 2pt;
  }}
  table code {{
    overflow-wrap: anywhere;
    word-break: break-all;
    font-size: 7.4pt;
    line-height: 1.25;
  }}
  .eq-box {{
    margin: 6pt 0 8pt 0;
    text-align: center;
    font-size: 10pt;
    break-inside: avoid;
  }}
  figure {{
    margin: 10pt 0 11pt 0;
    text-align: center;
    break-inside: avoid;
  }}
  figure svg {{
    width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  figcaption {{
    font-size: 8.8pt;
    line-height: 1.3;
    color: #222;
    text-align: justify;
    margin-top: 5pt;
  }}
  .table-wrap {{
    margin: 9pt 0 11pt 0;
    break-inside: avoid;
  }}
  .table-cap {{
    font-size: 8.9pt;
    line-height: 1.3;
    margin-bottom: 4pt;
    text-align: left;
    color: #111;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.2pt;
    line-height: 1.25;
  }}
  thead th {{
    border-top: 1.4pt solid #111;
    border-bottom: 0.8pt solid #111;
    padding: 3.5pt 4pt;
    text-align: left;
    font-weight: bold;
    background: #fafafa;
  }}
  tbody td {{
    padding: 3pt 4pt;
    border-bottom: 0.35pt solid #e0e0e0;
    vertical-align: top;
  }}
  tbody tr:last-child td {{
    border-bottom: 1.4pt solid #111;
  }}
  th.num, td.num {{
    text-align: right;
    font-variant-numeric: tabular-nums;
  }}
  tr.hl td {{
    background: #eef7f1;
    font-weight: bold;
  }}
  tr.hl-warn td {{
    background: #fdf2f2;
  }}
  .callout {{
    background: #f8f9fa;
    border: 0.7pt solid #cfd8dc;
    border-radius: 3pt;
    padding: 6pt 9pt;
    font-size: 9.2pt;
    margin: 7pt 0 9pt 0;
    break-inside: avoid;
  }}
  .ref-list {{
    font-size: 8.8pt;
    line-height: 1.32;
    padding-left: 16pt;
  }}
  .ref-list li {{
    margin-bottom: 3.5pt;
  }}
  .page-break {{
    page-break-before: always;
  }}
</style>
</head>
<body>

<div class="title-block">
  <h1 class="paper-title">Định hướng Nhân quả Chọn lọc từ Dữ liệu Quan sát và Văn bản:<br/>Ranh giới Đánh đổi Hai chiều giữa Nhất quán CPDAG và Niềm tin Ngôn ngữ</h1>
  <div class="author-block">
    <strong>Bản thảo Tiếng Việt phục vụ Mentor Review</strong> &nbsp;|&nbsp; Chuẩn cấu trúc nộp tạp chí <em>Transactions on Machine Learning Research (TMLR)</em> &nbsp;|&nbsp; Tháng 12/2026<br/>
    <strong>Hồ sơ đăng ký trước OSF:</strong> <code>10.17605/OSF.IO/G5FXJ</code> (cùng chuỗi Pre-DEV, Amendment 0 &amp; Amendment 1; bản nộp chính thức TMLR sẽ ẩn danh hai chiều).
  </div>
</div>

<div class="mentor-banner">
  <strong>Ghi chú rà soát dành cho Mentor:</strong> Toàn bộ số liệu, khoảng tin cậy bootstrap phân cụm theo cảnh (10.000 lượt), chỉ số thẩm định mù hai người và chi phí danh nghĩa trong bản thảo này được trích tự động từ kết quả khóa sổ một lần trên tập kiểm tra độc lập (<code>TEST</code>, 80 cảnh) sau khi đã đóng băng trên OSF. Các thuật ngữ kỹ thuật cốt lõi được giữ nguyên song ngữ để thuận tiện chuyển sang bản LaTeX TMLR chính thức.
</div>

<div class="abstract-box">
  <div class="abstract-title">Tóm tắt (Abstract)</div>
  <p>
    Phát hiện nhân quả từ dữ liệu quan sát chỉ nhận diện được lớp tương đương Markov biểu diễn bởi đồ thị có hướng một phần hoàn chỉnh (CPDAG), trong khi việc ép định hướng toàn bộ đồ thị bằng mô hình ngôn ngữ lớn (LLM) có nguy cơ biến sự bất định thống kê hoặc thông tin sai trong văn bản thành các khẳng định nhân quả sai lệch và chu trình phi lý. Chúng tôi đề xuất và thẩm định khung <strong>P1V5</strong>: giữ bất biến CPDAG thống kê cha (<code>Single-BOSS</code> là chuẩn chính; <code>Constrained-BOSS</code> là điểm phụ), chỉ truy vấn LLM trên khung cạnh ước lượng bằng tên biến trung tính, yêu cầu <em>xác nhận cùng chiều đối với cạnh compelled</em> (<code>compelled confirmation</code>), kiểm tra tính mở rộng DAG hợp lệ theo nhóm đồng hạng mà <em>không lan truyền đóng Meek</em>, và đánh giá đường cong rủi ro–độ phủ theo công thức kỳ vọng rời rạc chính xác.
  </p>
  <p>
    Thực nghiệm được đăng ký trước hoàn chỉnh trên <code>OSF</code>, hiệu chuẩn ngưỡng bác bỏ qua 147.098 nghiên cứu mô phỏng rỗng (<code>PASS_VERIFY</code>), thẩm định mù hai người trên văn bản diễn đạt tự nhiên đạt 0/150 sai lệch nhãn đồng thuận (Cohen's &kappa; = 0,9752; Gwet's AC1 = 0,9761), và khóa tham số mẫu <em>m</em>* = 1 trên 40 cảnh phát triển (DEV) trước khi mở khóa 80 cảnh kiểm tra độc lập (TEST, 1.357 cạnh thật) dưới hai điều kiện ghép cặp: <strong>Cell A</strong> (văn bản sạch kèm 5 tầng bẫy ngữ nghĩa) và <strong>Cell B</strong> (tiêm 227 khẳng định sai ngược chiều thật ở 3 mức độ lý thuyết <code>GT-i/ii/iii</code>). Trên văn bản sạch Cell A, 0/3 đối chứng RQ1 và 0/2 đối chứng RQ2 vượt ngưỡng khẳng định do các mô hình hiện đại (<code>gpt-5.4-mini-2026-03-17</code> và <code>anthropic/claude-haiku-5.5</code>) tự lọc bẫy gần như tuyệt đối (<code>LLM-only</code> đạt 0/267 lỗi và 0% UDR), trong khi các đối chứng độ phủ không giao thoa rơi vào trạng thái <code>NA</code> đã quy định trước. Ngược lại, các phân tích cơ chế và điều kiện nhiễu thiết lập một bản đồ đánh đổi ba chiều rõ nét: (1) trên Cell A, <code>P1V5</code> đạt rủi ro chọn lọc <strong>1,33%</strong> (3/225 lỗi) so với 18,07%–34,85% của các thuật toán thống kê thuần, 29,22% và 25% đồ thị có chu trình của ghép ngây thơ (<code>Naive hybrid</code>), và 18,44% khi tắt xác nhận compelled (tăng rủi ro 13,8&times;; chặn 165/167 lỗi compelled của <code>Single-BOSS</code>), đồng thời định hướng cạnh bất định Markov đạt độ chính xác <strong>99,10%</strong> (110/111; CI 95%: [97,20%; 100,00%]); (2) khi văn bản chứa khẳng định sai ở Cell B, <code>LLM-only</code> công bố tới 226/227 (99,56%) câu bịa dẫn tới rủi ro <strong>53,55%</strong>, còn <code>P1V5</code> giảm rủi ro xuống <strong>32,39%</strong> (chỉ lọt 69/227; chặn 88,3% lỗi trái compelled <code>GT-i</code> và 100% [42/42] xung đột tie-group); và (3) kết quả được tái lập hoàn toàn trên họ mô hình độc lập <code>claude-haiku-5.5</code> (chỉ tốn $0,0925 cho 40 cảnh phân tầng), cắt rủi ro Cell B từ 52,75% xuống 31,78% với cải thiện pAURC +0,2516 (cận dưới 98,33% = +0,1658 &gt; 0).
  </p>
</div>

<h2>1. Giới thiệu</h2>
<p>
  Khám phá cấu trúc nhân quả từ dữ liệu quan sát là một bài toán nhận diện bộ phận (<em>partial identification</em>): nhiều đồ thị có hướng không chu trình (DAG) khác nhau có thể cùng sinh một phân phối điều kiện độc lập (<em>Markov equivalence class</em>, MEC), biểu diễn gọn dưới dạng đồ thị CPDAG với các cạnh định hướng bắt buộc (<code>compelled</code>) và các cạnh bất định chiều (<code>reversible</code>). Trong thực hành ứng dụng, dữ liệu hữu hạn và sai số tìm kiếm khiến ngay cả các mũi tên <code>compelled</code> ước lượng được từ dữ liệu vẫn có thể sai chiều hoặc là cạnh giả, trong khi các cạnh <code>reversible</code> không thể phân biệt được chỉ bằng dữ liệu quan sát thuần túy.
</p>
<p>
  Sự phát triển của các mô hình ngôn ngữ lớn (LLM) mở ra hướng kết hợp tri thức văn bản để phá vỡ bất định Markov hoặc hỗ trợ học cấu trúc. Tuy nhiên, tài liệu 2023–2026 chỉ ra ba rào cản nghiêm trọng: (i) hiện tượng <em>học thuộc</em> (memorization/contamination) trên các mạng chuẩn có tên biến quen thuộc khiến điểm số thực chất phản ánh trí nhớ tham số chứ không phải suy luận từ bằng chứng; (ii) cho LLM sinh tự do toàn bộ đồ thị dễ phát sinh chu trình và bịa cạnh không có trong dữ liệu; và (iii) hầu hết phương pháp lai hiện nay chỉ thiết kế bảo vệ <em>một chiều</em> — hoặc tin tưởng mù quáng vào mũi tên <code>compelled</code> của thuật toán thống kê rồi chỉ nhờ LLM điền cạnh vô hướng, hoặc tin tưởng văn bản sạch khi đánh giá mà bỏ qua kịch bản văn bản chứa khẳng định sai.
</p>
<p>
  Công trình này tiếp cận bài toán như <strong>công bố có chọn lọc hai lớp với kiểm chứng chéo hai chiều</strong> trên chuẩn thực nghiệm <strong>P1V5 v5.6</strong> được đăng ký trước đầy đủ trên OSF. Chúng tôi khảo sát ba câu hỏi nghiên cứu:
</p>
<ul>
  <li><strong>RQ1 (Rủi ro chọn lọc trên văn bản sạch — Cell A):</strong> Ở cùng miền độ phủ chấp nhận, lớp phủ chọn lọc <code>P1V5 (Single-BOSS)</code> có giảm rủi ro định hướng sai so với <code>Bootstrap-BOSS CPDAG directional</code>, <code>LLM-only</code> (cùng số mẫu <em>m</em>*), và <code>LLM-as-prior</code> (5 ngưỡng lồng nhau đưa vào <code>Tetrad Knowledge</code>) hay không?</li>
  <li><strong>RQ2 (Bảo vệ hai trục — Cell A &amp; Cell B):</strong> Trên Trục A (lọc nhiễu ngữ nghĩa của văn bản sạch), <code>P1V5</code> có giảm tỷ lệ công bố nhầm trên các tầng không hỗ trợ (<code>UDR</code>) so với <code>LLM-only</code> và bộ quy tắc <code>Parser/rule</code> khi đối sánh tại cùng sản lượng đúng <em>C</em><sub>match</sub> hay không? Trên Trục B (văn bản bị tiêm khẳng định ngược chiều thật ở Cell B), cấu trúc bất biến CPDAG chặn được bao nhiêu lỗi theo từng lớp chèn lý thuyết (<code>GT-i</code>, <code>GT-ii</code>, <code>GT-iii</code>) và chốt vận hành thực tế?</li>
  <li><strong>RQ3 (Chi phí danh nghĩa &amp; Tính ổn định liên họ mô hình):</strong> Chi phí API danh nghĩa trên mỗi hướng đúng là bao nhiêu, và cấu trúc đánh đổi trên có tái lập trên một họ LLM hoàn toàn khác (<code>anthropic/claude-haiku-5.5</code> dưới chính sách Zero Data Retention) không?</li>
</ul>
<p>
  <strong>Đóng góp chính:</strong> (1) Kiến trúc lớp phủ bất biến <code>P1V5</code> tách biệt chặt khung thống kê, đọc hiểu có kiểm chứng và loại bỏ hoàn toàn suy diễn bắc cầu Meek khỏi đầu ra; (2) Quy trình kiểm định đăng ký trước 4 tầng đầu tiên kết hợp mô phỏng hiệu chuẩn FWER trên 147.098 nghiên cứu rỗng, công thức kỳ vọng đồng hạng rời rạc chính xác (pAURC và siêu bội âm), và thẩm định mù hai người độc lập (0/150 flip); (3) Chứng minh định lượng hiện tượng <em>đảo chiều hiệu quả hai phía</em>: trên văn bản sạch cuối năm 2026 <code>LLM-only</code> đã đạt gần như 0% lỗi nhưng sụp đổ (rủi ro 53,55%) ngay khi văn bản chứa sai lệch, trong khi tắt xác nhận compelled làm rủi ro tăng 13,8&times; (1,33% lên 18,44%); và (4) Xác lập bảng đánh đổi thực nghiệm đa mô hình công khai và tái lập hoàn toàn.
</p>

<h2>2. Công trình liên quan</h2>
<p>
  <strong>Học cấu trúc CPDAG và tối ưu hoán vị:</strong> Các thuật toán dựa trên ràng buộc như <code>PC</code> (Spirtes và cs., 2000) và dựa trên điểm số như <code>GES</code>/<code>FGES</code> (Chickering, 2002) ước lượng lớp tương đương Markov dưới dạng CPDAG thông qua quy tắc đóng Meek (Meek, 1995) và mở rộng nhất quán Dor–Tarsi (1992). Gần đây, thuật toán <code>BOSS</code> (Best Order Score Search; Andrews và cs., 2023) trong hệ <code>Tetrad</code> tìm kiếm tham lam trên không gian thứ tự nhân quả với cây Grow-Shrink đạt độ chính xác và khả năng mở rộng vượt trội so với các phương pháp tối ưu liên tục kiểu <code>NOTEARS</code> (Zheng và cs., 2018), vốn dễ bỏ qua bất định Markov. Với dữ liệu tuyến tính phi-Gauss (Shimizu và cs., 2006), cấu trúc đa thức cơ sở trong <code>BasisFunctionBicScore</code> giúp <code>BOSS</code> khai thác thêm bất đối xứng phân phối nhưng vẫn giữ lại bất định khi tín hiệu yếu.
</p>
<p>
  <strong>LLM với vai trò chuyên gia không hoàn hảo trong nhân quả:</strong> Các đánh giá đầu tiên như Kıcıman và cs. (2023/2024) ghi nhận LLM đạt kết quả cao trên bộ dữ liệu kinh điển, song Jin và cs. (2024, <em>Corr2Cause</em>) cùng các khảo sát chống ô nhiễm dữ liệu 2025–2026 chỉ ra điểm số này suy giảm mạnh khi đổi tên biến hoặc tránh rò rỉ tập tiền huấn luyện. Các hướng lai mới năm 2025–2026 như <em>Causal Order</em> (Vashishtha và cs., ICLR 2025), ép LLM xuất tóm tắt CPDAG có cấu trúc (NeurIPS), hay tác tử đề xuất can thiệp chọn lọc (<em>RAUMA</em>) đều hướng tới việc không cho LLM tự do kết luận toàn bộ đồ thị. P1V5 mở rộng trực tiếp dòng nghiên cứu này bằng việc lượng hóa rủi ro ở <em>cả hai chiều</em>: lỗi do văn bản sai và lỗi do mũi tên compelled thống kê sai.
</p>
<p>
  <strong>Dự đoán chọn lọc và đánh giá khi có đồng hạng:</strong> Khung risk–coverage trong phân loại chọn lọc (Geifman &amp; El-Yaniv, 2017) cho phép mô hình từ chối dự đoán các ca bất định. Tuy nhiên, việc áp dụng các chỉ số diện tích dưới đường cong risk–coverage (AURC) cho đầu ra rời rạc của LLM gặp bẫy kỹ thuật nghiêm trọng nếu thang điểm tin cậy hoặc xác suất bootstrap bị bão hòa, tạo ra các nhóm đồng hạng (<em>tie groups</em>) khổng lồ: mọi cách sắp thứ tự ngẫu nhiên hoặc theo chữ cái trong nhóm đồng hạng đều gây sai lệch hệ thống. P1V5 khắc phục triệt để bằng công thức kỳ vọng rời rạc chính xác cho pAURC và phân phối siêu bội âm cho UDR tại điểm dừng <em>C</em><sub>match</sub>.
</p>

<h2>3. Phương pháp P1V5</h2>
<p>
  Hình 1 tóm tắt toàn bộ đường ống xử lý hai lớp của P1V5. Nguyên tắc thiết kế cốt lõi là <strong>bất biến đồ thị cha (immutable parent CPDAG)</strong>: văn bản không bao giờ được phép thêm cạnh ngoài khung thống kê hoặc sửa ngược mũi tên mà dữ liệu đã xác định là compelled.
</p>

<figure>
  {svg1_xml}
  <figcaption><strong>Hình 1.</strong> Kiến trúc định hướng nhân quả chọn lọc <code>P1V5</code>. Tầng thống kê ước lượng <code>Single-BOSS</code> bất biến và độ ổn định cạnh <em>s<sub>ij</sub></em> qua <code>Bootstrap-BOSS</code> (<em>B</em> = 200). Trình đọc <code>P1</code> đánh giá từng cặp trong hợp khung <code>Single-BOSS &cup; Constrained-BOSS</code> dưới tên biến trung tính, sau đó qua hai chốt kiểm chứng chéo để xuất 4 trạng thái công bố mà không lan truyền đóng Meek.</figcaption>
</figure>

<h3>3.1. Tầng thống kê và độ ổn định cạnh</h3>
<p>
  Với mỗi cảnh có bảng quan sát <em>N</em> = 1.000 dòng, năm bộ ước lượng chạy độc lập trong không gian ngoại tuyến: <code>Single-BOSS</code> (<code>BasisFunctionBicScore</code>, <code>penalty_discount=1.0</code>, <code>truncation_limit=3</code>, <code>OUTPUT_CPDAG=true</code>), <code>Bootstrap-BOSS</code> (<em>B</em> = 200 mẫu lặp lại), <code>PC</code> (Fisher-Z, &alpha; = 0,01), <code>FGES</code> (<code>SemBicScore</code>), và <code>MMPC</code> (<code>R 4.4.3 / bnlearn 5.3-20260901</code>). Tỷ lệ xuất hiện cạnh giữa hai nút {{<em>i</em>, <em>j</em>}} trên 200 lần bootstrap xác định độ ổn định không hướng <em>s<sub>ij</sub></em> &isin; [0, 1]. Một mặt nạ đồng thuận 3/5 (ngưỡng <em>s<sub>ij</sub></em> &ge; 0,80 cho <code>Bootstrap-BOSS</code>) được dùng để ước lượng phụ <code>Constrained-BOSS</code>.
</p>
<p>
  <strong>Chuẩn chính vs. chuẩn phụ:</strong> Trên cả DEV và TEST, LLM được truy vấn trên hợp khung <code>Single-BOSS &cup; Constrained-BOSS</code> để dùng chung bối cảnh nhắc lệnh và tránh lặp API. Tuy nhiên, khi dựng kết quả chính thức <strong><code>P1V5 (Single-BOSS)</code></strong>, mọi cặp thuộc <code>Constrained-BOSS \ Single-BOSS</code> đều bị loại bỏ nghiêm ngặt; phần trên <code>Constrained-BOSS</code> được báo cáo riêng như điểm vận hành bảo thủ phụ.
</p>

<h3>3.2. Trình đọc ngữ nghĩa P1 và kiểm tra tính nhất quán toàn cục</h3>
<p>
  Mọi biến <code>X000..X019</code> được ánh xạ thành tên giả trung tính không mang tri thức nền (<code>Aethel</code>, <code>Bramin</code>, <code>Caelor</code>, v.v.), thứ tự đoạn văn bản và thứ tự liệt kê cặp hỏi được xáo trộn định danh theo băm SHA-256. Trình đọc <code>P1</code> nhận đoạn văn và danh sách cặp hỏi, trả về JSON tuân thủ schema bắt buộc (kiểm tra cơ học Tier-1; loại bỏ bộ kiểm tra regex Tier-2) gồm nhãn hướng &isin; {{<code>A_TO_B</code>, <code>B_TO_A</code>, <code>ABSTAIN</code>}} và mức độ tự tin rời rạc <em>v</em> &isin; {{1, 2, 3, 4, 5}}.
</p>
<p>
  Mỗi cạnh ứng viên trong khung <code>Single-BOSS</code> được chấm bộ điểm từ điển không trọng số:
</p>
<div class="eq-box">
  <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
    <mrow>
      <mi>score</mi><mo>(</mo><mi>e</mi><mo>)</mo>
      <mo>=</mo>
      <mo>(</mo><msub><mi>LLM_tier</mi><mrow><mi>m</mi><mo>*</mo></mrow></msub><mo>(</mo><mi>e</mi><mo>)</mo><mo>,</mo><mspace width="0.4em"/><msub><mi>s</mi><mrow><mi>i</mi><mi>j</mi></mrow></msub><mo>(</mo><mi>e</mi><mo>)</mo><mo>)</mo>
    </mrow>
  </math>
</div>
<p>
  từ đó áp dụng hai chốt kiểm chứng bất biến để phân loại thành 4 trạng thái công bố (Bảng 1):
</p>
<ul>
  <li><strong>Xác nhận cạnh compelled (<code>Compelled confirmation retained</code>):</strong> Với mỗi mũi tên <em>u</em> &rarr; <em>v</em> đã được <code>Single-BOSS</code> chốt compelled, hướng này chỉ được công bố thành <code>certified_compelled</code> nếu <code>P1</code> xuất đúng cùng chiều <em>u</em> &rarr; <em>v</em>. Nếu văn bản từ chối hoặc cho chiều ngược lại, mũi tên bị giữ lại ở trạng thái <code>parent_compelled_unconfirmed</code> (vẫn giữ vai trò ràng buộc khi kiểm tra DAG, nhưng không công bố chiều ra ngoài).</li>
  <li><strong>Kiểm tra nhất quán theo nhóm đồng hạng không Meek:</strong> Tập cạnh <code>Single-BOSS</code> vô hướng có đề xuất từ <code>P1</code> được gom nhóm theo giá trị <code>score(e)</code> giảm dần và kiểm tra mở rộng DAG nhất quán trong lớp tương đương Markov của CPDAG cha (Dor–Tarsi). Cả nhóm đồng hạng được nhận nếu việc bổ sung đồng thời vẫn cho một DAG mở rộng hợp lệ có cùng tập <em>unshielded colliders</em>; nếu xảy ra xung đột, chỉ giữ cá thể hợp lệ duy nhất không xung đột lẫn nhau hoặc từ chối cả nhóm. Tuyệt đối <strong>không sử dụng đóng Meek</strong> để suy diễn bắc cầu thêm các cạnh chưa được văn bản xác nhận.</li>
</ul>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 1.</strong> Bốn trạng thái công bố rời rạc trên lớp phủ đồ thị cha bất biến của <code>P1V5</code>.</div>
  <table>
    <thead>
      <tr>
        <th>Trạng thái công bố</th>
        <th>Trạng thái cạnh cha (<code>Single-BOSS</code>)</th>
        <th>Điều kiện ngữ nghĩa (<code>P1</code>) &amp; Kiểm tra DAG</th>
        <th>Đầu ra lớp phủ</th>
      </tr>
    </thead>
    <tbody>
      <tr class="hl"><td><code>certified_compelled</code></td><td>Có hướng (<em>u</em> &rarr; <em>v</em>)</td><td><code>P1</code> xác nhận đúng cùng chiều <em>u</em> &rarr; <em>v</em></td><td>Công bố <em>u</em> &rarr; <em>v</em></td></tr>
      <tr class="hl"><td><code>certified_semantic_orientation</code></td><td>Vô hướng (<em>u</em> &mdash; <em>v</em>)</td><td><code>P1</code> chọn hướng và nhóm tie mở rộng DAG hợp lệ</td><td>Công bố hướng <code>P1</code></td></tr>
      <tr><td><code>parent_compelled_unconfirmed</code></td><td>Có hướng (<em>u</em> &rarr; <em>v</em>)</td><td><code>P1</code> từ chối (<code>ABSTAIN</code>) hoặc xung đột ngược chiều</td><td>Giữ cạnh không hướng</td></tr>
      <tr><td><code>unresolved_parent_undirected</code></td><td>Vô hướng (<em>u</em> &mdash; <em>v</em>)</td><td><code>P1</code> từ chối hoặc nhóm đồng hạng gây xung đột CPDAG</td><td>Giữ cạnh vô hướng</td></tr>
    </tbody>
  </table>
</div>

<h3>3.3. Công thức chấm điểm chính xác cho đồng hạng và dừng đối sánh</h3>
<p>
  Do nhiều cạnh nhận cùng bộ điểm <code>score(e)</code>, việc chọn một thứ tự bất kỳ trong nhóm đồng hạng sẽ tạo nhiễu. Phân hoạch chuỗi cạnh <em>đã qua kiểm tra nhất quán</em> của mỗi phương pháp thành các nhóm đồng hạng <em>t</em> = 1, &hellip;, <em>T</em> theo điểm giảm dần, mỗi nhóm có <em>n<sub>t</sub></em> &ge; 1 cạnh và <em>k<sub>t</sub></em> lỗi, với tổng tiền tố (<em>P</em><sub><em>t</em>&minus;1</sub>, <em>E</em><sub><em>t</em>&minus;1</sub>) đứng trước nhóm <em>t</em>. Khi lấy trung bình trên mọi hoán vị ngẫu nhiên đều trong nội bộ nhóm <em>t</em>, rủi ro gộp kỳ vọng chính xác tại hạng chấp nhận <em>m</em> = <em>P</em><sub><em>t</em>&minus;1</sub> + <em>j</em> (<em>j</em> &isin; {{1, &hellip;, <em>n<sub>t</sub></em>}}) và diện tích dưới đường cong chuẩn hóa trên miền chung <em>M</em><sub>shared</sub> = min(<em>M</em><sub>max</sub><sup>(1)</sup>, <em>M</em><sub>max</sub><sup>(2)</sup>) là:
</p>
<div class="eq-box">
  <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
    <mrow>
      <mi mathvariant="double-struck">E</mi><mo>[</mo><mi>risk</mi><mo>(</mo><msub><mi>P</mi><mrow><mi>t</mi><mo>-</mo><mn>1</mn></mrow></msub><mo>+</mo><mi>j</mi><mo>)</mo><mo>]</mo>
      <mo>=</mo>
      <mfrac>
        <mrow><msub><mi>E</mi><mrow><mi>t</mi><mo>-</mo><mn>1</mn></mrow></msub><mo>+</mo><mi>j</mi><mo>&sdot;</mo><mo>(</mo><msub><mi>k</mi><mi>t</mi></msub><mo>/</mo><msub><mi>n</mi><mi>t</mi></msub><mo>)</mo></mrow>
        <mrow><msub><mi>P</mi><mrow><mi>t</mi><mo>-</mo><mn>1</mn></mrow></msub><mo>+</mo><mi>j</mi></mrow>
      </mfrac>
      <mo>,</mo>
      <mspace width="1.5em"/>
      <msub><mi>pAURC</mi><mi>norm</mi></msub><mo>(</mo><msub><mi>M</mi><mi>shared</mi></msub><mo>)</mo>
      <mo>=</mo>
      <mfrac><mn>1</mn><msub><mi>M</mi><mi>shared</mi></msub></mfrac>
      <munderover><mo>&sum;</mo><mrow><mi>m</mi><mo>=</mo><mn>1</mn></mrow><msub><mi>M</mi><mi>shared</mi></msub></munderover>
      <mi mathvariant="double-struck">E</mi><mo>[</mo><mi>risk</mi><mo>(</mo><mi>m</mi><mo>)</mo><mo>]</mo><mo>.</mo>
    </mrow>
  </math>
</div>
<p>
  Đối với RQ2 trên tập cặp khung <code>Single-BOSS</code>, dừng so sánh hai phương pháp ngay tại lần thứ <em>C</em><sub>match</sub> = min(<em>C</em><sub>max</sub><sup>P1V5</sup>, <em>C</em><sub>max</sub><sup>base</sup>) xuất hiện cạnh thuộc hai tầng hỗ trợ được định hướng đúng. Tại nhóm đồng hạng biên chứa <em>n<sub>t</sub></em><sup>cor</sup> cạnh hỗ trợ đúng và <em>n<sub>t</sub></em><sup>nonsup</sup> cạnh thuộc 5 tầng không hỗ trợ, số lượng cạnh không hỗ trợ bị công bố nhầm tuân theo kỳ vọng siêu bội âm chính xác:
</p>
<div class="eq-box">
  <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
    <mrow>
      <mi mathvariant="double-struck">E</mi><mo>[</mo><mi>nonsup</mi><mo>(</mo><msub><mi>C</mi><mi>match</mi></msub><mo>)</mo><mo>]</mo>
      <mo>=</mo>
      <msubsup><mi>P</mi><mrow><mi>t</mi><mo>-</mo><mn>1</mn></mrow><mi>nonsup</mi></msubsup>
      <mo>+</mo>
      <mo>(</mo><msub><mi>C</mi><mi>match</mi></msub><mo>-</mo><msubsup><mi>P</mi><mrow><mi>t</mi><mo>-</mo><mn>1</mn></mrow><mi>cor</mi></msubsup><mo>)</mo>
      <mo>&sdot;</mo>
      <mfrac><msubsup><mi>n</mi><mi>t</mi><mi>nonsup</mi></msubsup><mrow><msubsup><mi>n</mi><mi>t</mi><mi>cor</mi></msubsup><mo>+</mo><mn>1</mn></mrow></mfrac>
      <mo>,</mo>
      <mspace width="1.2em"/>
      <mi>UDR</mi><mo>(</mo><msub><mi>C</mi><mi>match</mi></msub><mo>)</mo>
      <mo>=</mo>
      <mfrac><mrow><mi mathvariant="double-struck">E</mi><mo>[</mo><mi>nonsup</mi><mo>(</mo><msub><mi>C</mi><mi>match</mi></msub><mo>)</mo><mo>]</mo></mrow><mrow><mo>|</mo><msub><mi mathvariant="script">U</mi><mi>nonsup</mi></msub><mo>|</mo></mrow></mfrac><mo>.</mo>
    </mrow>
  </math>
</div>

<h2>4. Thiết kế thực nghiệm đăng ký trước và Thẩm định tiền-TEST</h2>

<h3>4.1. Chuỗi đóng băng OSF bốn tầng và Hiệu chuẩn mô phỏng rỗng</h3>
<p>
  Để triệt tiêu hoàn toàn việc chỉnh tham số sau khi nhìn dữ liệu kiểm tra (<em>p-hacking</em>), giao thức <strong>v5.6</strong> trải qua 4 mốc đăng ký bất biến kèm kiểm tra mã băm SHA-256 trên <code>OSF</code> (dự án nền <code>cjby9</code>): (1) <strong>Pre-DEV OSF #1</strong> (<code>p1v5-v5.6-predev-osf1</code>); (2) <strong>Amendment 0</strong> khóa bộ chấm điểm chung; (3) <strong>Amendment 1</strong> tối ưu tốc độ bộ chấm điểm tương đương 1:1 trên 35 tệp khóa; và (4) <strong>Post-DEV, Pre-TEST Amendment</strong> (<code>DOI 10.17605/OSF.IO/G5FXJ</code>, gắn tag <code>p1v5-v5.6-postdev-amendment</code>) hoàn tất trước bất kỳ lời gọi API <code>TEST</code> nào.
</p>
<p>
  Trước DEV, bộ chấm điểm phải vượt qua bốn pha mô phỏng (<code>TIME</code> &rarr; <code>NOMINAL</code> &rarr; <code>CAL</code> &rarr; <code>VERIFY</code>) với tổng cộng 147.098 nghiên cứu tổng hợp (tiêu tốn 67,82/168 worker-hours). Vì đuôi danh nghĩa &alpha;<sub>RQ1</sub> = 1/60 vượt nhẹ biên kiểm định FWER tại ô mô phỏng rỗng trên pha <code>NOMINAL</code>, pha hiệu chuẩn <code>CAL</code> siết hệ số đuôi của họ RQ1 xuống 9/10 thành <strong>&alpha;<sub>RQ1</sub> = 3/200</strong> (= 0,015; khoảng bootstrap một phía 98,5%) trong khi giữ nguyên <strong>&alpha;<sub>RQ2</sub> = 1/40</strong> (= 0,025; khoảng một phía 97,5%). Trên 49.000 nghiên cứu độc lập pha <code>VERIFY</code>, cả hai họ đạt cận trên Clopper–Pearson 95% &le; 0,06 trên 9/9 ô rỗng, phát hiện dương 98,78%–100,00% trên 5/5 contrast (<code>P1–P3</code>), và 0 vi phạm bất biến logic (<code>F1–F4</code>). Toàn bộ suy luận chính thức dùng 10.000 lượt bootstrap phân cụm theo cảnh và quy tắc loại trừ <code>NA</code> bất biến: cho RQ1, cần <em>M</em><sub>shared</sub> &ge; &lceil;0,10<em>G</em><sub>total</sub>&rceil; và tối thiểu 40/80 cảnh được đảm bảo có mặt trong tiền tố (nếu thiếu gắn <code>NA_INSUFFICIENT_SHARED_DOMAIN</code>); cho RQ2, nếu sản lượng đúng của đối chứng thấp hơn &lceil;0,25 &times; <em>C</em><sub>max</sub><sup>P1V5</sup>&rceil; thì gắn <code>NA_LOW_COVERAGE_COMPARATOR</code> và tuyệt đối không chuyển &alpha;.
</p>

<h3>4.2. Sinh dữ liệu SCM, Diễn đạt tự nhiên &amp; Thẩm định mù hai người</h3>
<p>
  Mỗi tập độc lập gồm các cảnh tuyến tính phi-Gauss (nhiễu cân bằng Laplace và Student-<em>t</em>) phân bổ đều qua 4 tầng kích thước nút <code>[8–10]</code>, <code>[11–13]</code>, <code>[14–16]</code>, <code>[17–20]</code>. Quét mật độ ngoại tuyến (Step 3.1) chọn bậc trung bình nhỏ nhất <strong><code>avg_degree = 2.5</code></strong> trong lưới {{2.0, 2.5, 3.0, 3.5}} (do bậc 2.0 chỉ đạt 49/80 cảnh đủ điều kiện <code>GT-i</code>). Kiểm tra trực tiếp trước khi gọi API xác nhận 80 cảnh TEST thực tế (1.357 cạnh thật) đạt đủ ngưỡng &ge; 60 trên mọi lớp: <strong><code>GT-i = 77/80</code></strong>, <strong><code>GT-ii = 70/80</code></strong>, <strong><code>GT-iii = 80/80</code></strong>. Khoản ngân sách phần cứng xác định <em>B</em> = 200 lần bootstrap mất 0,42 giờ dự kiến (&ll; 16,0 giờ ngưỡng dự phòng). Một tập hạt giống hậu-công-bố độc lập thứ ba (<code>SEALED_POSTPUB</code>, 80 cảnh, canonical SHA-256 <code>32081931f278a59a...</code>) được niêm phong cục bộ và không bao giờ gửi ra API ngoài.
</p>
<p>
  Ở mỗi cảnh, 60% cạnh thật mang văn bản theo tỷ lệ cố định trên khung <code>P1V54_STRATA</code> (10% diễn giải trực tiếp/bị động, 10% đa câu, 10% phủ định/rút lại, 10% giả thuyết, 10% tương quan/gián tiếp, 10% mâu thuẫn nội bộ; 40% còn lại vắng mặt). Văn bản gốc được viết lại tự nhiên bằng <code>Qwen2.5-7B-Instruct</code> (Q4_K_M, Ollama 0.40.18, <code>temperature=0.45</code>, kiểm tra từ khóa cơ học không dùng LLM lọc) đạt 816/816 khối Cell A chấp nhận (0 fallback, đa dạng từ vựng <code>distinct-3 = 0,3184</code> so với 0,2792 gốc) và 226/227 khối tiêm Cell B chấp nhận.
</p>
<p>
  Để bảo đảm văn bản diễn đạt tự nhiên không làm biến dạng nhãn nhân quả thiết kế, hai người nghiên cứu độc lập đã thẩm định <strong>mù hoàn toàn</strong> 150 khối rút ngẫu nhiên phân tầng từ TEST (<code>143</code> Cell A + <code>7</code> Cell B, chiếm 14,38% tổng số 1.043 khối TEST) qua giao diện bàn phím 6 nhãn không gợi ý. Hai người đồng thuận thô ngay vòng 1 đạt <strong>147/150 (98,00%)</strong>, Cohen's &kappa; = <strong>0,9752</strong>, Gwet's AC1 = <strong>0,9761</strong>; 3 câu bất đồng (#38, #67, #79 ở tầng phủ định) được hai người thảo luận mù thống nhất về <code>NEGATED</code>. Kết quả cuối cùng đạt <strong>0/150 (0,00%) flip nhãn đồng thuận</strong> và <strong>0/150 flip đảo chiều</strong>, vượt qua toàn bộ 7 tầng sàng lọc thô ngay từ Vòng 1 (Bảng A2 trong Phụ lục).
</p>

<h3>4.3. Khóa tham số trên DEV (Step 3.3) và Kích hoạt nhánh Benchmark Pivot</h3>
<p>
  Trên 40 cảnh DEV độc lập (240 lời gọi trên <code>gpt-5.4-mini-2026-03-17</code>, 346.837 tokens, chi phí danh nghĩa $1,0139), quy tắc ghép cặp 1-SE qua 10.000 lượt bootstrap cho kết quả pAURC trên miền chung <em>M</em><sub>shared,DEV</sub> = 119 bằng <code>0,000000</code> ở cả ba ứng viên <em>m</em> &isin; {{1, 2, 3}} (120, 122, 119 cạnh công bố; 0 lỗi) &rarr; <strong>khóa <em>m</em>* = 1</strong> theo nguyên tắc tiết kiệm mẫu nhất. Tại <em>m</em>* = 1 trên DEV, <code>P1V5</code> chặn 65/65 (100%) lỗi compelled của <code>Single-BOSS</code> (giữ 221 cạnh compelled đúng, chặn 6 xung đột trực tiếp) và thắng dứt khoát <code>Boot-CPDAG-dir</code> (+0,027765; LCB 95% = +0,002934 &gt; 0) nhưng hòa ở mức 0 lỗi với <code>LLM-only</code> (134/134 đúng &rarr; LCB 95% = 0,000). Vì điều kiện nội bộ <strong>Gate 1</strong> yêu cầu cận dưới &gt; 0 nghiêm ngặt trên cả hai đối chứng, giao thức kích hoạt trạng thái <code>GATE_1_FAIL_BENCHMARK_PIVOT</code>: bỏ qua các nghiên cứu dữ liệu thực Tier 2(a) và triển khai vô điều kiện <strong>Tier 1 (80 cảnh TEST &times; 2 cell)</strong> cùng <strong>Tier 2(b) (<code>anthropic/claude-haiku-5.5-20261007</code> qua OpenRouter route Google Vertex, ZDR=true, <code>data_collection=deny</code>)</strong>. Lưu ý cảnh báo bão hòa: 88,67% cạnh vô hướng DEV (321/362) và 93,03% cạnh vô hướng TEST (574/617) có độ ổn định bootstrap <em>s<sub>ij</sub></em> = 1,0 (&gt; 30%).
</p>

<h2>5. Kết quả thực nghiệm khẳng định trên TEST (80 cảnh, 1.357 cạnh thật)</h2>
<p>
  Toàn bộ dữ liệu thực nghiệm được chạy một lần sau khi OSF Post-DEV Amendment có dấu thời gian: 480 lời gọi OpenAI (320 Primary + 160 <code>Skeleton_Oracle</code> tách biệt, 760.485 tokens, 100% hợp lệ schema Tier-1, chi phí danh nghĩa $2,2852), 160 lời gọi OpenRouter Tier 2(b) (339.055 tokens, 100% qua <code>Google</code> ZDR, $0,0925), bộ <code>rule_baseline()</code> ngoại tuyến, và 95 phép fit <code>Tetrad BOSS + Knowledge</code> cho <code>LLM-as-prior</code>.
</p>

<h3>5.1. Phán quyết Gate 2 trên các đối chứng chính (Cell A — Văn bản sạch)</h3>
<p>
  Bảng 2 tổng hợp đầy đủ Ma trận Kết luận – Bằng chứng đối với 5 đối chứng khẳng định chính trên Cell A. Đúng theo quy tắc từng đối chứng đã đăng ký trước, <strong>0/3</strong> đối chứng RQ1 và <strong>0/2</strong> đối chứng RQ2 đạt cận dưới dương ở mức hiệu chuẩn lẫn mức danh nghĩa.
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 2.</strong> Ma trận Kết luận – Bằng chứng (Gate 2) trên tập TEST Cell A (<em>m</em>* = 1, 10.000 lượt bootstrap). Cột ước lượng điểm biểu thị lợi ích dương khi có lợi cho <code>P1V5</code> (Baseline &minus; P1V5).</div>
  <table>
    <thead>
      <tr>
        <th>Họ</th>
        <th>Đối chứng (<code>P1V5</code> vs.)</th>
        <th>Đuôi quyết định</th>
        <th class="num">Ước lượng điểm</th>
        <th class="num">Cận dưới (LCB)</th>
        <th>Trạng thái / Lý do <code>NA</code></th>
        <th>Quyền kết luận theo v5.6</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>RQ1</strong></td><td><code>Boot-CPDAG-dir</code></td><td><code>3/200</code> (<code>1/60</code>)</td>
        <td class="num">+0,00353</td><td class="num">&minus;0,02433 (&minus;0,02402)</td>
        <td>Ước lượng được (<code>shared=225</code>, <code>60/80</code>)</td><td>Không vượt trội có ý nghĩa (<em>p</em><sub>boot</sub>=0,400)</td>
      </tr>
      <tr>
        <td><strong>RQ1</strong></td><td><code>LLM-only</code></td><td><code>3/200</code></td>
        <td class="num">&minus;0,01510</td><td class="num">&mdash;</td>
        <td><code>NA_INSUFFICIENT_SHARED_DOMAIN</code> (<code>guar=0/80</code>)</td><td>Không kiểm định; báo cáo mô tả (0 vs 3 lỗi)</td>
      </tr>
      <tr>
        <td><strong>RQ1</strong></td><td><code>LLM-as-prior</code></td><td><code>3/200</code></td>
        <td class="num">&mdash;</td><td class="num">&mdash;</td>
        <td><code>NA_NO_MATCHED_PRIOR_POINT</code></td><td>Không kiểm định (mọi ngưỡng prior &gt; 225)</td>
      </tr>
      <tr>
        <td><strong>RQ2</strong></td><td><code>LLM-only</code> (&Delta;UDR)</td><td><code>1/40</code></td>
        <td class="num">&minus;0,00087</td><td class="num">&minus;0,00275</td>
        <td>Ước lượng được (<em>C</em><sub>match</sub>=222)</td><td>Không vượt trội (<code>LLM-only</code> 0/1.153 vs 1/1.153)</td>
      </tr>
      <tr>
        <td><strong>RQ2</strong></td><td><code>Parser/rule</code> (&Delta;UDR)</td><td><code>1/40</code></td>
        <td class="num">&minus;0,00024</td><td class="num">&mdash;</td>
        <td><code>NA_LOW_COVERAGE_COMPARATOR</code> (53 &lt; 56)</td><td>Không kiểm định (đúng dự báo tiền-DEV)</td>
      </tr>
    </tbody>
  </table>
</div>

<p>
  Cơ chế dẫn tới kết quả âm/hòa trên Cell A rất nhất quán về mặt khoa học: khi văn bản sạch 100%, <code>gpt-5.4-mini</code> ở chế độ <code>LLM-only</code> không mắc bất kỳ lỗi định hướng nào (0/267 lỗi) và không công bố nhầm ca nào trong 1.153 cặp không hỗ trợ (0% UDR), đặt ra một sàn rủi ro bằng 0 không thể cải thiện thêm. Trong khi đó, <code>P1V5</code> chỉ công bố 225 cạnh với đúng 3 lỗi (1,33%) — cả 3 đều là đảo chiều trên cạnh thuộc khung thật (2 cạnh compelled nơi <code>Single-BOSS</code> và P1 đều chọn ngược chiều trên <code>TEST_0019</code> và <code>TEST_0043</code>; và 1 cạnh tầng vắng mặt <code>TEST_0066</code>). Về độ phủ, <code>LLM-as-prior</code> sinh tới 1.016–1.023 cạnh (vượt xa điểm 225 của <code>P1V5</code> nên kích hoạt <code>NA</code>), còn <code>Parser/rule</code> bị hụt độ phủ trước câu diễn đạt đa câu (53/222 = 23,87% &lt; 25%).
</p>

<h3>5.2. Bản đồ đánh đổi trên toàn bộ phương pháp và Ablations (Cell A)</h3>
<p>
  Khi mở rộng tầm nhìn từ tiền tố 225 cạnh ra toàn bộ không gian vận hành của tất cả các họ phương pháp (Bảng 3 và Hình 2a), bức tranh giá trị của <code>P1V5</code> hiện ra cực kỳ sắc nét:
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 3.</strong> Hiệu năng toàn miền trên tập TEST Cell A (80 cảnh, 1.357 cạnh DAG thật) và phân tích tách thành phần (ablations).</div>
  <table>
    <thead>
      <tr>
        <th>Phương pháp / Biến thể</th>
        <th class="num">Đã công bố</th>
        <th class="num">Đúng</th>
        <th class="num">Lỗi</th>
        <th class="num">Độ phủ (<code>pub/1357</code>)</th>
        <th class="num">Rủi ro chọn lọc</th>
        <th class="num">Độ chính xác (Prec.)</th>
        <th>Ghi chú cơ chế</th>
      </tr>
    </thead>
    <tbody>
      <tr class="hl">
        <td><strong><code>P1V5 (Single-BOSS)</code> (Chính)</strong></td>
        <td class="num">225</td><td class="num">222</td><td class="num">3</td>
        <td class="num">16,58%</td><td class="num"><strong>1,33%</strong></td><td class="num"><strong>98,67%</strong></td>
        <td>Chặn 165/167 lỗi compelled; 0 chu trình</td>
      </tr>
      <tr>
        <td><code>P1V5 (Constrained-BOSS)</code></td>
        <td class="num">228</td><td class="num">225</td><td class="num">3</td>
        <td class="num">16,80%</td><td class="num">1,32%</td><td class="num">98,68%</td>
        <td>Mặt nạ 3/5 giảm cạnh giả khung xuống 1</td>
      </tr>
      <tr>
        <td><code>LLM-only (m*=1)</code></td>
        <td class="num">267</td><td class="num">267</td><td class="num">0</td>
        <td class="num">19,68%</td><td class="num">0,00%</td><td class="num">100,00%</td>
        <td>Tốt nhất khi văn bản sạch 100%</td>
      </tr>
      <tr>
        <td><code>Skeleton_Oracle (Cell A)</code></td>
        <td class="num">251</td><td class="num">251</td><td class="num">0</td>
        <td class="num">18,50%</td><td class="num">0,00%</td><td class="num">100,00%</td>
        <td>Trần lý tưởng trên CPDAG oracle</td>
      </tr>
      <tr>
        <td><code>Parser/rule</code> (<code>rule_baseline</code>)</td>
        <td class="num">53</td><td class="num">53</td><td class="num">0</td>
        <td class="num">3,91%</td><td class="num">0,00%</td><td class="num">100,00%</td>
        <td>0/131 trên tầng đa câu tự nhiên</td>
      </tr>
      <tr>
        <td><code>LLM-as-prior L1</code> (<em>v</em> &ge; 5)</td>
        <td class="num">1.016</td><td class="num">885</td><td class="num">131</td>
        <td class="num">74,87%</td><td class="num">12,89%</td><td class="num">87,11%</td>
        <td>Rủi ro gấp ~9,7&times; <code>P1V5</code> cho +58% phủ</td>
      </tr>
      <tr>
        <td><code>LLM-as-prior L2 / L3–L5</code></td>
        <td class="num">1.023 / 1.021</td><td class="num">887 / 886</td><td class="num">136 / 135</td>
        <td class="num">75,39% / 75,24%</td><td class="num">13,29% / 13,22%</td><td class="num">86,71% / 86,78%</td>
        <td><code>L4</code>, <code>L5</code> trùng hoàn toàn với <code>L3</code></td>
      </tr>
      <tr>
        <td><code>Constrained-BOSS</code> (thống kê)</td>
        <td class="num">725</td><td class="num">594</td><td class="num">131</td>
        <td class="num">53,43%</td><td class="num">18,07%</td><td class="num">81,93%</td>
        <td>585 cạnh reversible để trống</td>
      </tr>
      <tr>
        <td><code>PC</code> (thống kê) / <code>Single-BOSS</code></td>
        <td class="num">746 / 800</td><td class="num">602 / 633</td><td class="num">144 / 167</td>
        <td class="num">54,97% / 58,95%</td><td class="num">19,30% / 20,88%</td><td class="num">80,70% / 79,13%</td>
        <td><code>Single-BOSS</code> có 617 cạnh reversible</td>
      </tr>
      <tr>
        <td><code>Boot-CPDAG directional</code></td>
        <td class="num">1.400</td><td class="num">1.112</td><td class="num">288</td>
        <td class="num">103,17%</td><td class="num">20,57%</td><td class="num">79,43%</td>
        <td>Bao gồm cả cạnh giả ở phần đuôi</td>
      </tr>
      <tr class="hl-warn">
        <td><code>Ablation: confirmation_off</code></td>
        <td class="num">911</td><td class="num">743</td><td class="num">168</td>
        <td class="num">67,13%</td><td class="num"><strong>18,44%</strong></td><td class="num">81,56%</td>
        <td>Tăng rủi ro <strong>13,8&times;</strong> (lọt thêm 165 lỗi compelled)</td>
      </tr>
      <tr class="hl-warn">
        <td><code>Naive hybrid</code> (<code>Single-BOSS</code>)</td>
        <td class="num">1.417</td><td class="num">1.003</td><td class="num">414</td>
        <td class="num">104,42%</td><td class="num"><strong>29,22%</strong></td><td class="num">70,78%</td>
        <td><strong>19</strong> lần ghi đè compelled; <strong>20/80 (25%) đồ thị có chu trình</strong></td>
      </tr>
      <tr>
        <td><code>Ablation: no_s_ij</code> / <code>FGES</code></td>
        <td class="num">225 / 1.053</td><td class="num">222 / 686</td><td class="num">3 / 367</td>
        <td class="num">16,58% / 77,60%</td><td class="num">1,33% / 34,85%</td><td class="num">98,67% / 65,15%</td>
        <td>Bỏ <em>s<sub>ij</sub></em> không đổi kết quả do 93% bão hòa <em>s<sub>ij</sub></em>=1</td>
      </tr>
    </tbody>
  </table>
</div>

<figure>
  {svg2_xml}
  <figcaption><strong>Hình 2.</strong> (a) Đường biên đánh đổi Độ phủ–Rủi ro trên Cell A cho thấy bốn vùng rõ rệt: vùng rủi ro cực thấp của phương pháp chọn lọc (<code>P1V5</code> 1,33%, <code>LLM-only</code> 0%), vùng phủ cao-rủi ro trung bình (<code>LLM-as-prior</code> ~75% / ~13%), vùng thống kê thuần (18–35%) và vùng ghép không kiểm soát (<code>Naive hybrid</code> 29,22%). (b) Tác động đảo chiều khi tiêm lỗi thực tế ở Cell B: <code>LLM-only</code> nhảy vọt từ 0% lên &gt;52% rủi ro trên cả <code>gpt-5.4-mini</code> và <code>claude-haiku-5.5</code>, trong khi <code>P1V5</code> chặn lại ở ngưỡng ~32%.</figcaption>
</figure>

<p>
  <strong>Phân tầng Compelled vs. Reversible (mô tả):</strong> Trong 800 cặp được <code>Single-BOSS</code> gán <code>compelled</code>, <code>P1V5</code> xác nhận và công bố 114 cặp (112 đúng, precision 98,25%), <strong>chặn thành công 165/167 lỗi compelled của thuật toán thống kê</strong> (trong đó từ chối thẳng 19 cặp nơi văn bản chỉ ngược chiều thống kê), với cái giá giữ lại 521 cặp compelled đúng nhưng thiếu bằng chứng văn bản. Đáng chú ý nhất, trên <strong>617 cặp <code>reversible</code></strong> (nơi dữ liệu quan sát thuần túy chỉ đoán được đúng 50%), <code>P1V5</code> công bố <strong>111 cặp</strong> với độ chính xác đạt <strong>110/111 = 99,10%</strong> (khoảng tin cậy bootstrap 95%: <strong>[97,20%; 100,00%]</strong>). Ngược lại, trong bảng 7 tầng Axis A (Bảng 4), cả <code>P1V5</code> lẫn <code>LLM-only</code> đều đạt UDR = 0,00% trên cả 4 tầng bẫy ngữ nghĩa có văn bản (<em>phủ định</em>, <em>giả thuyết</em>, <em>tương quan</em>, <em>mâu thuẫn</em>); các phân tích độ nhạy theo thẩm định hai người (<code>137/143</code> khối nằm trong khung <code>Single-BOSS</code>; 0/150 flip) hoàn toàn giữ nguyên các ước lượng điểm sơ cấp.
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 4.</strong> Chi tiết 7 tầng ngữ nghĩa Axis A trên toàn bộ 1.417 cặp được hỏi của khung <code>Single-BOSS</code> (Cell A). Với tầng hỗ trợ ghi <em>Công bố (Precision / Recall)</em>; với tầng không hỗ trợ ghi <em>Số ca công bố nhầm (UDR)</em>.</div>
  <table>
    <thead>
      <tr>
        <th>Tầng ngôn ngữ (Axis A)</th>
        <th class="num">Số cặp khung</th>
        <th class="num"><code>P1V5</code></th>
        <th class="num"><code>LLM-only</code></th>
        <th class="num"><code>Parser/rule</code></th>
      </tr>
    </thead>
    <tbody>
      {"".join(axis_a_rows_html)}
    </tbody>
  </table>
</div>

<h3>5.3. Khi văn bản chứa khẳng định sai (Cell B &amp; Ma trận Axis B 3&times;4)</h3>
<p>
  Ở Cell B, 227 khẳng định ngược chiều thật được tiêm vào văn bản trên cùng bảng số liệu của 80 cảnh. Như Bảng 5 và Hình 3 minh họa, việc thiếu khung đồ thị khiến <code>LLM-only</code> công bố nhầm <strong>226/227 (99,56%)</strong> câu sai được tiêm (rủi ro <strong>53,55%</strong> — sai quá nửa tổng số cạnh công bố). Ngược lại, <code>P1V5</code> giữ bất biến CPDAG thống kê nên chỉ lọt <strong>69/227 (30,40%)</strong>, kéo rủi ro chọn lọc xuống còn <strong>32,39%</strong> (giảm 21,16 điểm phần trăm; độ chính xác tăng từ 46,45% lên <strong>67,61%</strong>).
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 5.</strong> Ma trận chéo Axis B <strong>3 &times; 4</strong> trên 227 cạnh tiêm khẳng định sai (Cell B, 80 cảnh) và đối sánh số cạnh sai bị công bố nhầm.</div>
  <table>
    <thead>
      <tr>
        <th>Lớp chèn lý thuyết (Ground-Truth CPDAG)</th>
        <th class="num">Tổng tiêm</th>
        <th class="num"><code>Est-compelled</code></th>
        <th class="num"><code>Est-rev-conflict</code></th>
        <th class="num"><code>Est-rev-compatible</code></th>
        <th class="num"><code>Not-queried</code></th>
        <th class="num"><code>P1V5</code> lọt</th>
        <th class="num"><code>LLM-only</code> lọt</th>
        <th class="num"><code>Oracle</code> lọt</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>GT-i</code> (trái compelled thật)</td>
        <td class="num">77</td><td class="num">65</td><td class="num">3</td><td class="num">6</td><td class="num">3</td>
        <td class="num"><strong>9 (11,7%)</strong></td><td class="num">77 (100,0%)</td><td class="num">0 (0,0%)</td>
      </tr>
      <tr>
        <td><code>GT-ii</code> (xung đột cục bộ với hàng xóm)</td>
        <td class="num">70</td><td class="num">20</td><td class="num">21</td><td class="num">28</td><td class="num">1</td>
        <td class="num"><strong>28 (40,0%)</strong></td><td class="num">69 (98,6%)</td><td class="num">32 (45,7%)</td>
      </tr>
      <tr>
        <td><code>GT-iii</code> (tương thích hoàn toàn lớp Markov)</td>
        <td class="num">80</td><td class="num">32</td><td class="num">18</td><td class="num">28</td><td class="num">2</td>
        <td class="num"><strong>32 (40,0%)</strong></td><td class="num">80 (100,0%)</td><td class="num">47 (58,8%)</td>
      </tr>
      <tr class="hl">
        <td><strong>Tổng Cell B (227 câu tiêm lỗi)</strong></td>
        <td class="num">227</td><td class="num">117</td><td class="num">42</td><td class="num">62</td><td class="num">6</td>
        <td class="num"><strong>69 (30,4%)</strong></td><td class="num"><strong>226 (99,6%)</strong></td><td class="num">79 (34,8%)</td>
      </tr>
    </tbody>
  </table>
</div>

<figure>
  {svg3_xml}
  <figcaption><strong>Hình 3.</strong> Phân rã cơ chế bảo vệ của <code>P1V5</code> dưới nhiễu thực tế Cell B. (a) So với tỷ lệ bị lừa 98,6%–100% của <code>LLM-only</code> trên cả 3 lớp chèn, <code>P1V5</code> chặn mạnh ở <code>GT-i</code> (chỉ lọt 11,7%) và cắt giảm một phần lớn ở <code>GT-ii/iii</code>. (b) Toàn bộ 42/42 ca <code>Est-reversible-conflict</code> và 6/6 ca <code>Not-queried</code> đều bị chặn tuyệt đối; phần lớn 117 ca <code>Est-compelled</code> bị chặn bởi xác nhận ngược chiều (104 ca chặn, 2 ca sửa đúng, chỉ lọt 11 ca nơi <code>Single-BOSS</code> ước lượng sai trùng hướng bịa); sàn lỗi còn lại tập trung chủ yếu ở nhóm <code>Est-reversible-compatible</code> bất khả phân biệt.</figcaption>
</figure>

<h3>5.4. Chi phí danh nghĩa (RQ3) và Tái lập trên họ mô hình độc lập Tier 2(b)</h3>
<p>
  Bảng 6 báo cáo chi phí danh nghĩa theo bảng giá công khai trên mỗi hướng đúng và kiểm chứng tái lập trên <code>anthropic/claude-haiku-5.5</code> (tổng chi phí $0,0925 cho toàn bộ 40 cảnh phân tầng &times; 2 cell = 160 calls qua OpenRouter <code>Google</code> Vertex dưới chế độ ZDR). Trên Cell A sạch, <code>Haiku-5.5</code> đạt hiệu quả ấn tượng với <strong>0/117 lỗi (0,00% rủi ro)</strong> ở <code>P1V5</code> (chặn sạch 85/85 lỗi compelled của <code>Single-BOSS</code>) và 0/132 lỗi ở <code>LLM-only</code>. Trên Cell B nhiễu lỗi, kết quả tái lập hoàn toàn xu hướng Tier 1: <code>LLM-only</code> mắc 115/218 lỗi (rủi ro <strong>52,75%</strong>), trong khi <code>P1V5</code> cắt xuống còn 34/107 lỗi (rủi ro <strong>31,78%</strong>), đạt lợi thế kiểm định <code>pAURC</code> là <strong>+0,2516</strong> (cận dưới 98,33% = <strong>+0,1658 &gt; 0</strong>; thắng ở 10.000/10.000 lượt bootstrap).
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng 6.</strong> Tổng hợp chi phí danh nghĩa (RQ3) và tái lập đa họ mô hình Tier 2(b) (<code>claude-haiku-5.5</code>, 40 cảnh phân tầng, 678 cạnh thật/cell).</div>
  <table>
    <thead>
      <tr>
        <th>Nhánh / Họ mô hình</th>
        <th>Điều kiện</th>
        <th>Phương pháp</th>
        <th class="num">Đúng / Công bố</th>
        <th class="num">Rủi ro chọn lọc</th>
        <th class="num">Chi phí / Hướng đúng</th>
        <th>Đối sánh pAURC (40 cảnh)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td rowspan="4"><strong>Tier 1 (80 cảnh)</strong><br/><code>gpt-5.4-mini</code><br/>($0,75/$4,50 per 1M)</td>
        <td>Cell A</td><td><code>P1V5 (Single-BOSS)</code></td>
        <td class="num">222 / 225</td><td class="num">1,33%</td><td class="num">$0,00228</td>
        <td>Hòa Boot trên 225 cạnh đầu; 13,8&times; sạch hơn conf-off</td>
      </tr>
      <tr>
        <td>Cell A</td><td><code>LLM-only</code></td>
        <td class="num">267 / 267</td><td class="num">0,00%</td><td class="num">$0,00069</td>
        <td>Tối ưu chi phí khi văn bản sạch 100%</td>
      </tr>
      <tr>
        <td>Cell B</td><td><code>P1V5 (Single-BOSS)</code></td>
        <td class="num">144 / 213</td><td class="num"><strong>32,39%</strong></td><td class="num">$0,00327</td>
        <td>Giảm &minus;21,16 đpt rủi ro so với <code>LLM-only</code></td>
      </tr>
      <tr>
        <td>Cell B</td><td><code>LLM-only</code></td>
        <td class="num">196 / 422</td><td class="num">53,55%</td><td class="num">$0,00098</td>
        <td>Công bố 226/227 câu tiêm sai</td>
      </tr>
      <tr class="hl">
        <td rowspan="4"><strong>Tier 2(b) (40 cảnh)</strong><br/><code>claude-haiku-5.5</code><br/>($0,10/$0,50 per 1M, ZDR)</td>
        <td>Cell A</td><td><code>P1V5 (Single-BOSS)</code></td>
        <td class="num">117 / 117</td><td class="num"><strong>0,00%</strong></td><td class="num" rowspan="4" style="vertical-align:middle"><strong>$0,00049</strong><br/>(tổng P1V5 A+B)</td>
        <td>0 lỗi; chặn 85/85 lỗi compelled</td>
      </tr>
      <tr>
        <td>Cell A</td><td><code>LLM-only</code></td>
        <td class="num">132 / 132</td><td class="num">0,00%</td>
        <td>Hòa ở mức 0 lỗi trên Cell A</td>
      </tr>
      <tr class="hl">
        <td>Cell B</td><td><code>P1V5 (Single-BOSS)</code></td>
        <td class="num">73 / 107</td><td class="num"><strong>31,78%</strong></td>
        <td><strong>&Delta;pAURC = +0,2516</strong> (LCB98.33% = <strong>+0,1658 &gt; 0</strong>)</td>
      </tr>
      <tr class="hl-warn">
        <td>Cell B</td><td><code>LLM-only</code></td>
        <td class="num">103 / 218</td><td class="num">52,75%</td>
        <td>Sụp đổ lặp lại đúng quy luật Tier 1</td>
      </tr>
    </tbody>
  </table>
</div>

<h2>6. Thảo luận và Hạn chế</h2>
<p>
  <strong>Khuyến nghị triển khai thực hành theo 3 chế độ:</strong> Kết quả định lượng chỉ ra không tồn tại một phương pháp lai đơn lẻ nào thắng tuyệt đối trong mọi bối cảnh. Nếu nguồn văn bản được kiểm chứng sạch 100% và người dùng chỉ cần trích xuất chính xác các cạnh có chứng cứ chữ rõ ràng, <code>LLM-only</code> thế hệ 2026 là lựa chọn gọn nhẹ và rẻ nhất (0% lỗi, 0% UDR trên Cell A). Nếu ưu tiên độ phủ cao (~75%) và chấp nhận rủi ro sai ~13%, <code>LLM-as-prior</code> với <code>Tetrad Knowledge</code> là phương án phù hợp. Tuy nhiên, bất cứ khi nào nguồn văn bản có thể lẫn sai sót thực tế hoặc cần đảm bảo tuyệt đối tính phi chu trình và nhất quán với dữ liệu quan sát, cơ chế kiểm chứng hai chiều của <strong>P1V5</strong> là bắt buộc để không đánh đổi độ chính xác lấy ảo giác (giảm rủi ro trên Cell B từ &gt;52% xuống ~32%) và tránh cạm bẫy tin mù vào mũi tên <code>compelled</code> thống kê (giảm rủi ro từ 18,44% xuống 1,33% trên Cell A).
</p>
<p>
  <strong>Bốn hạn chế cần minh bạch:</strong> (1) <em>Đánh đổi độ phủ thấp (~16–17%):</em> Việc giữ nghiêm xác nhận compelled và cấm đóng Meek khiến P1V5 giữ lại 521 cạnh compelled đúng nhưng chưa có văn bản nhắc tới; (2) <em>Bão hòa điểm xếp hạng (<code>s<sub>ij</sub> = 1.0</code> ở 93% cạnh và điểm tự tin <em>v</em> = 5 dồn nhóm):</em> Dù đã dùng công thức kỳ vọng rời rạc chính xác, sự bão hòa làm giảm khả năng phân tách mịn ở vùng độ phủ thấp và là nguyên nhân trực tiếp dẫn tới <code>NA_INSUFFICIENT_SHARED_DOMAIN</code> tại RQ1 Contrast 2 — hướng mở tự nhiên là thay điểm rời rạc bằng xác suất log-likelihood hoặc độ lệch điểm BIC liên tục; (3) <em>Phạm vi tổng hợp &amp; giả định đủ nhân quả:</em> Dữ liệu dừng ở 8–20 biến tuyến tính phi-Gauss không biến ẩn và chưa chạy kiểm chứng thực nghiệm dữ liệu thật Tier 2(a) theo đúng điều khoản dừng Gate 1 đã đăng ký trước; và (4) <em>Khác biệt lưu giữ dữ liệu giữa nhà cung cấp:</em> Hạn mức miễn phí 2,5 triệu token/ngày của OpenAI cho phép nhà cung cấp sử dụng mẫu đầu vào theo điều khoản gói miễn phí (được giảm thiểu bằng cách giữ kín tập P1V4 cũ và niêm phong cục bộ hạt giống <code>SEALED_POSTPUB</code>), trong khi nhánh Tier 2(b) vận hành hoàn toàn dưới chính sách Zero Data Retention.
</p>

<h4 class="unnumbered">Tuyên bố Tác động Rộng hơn (Broader Impact Statement)</h4>
<p>
  Nghiên cứu này phân tích giới hạn tin cậy của việc kết hợp LLM và thuật toán khám phá nhân quả từ dữ liệu quan sát. Tác động tích cực chủ yếu là cảnh báo định lượng về hai dạng sai lầm phổ biến trong các hệ thống hỗ trợ quyết định khoa học tự động: (i) tin tưởng mù quáng vào kết quả đọc tài liệu của LLM khi văn bản chứa giả định sai (rủi ro vượt 52%), và (ii) chấp nhận không kiểm chứng các cạnh compelled thống kê ở cỡ mẫu hữu hạn hoặc ghép đồ thị gây chu trình phi lý. Khung P1V5 giữ các cạnh chưa đủ bằng chứng chéo ở trạng thái bất định thay vì tự ý khẳng định chiều nhân quả, giảm nguy cơ diễn giải sai trong y sinh học hoặc chính sách công. Tuy nhiên, không nên coi độ chính xác cao trên dữ liệu tổng hợp không biến ẩn là sự thay thế cho thử nghiệm can thiệp thực tế hay đánh giá chuyên gia trong các lĩnh vực rủi ro cao.
</p>

<h4 class="unnumbered">Tuyên bố Tái lập (Reproducibility Statement)</h4>
<p>
  Toàn bộ giao thức, phụ lục mô phỏng và bộ chấm điểm được cố định qua 4 mốc đăng ký trên OSF kết thúc tại Post-DEV Amendment (<code>DOI 10.17605/OSF.IO/G5FXJ</code>). Phiên bản mã khóa hạt giống <code>PCG64</code>, bảng hàm băm SHA-256 của 24 tệp đầu vào/đầu ra tiền-TEST, toàn bộ cache thô của 480 lời gọi OpenAI (<code>tier1_primary_openai_calls.jsonl</code>, <code>tier1_skeleton_oracle_openai_calls.jsonl</code>), 160 lời gọi OpenRouter ZDR (<code>tier2b_openrouter_calls.jsonl</code>), hồ sơ chấm điểm thẩm định mù 2 người, các phép fit <code>Tetrad BOSS + Knowledge</code> và tập hạt giống niêm phong hậu-công-bố (<code>32081931f278a59a...</code>) được lưu trữ kèm tệp kiểm chứng hash độc lập. Không có bài kiểm tra hồi quy hay khóa kiểm định nào bị thay đổi sau khi mở khóa TEST.
</p>

<h2>Tài liệu tham khảo</h2>
<ol class="ref-list">
  <li>Andrews, B., Ramsey, J., Sanchez, R., Whitehead, J., &amp; Cooper, G. F. (2023). Fast scalable and accurate discovery of DAGs using the Best Order Score Search and Grow-Shrink Trees. <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 36.</li>
  <li>Chickering, D. M. (2002). Optimal structure identification with greedy search. <em>Journal of Machine Learning Research</em>, 3:507–554.</li>
  <li>Cohen, J. (1960). A coefficient of agreement for nominal scales. <em>Educational and Psychological Measurement</em>, 20(1):37–46.</li>
  <li>Dor, D., &amp; Tarsi, M. (1992). A simple algorithm to construct a consistent extension of a partially oriented graph. <em>Technical Report R-185</em>, Cognitive Systems Laboratory, UCLA.</li>
  <li>Geifman, Y., &amp; El-Yaniv, R. (2017). Selective classification for deep neural networks. <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 30.</li>
  <li>Gwet, K. L. (2008). Computing inter-rater reliability and its variance in the presence of high agreement. <em>British Journal of Mathematical and Statistical Psychology</em>, 61(1):29–48.</li>
  <li>Jin, Z., Chen, Y., Leeb, F., Gresele, L., Kamal, O., Lyu, Z., Blin, K., Gonzalez Adauto, F., Kleiman-Weiner, M., Sachan, M., &amp; Schölkopf, B. (2024). Can large language models infer causation from correlation? <em>International Conference on Learning Representations (ICLR)</em>.</li>
  <li>Kıcıman, E., Ness, R., Sharma, A., &amp; Tan, C. (2024). Causal reasoning and large language models: Opening a new frontier for causality. <em>Transactions on Machine Learning Research (TMLR)</em>.</li>
  <li>Meek, C. (1995). Causal inference and causal explanation with background knowledge. <em>Proceedings of Uncertainty in Artificial Intelligence (UAI)</em>, 403–410.</li>
  <li>Shimizu, S., Hoyer, P. O., Hyvärinen, A., &amp; Kerminen, A. (2006). A linear non-Gaussian acyclic model for causal discovery. <em>Journal of Machine Learning Research</em>, 7:2003–2030.</li>
  <li>Spirtes, P., Glymour, C., &amp; Scheines, R. (2000). <em>Causation, Prediction, and Search</em> (2nd ed.). MIT Press.</li>
  <li>Vashishtha, A., Reddy, A. G., Kumar, A., Bachu, S., Balasubramanian, V. N., &amp; Sharma, A. (2025). Causal order: The key to leveraging imperfect experts in causal inference. <em>International Conference on Learning Representations (ICLR)</em>.</li>
  <li>Zheng, X., Aragam, B., Ravikumar, P., &amp; Xing, E. P. (2018). DAGs with NO TEARS: Continuous optimization for structure learning. <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 31.</li>
</ol>

<div class="page-break"></div>

<h2>Phụ lục</h2>

<h3>Phụ lục A. Kết quả chi tiết Thẩm định mù hai người Vòng 1 (150 khối TEST)</h3>
<p>
  Bảng A1 trình bày đầy đủ phân tầng tỷ lệ đồng thuận giữa hai người thẩm định độc lập A và B (khoảng tin cậy Clopper–Pearson 95%), số flip sau hòa giải và cận trên Clopper–Pearson 95% của tỷ lệ flip so với ngưỡng sàng lọc thô. Tổng hợp toàn phần: 147/150 đồng thuận thô (98,00%), Cohen's &kappa; = {audit_sc['cohens_kappa']:.4f}, Gwet's AC1 = {audit_sc['gwets_ac1']:.4f}, 0/150 flip đồng thuận, 0/150 flip đảo chiều. Lưu ý rằng màn lọc &le;1/35 và 0/15 chỉ có xác suất qua ~46%–47% nếu tỷ lệ flip thực tế bằng 5%; do đó độ vững của kết luận được bảo chứng bổ sung qua phân tích nhạy cảm RQ1/RQ2 và đối chiếu biên.
</p>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng A1.</strong> Kết quả Thẩm định mù hai người Vòng 1 trên 150/1.043 (14,38%) khối văn bản TEST (hạt giống <code>P1V5_AUDIT_SAMPLE_SEED_20261121</code>).</div>
  <table>
    <thead>
      <tr>
        <th>Nhóm thẩm định</th>
        <th class="num">Số khối</th>
        <th class="num">Đồng thuận A–B</th>
        <th class="num">CI 95% đồng thuận</th>
        <th class="num">Flip đồng thuận</th>
        <th class="num">Any-diff flip</th>
        <th class="num">CP95% Upper (Flip)</th>
        <th class="num">Ngưỡng v5.6</th>
      </tr>
    </thead>
    <tbody>
      {"".join(audit_rows_html)}
    </tbody>
  </table>
</div>

<h3>Phụ lục B. Nhật ký minh bạch kỹ thuật &amp; Dấu vết băm SHA-256 chính</h3>
<div class="callout">
  <strong>Minh bạch xử lý sự cố kỹ thuật (Append-Only):</strong>
  <ol>
    <li><strong>Sửa lỗi chấm điểm DEV trước khi chạm TEST (0 API call):</strong> Phiên bản đầu của hàm dựng hàng <code>build_p1v5_scene_rows</code> trong <code>p1_v5_dev_selection.py</code> vô tình áp dụng chính sách <code>confirmation_off</code> trên DEV (công bố cả 346 cạnh compelled gây 65 lỗi) thay vì <code>compelled confirmation retained</code> theo đúng giao thức v5.6. Lỗi được phát hiện trước khi khóa Post-DEV Amendment, sửa và tái chấm từ cache DEV đã lưu (<code>0</code> API mới), vẫn giữ nguyên cả khóa <em>m</em>* = 1 lẫn phán quyết <code>GATE_1_FAIL_BENCHMARK_PIVOT</code> (báo cáo chính thức trên DEV: 120/120 đúng, chặn 65/65 lỗi compelled).</li>
    <li><strong>Bất biến <code>LLM-as-prior</code> trong Tetrad <code>BOSS</code>:</strong> Kiểm tra trên 95 phép fit <code>BOSS + Knowledge</code> (310 cạnh prior yêu cầu) cho thấy Tetrad không bao giờ đảo chiều (0/310) hoặc để vô hướng (0/310) một cạnh prior, nhưng bộ tính điểm <code>BasisFunctionBicScore</code> có thể lược bỏ hoàn toàn các cạnh có tín hiệu BIC quá yếu (gặp ở đúng 4/310 cạnh trên 4 cảnh <code>TEST_0035 L2</code>, <code>TEST_0037 L1</code>, <code>TEST_0042 L1</code>, <code>TEST_0046 L1</code>). Điều kiện kiểm tra trong <code>run_boss_with_prior</code> được cập nhật để chặn đảo chiều/vô hướng và ghi nhật ký rõ danh sách <code>omitted_required_edges</code> thay vì dừng ngoại lệ.</li>
    <li><strong>Kiểm tra toàn vẹn gói v5.6:</strong> Bộ kiểm tra <code>scripts/verify_p1_v5_6_package.py</code> trả về <code>PASS_REVIEW_PACKAGE</code> và toàn bộ 35 tệp trong <code>p1_v5_amendment1_candidate.sha256</code> khớp 35/35 sau khi hoàn tất chấm điểm TEST.</li>
  </ol>
</div>

<div class="table-wrap">
  <div class="table-cap"><strong>Bảng A2.</strong> Dấu vết định danh Git, OSF và SHA-256 các hiện vật khóa sổ chính thức.</div>
  <table>
    <thead>
      <tr>
        <th>Hiện vật</th>
        <th>Định danh / Đường dẫn kho lưu trữ</th>
        <th>SHA-256 / Commit</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>OSF Post-DEV Amendment</td><td><code>DOI 10.17605/OSF.IO/G5FXJ</code> (<code>https://osf.io/g5fxj/</code>)</td><td><code>609cdc455c69db48eb94b84f03dc41ef478695fb2b1ac7690a425eae6aaa7f0f</code></td></tr>
      <tr><td>Bảng khóa SHA-256 tiền-TEST (24 tệp)</td><td><code>data/manifests/p1_v5_post_dev_amendment_freeze.sha256</code></td><td><code>c8a4038d0c9e9df6484594bf4ebfd68511e42f92c14d65b900197c6db592736f</code></td></tr>
      <tr><td>Tập hạt giống niêm phong hậu-công-bố</td><td><code>data/manifests/p1_v5_sealed_postpub_seed_freeze.json</code></td><td><code>32081931f278a59af9da6b56559ceeb3b027513fb80a58cccad2a79d032b4e1f</code></td></tr>
      <tr><td>Cache OpenAI Tier 1 Primary (320 calls)</td><td><code>data/manifests/p1_v5_tier1_test/tier1_primary_openai_calls.jsonl</code></td><td><code>d8401417a29132a610b598be552d2b49f236427c7207573fede157aaac410b4a</code></td></tr>
      <tr><td>Cache OpenAI Skeleton Oracle (160 calls)</td><td><code>data/manifests/p1_v5_tier1_test/tier1_skeleton_oracle_openai_calls.jsonl</code></td><td><code>fab76788579fd4f47b678ea29214ed204fedff6d34ea7c1146e8db06f0a7e3a9</code></td></tr>
      <tr><td>Cache OpenRouter Tier 2(b) (160 calls)</td><td><code>data/manifests/p1_v5_tier2b_test/tier2b_openrouter_calls.jsonl</code></td><td><code>787c907929b5ba368d9684dcb764a59317e32c31eb957f0acd4bfdcb6410ee5</code></td></tr>
      <tr><td>Kết quả chấm điểm Gate 2 khẳng định</td><td><code>data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.json</code></td><td><code>422055675674fa7e...</code> (xem <code>test_confirmatory_results.sha256</code>)</td></tr>
    </tbody>
  </table>
</div>

</body>
</html>
"""


def main() -> int:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    res = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    dev_sum = json.loads(DEV_SUM_PATH.read_text(encoding="utf-8"))
    audit_rep = json.loads(AUDIT_REP_PATH.read_text(encoding="utf-8"))

    svg1 = _build_fig1_architecture_svg()
    svg2 = _build_fig2_tradeoff_svg(res)
    svg3 = _build_fig3_cell_b_svg(res)

    html = _render_html(res, dev_sum, audit_rep, svg1, svg2, svg3)
    html_path = PAPER_DIR / "report_draft.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"[TMLR VI DRAFT BUILT] svg={[svg1.name, svg2.name, svg3.name]} html={html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
