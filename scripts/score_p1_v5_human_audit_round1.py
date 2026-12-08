"""Offline two-human audit consensus recorder and official Round 1 scorer for P1V5 v5.6."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_text_and_audit import AUDIT_LABELS, score_two_human_audit  # noqa: E402

CORPORA_DIR = ROOT / "data" / "manifests" / "p1_v5_corpora"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError(f"Empty JSONL file: {path}")
    return rows


def _index_annotator_rows(rows: list[dict[str, Any]], name: str) -> dict[int, dict[str, Any]]:
    indexed: dict[int, dict[str, Any]] = {}
    for row in rows:
        idx = int(row["audit_index"])
        lbl = str(row["label"])
        if lbl not in AUDIT_LABELS:
            raise ValueError(f"Invalid label {lbl!r} in {name} at audit_index={idx}")
        if idx in indexed:
            raise ValueError(f"Duplicate audit_index={idx} in {name}")
        indexed[idx] = row
    return indexed


def _parse_adjudications(items: list[str]) -> dict[int, str]:
    parsed: dict[int, str] = {}
    for raw in items:
        if "=" not in raw:
            raise ValueError(f"Expected INDEX=LABEL for --adjudication, got {raw!r}")
        idx_s, lbl = raw.split("=", 1)
        idx = int(idx_s.strip())
        lbl_s = lbl.strip()
        if lbl_s not in AUDIT_LABELS:
            raise ValueError(f"Invalid adjudication label {lbl_s!r} for index {idx}")
        if idx in parsed:
            raise ValueError(f"Duplicate adjudication for index {idx}")
        parsed[idx] = lbl_s
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description="Record two-human audit consensus and score Round 1.")
    parser.add_argument("--a-jsonl", type=Path, default=CORPORA_DIR / "test_human_audit_r1_A.jsonl")
    parser.add_argument("--b-jsonl", type=Path, default=CORPORA_DIR / "test_human_audit_r1_B.jsonl")
    parser.add_argument("--blind-json", type=Path, default=CORPORA_DIR / "test_human_audit_r1_blind_150.json")
    parser.add_argument("--key-json", type=Path, default=CORPORA_DIR / "test_human_audit_r1_key_150.json")
    parser.add_argument("--cell-a-jsonl", type=Path, default=CORPORA_DIR / "test_cell_a_blocks.jsonl")
    parser.add_argument("--cell-b-inj-jsonl", type=Path, default=CORPORA_DIR / "test_cell_b_injected_blocks.jsonl")
    parser.add_argument("--cell-b-jsonl", type=Path, default=CORPORA_DIR / "test_cell_b_blocks.jsonl")
    parser.add_argument(
        "--adjudication",
        action="append",
        default=[],
        help="Explicit human adjudication override in INDEX=LABEL form (repeatable)",
    )
    parser.add_argument("--out-consensus", type=Path, default=CORPORA_DIR / "test_human_audit_r1_consensus.jsonl")
    parser.add_argument("--out-report", type=Path, default=CORPORA_DIR / "test_human_audit_r1_score_report.json")
    args = parser.parse_args()

    adjudications = _parse_adjudications(args.adjudication)
    a_by_idx = _index_annotator_rows(_load_jsonl(args.a_jsonl), "annotator_a")
    b_by_idx = _index_annotator_rows(_load_jsonl(args.b_jsonl), "annotator_b")
    blind_items = json.loads(args.blind_json.read_text(encoding="utf-8"))
    grading_key = json.loads(args.key_json.read_text(encoding="utf-8"))

    if len(blind_items) != len(grading_key) or len(blind_items) != 150:
        raise ValueError(f"Expected 150 items in blind/key files, got {len(blind_items)} / {len(grading_key)}")

    a_map: dict[str, str] = {}
    b_map: dict[str, str] = {}
    consensus_map: dict[str, str] = {}
    consensus_rows: list[dict[str, Any]] = []
    adjudicated_indices: list[int] = []

    for blind_row, key_row in zip(blind_items, grading_key):
        idx = int(blind_row["audit_index"])
        bid = str(blind_row["block_id"])
        if int(key_row["audit_index"]) != idx or str(key_row["block_id"]) != bid:
            raise ValueError(f"Mismatch between blind_json and key_json at audit_index={idx}")
        if idx not in a_by_idx or idx not in b_by_idx:
            raise ValueError(f"Missing annotator record for audit_index={idx}")
        ra, rb = a_by_idx[idx], b_by_idx[idx]
        if str(ra["block_id"]) != bid or str(rb["block_id"]) != bid:
            raise ValueError(f"block_id mismatch at audit_index={idx}")

        la = str(ra["label"])
        lb = str(rb["label"])
        if la == lb:
            if idx in adjudications:
                raise ValueError(f"Adjudication provided for already-agreed audit_index={idx} ({la})")
            consensus = la
            was_adjudicated = False
        else:
            if idx not in adjudications:
                raise ValueError(f"Missing adjudication for disagreement at audit_index={idx} ({la} vs {lb})")
            consensus = adjudications[idx]
            was_adjudicated = True
            adjudicated_indices.append(idx)

        a_map[bid] = la
        b_map[bid] = lb
        consensus_map[bid] = consensus
        consensus_rows.append(
            {
                "audit_index": idx,
                "block_id": bid,
                "label_a": la,
                "label_b": lb,
                "consensus_label": consensus,
                "human_adjudicated": was_adjudicated,
            }
        )

    unused = sorted(set(adjudications) - set(adjudicated_indices))
    if unused:
        raise ValueError(f"Unused adjudications for non-existent indices: {unused}")

    args.out_consensus.parent.mkdir(parents=True, exist_ok=True)
    args.out_consensus.write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in consensus_rows) + "\n",
        encoding="utf-8",
    )

    score = score_two_human_audit(grading_key, consensus_map, a_map, b_map)

    flip_details: list[dict[str, Any]] = []
    direction_inverting_flips = 0
    for key_row in grading_key:
        bid = str(key_row["block_id"])
        cons = consensus_map[bid]
        const = str(key_row["construction_label"])
        if cons != const:
            if {cons, const} == {"A_TO_B_DIRECT", "B_TO_A_DIRECT"}:
                direction_inverting_flips += 1
            flip_details.append(
                {
                    "audit_index": int(key_row["audit_index"]),
                    "block_id": bid,
                    "audit_stratum": str(key_row["audit_stratum"]),
                    "construction_label": const,
                    "label_a": a_map[bid],
                    "label_b": b_map[bid],
                    "consensus_label": cons,
                }
            )

    cell_a_count = sum(1 for l in args.cell_a_jsonl.read_text(encoding="utf-8").splitlines() if l.strip())
    cell_b_inj_count = sum(1 for l in args.cell_b_inj_jsonl.read_text(encoding="utf-8").splitlines() if l.strip())
    total_text_blocks = cell_a_count + cell_b_inj_count

    sha_targets = [
        args.a_jsonl,
        args.b_jsonl,
        args.out_consensus,
        args.blind_json,
        args.key_json,
        args.cell_a_jsonl,
        args.cell_b_jsonl,
        args.cell_b_inj_jsonl,
    ]
    report = {
        "round": 1,
        "adjudicated_indices": adjudicated_indices,
        "total_consensus_flips": len(flip_details),
        "direction_inverting_flips": direction_inverting_flips,
        "consensus_flip_details": flip_details,
        "audited_fraction_of_test_blocks": {
            "audited_blocks": len(grading_key),
            "cell_a_blocks": cell_a_count,
            "cell_b_injected_blocks": cell_b_inj_count,
            "total_test_text_blocks": total_text_blocks,
            "fraction": len(grading_key) / total_text_blocks if total_text_blocks else 0.0,
        },
        "audit_score": score,
        "sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): _sha256_file(p) for p in sha_targets},
    }
    args.out_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"[AUDIT R1 SCORED] coarse_screen_passed={score['coarse_screen_passed']} "
        f"failed_strata={score['failed_strata']} consensus_flips={len(flip_details)}/{score['total_blocks']} "
        f"dir_inversions={direction_inverting_flips} raw_agree={score['pooled_human_human_agreement']:.4f} "
        f"kappa={score['cohens_kappa']:.4f} ac1={score['gwets_ac1']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

