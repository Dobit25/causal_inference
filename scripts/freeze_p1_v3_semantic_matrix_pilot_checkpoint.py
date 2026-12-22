"""Freeze the completed Nano/Mini x none/medium semantic pilot matrix."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_semantic_matrix_pilot_checkpoint.yaml"
SCRIPT = Path(__file__).resolve()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def line(value: Any) -> bytes:
    return canonical(value) + b"\n"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def artifact(relative: str) -> dict[str, Any]:
    path = ROOT / relative
    if not path.is_file():
        raise RuntimeError(f"missing frozen pilot artifact: {relative}")
    return {"path": relative, "bytes": path.stat().st_size, "sha256": digest(path)}


def load_json(relative: str) -> dict[str, Any]:
    value = json.loads((ROOT / relative).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"expected JSON object: {relative}")
    return value


def matrix_row(name: str, row: dict[str, Any], cfg: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    audit = load_json(row["audit"])
    expected = cfg["scope"]
    counts = audit["counts"]
    if counts["logical_calls"] != expected["expected_logical_calls_per_cell"]:
        raise RuntimeError(f"logical-call drift: {name}")
    if counts["pair_records"] != expected["expected_pair_records_per_cell"]:
        raise RuntimeError(f"pair-record drift: {name}")
    if counts["six_vote_groups"] != expected["expected_six_vote_groups_per_cell"]:
        raise RuntimeError(f"six-vote-group drift: {name}")
    if counts["production_reference_pair_agreements"] != counts["pair_records"]:
        raise RuntimeError(f"validator disagreement: {name}")
    pair = audit["pair_level"]
    automatic = audit["new_responses"]["balanced_new_rule"]["automatic"]
    review = audit["new_responses"]["balanced_new_rule"]["auto_plus_review"]
    usage = audit["usage"]
    summary = {
        "cell": name,
        "model_snapshot": row["model_snapshot"],
        "reasoning_effort": row["reasoning_effort"],
        "max_output_tokens": row["max_output_tokens"],
        "logical_calls": counts["logical_calls"],
        "provider_attempts": counts["provider_attempts"],
        "provider_error_attempts": counts["provider_error_attempts"],
        "fully_valid_responses": counts["fully_valid_responses"],
        "pair_records": pair["total"],
        "valid_pairs": pair["valid"],
        "pair_validity": pair["validity"],
        "validator_statuses": pair["validator_statuses"],
        "automatic": automatic,
        "auto_plus_review": review,
        "usage": usage,
        "development_diagnostic_only": True,
    }
    dependencies = [artifact(row[key]) for key in ("config", "raw_cache", "pair_records", "groups", "audit", "report")]
    return summary, dependencies


def report(manifest: dict[str, Any]) -> bytes:
    by_name = {row["cell"]: row for row in manifest["matrix"]}
    lines = [
        "# P1-v3 — Frozen semantic pilot matrix", "",
        "Checkpoint này đóng băng toàn bộ thí nghiệm `Nano/Mini × none/medium` trên đúng sáu pilot scenes. Đây là development diagnostic, không phải bằng chứng xác nhận độc lập.", "",
        "| Cell | Pair validity | Automatic coverage | Correct | Cost (USD) | Median latency |", "|---|---:|---:|---:|---:|---:|",
    ]
    for name in ("nano_none", "mini_none", "nano_medium", "mini_medium"):
        row = by_name[name]
        lines.append(
            f"| {name} | {row['pair_validity']:.2%} | {row['automatic']['coverage']:.2%} | "
            f"{row['automatic']['correct']}/{row['automatic']['answered']} | "
            f"${row['usage']['accounted_cost_usd']:.6f} | {row['usage']['median_latency_ms']} ms |"
        )
    lines += [
        "", "## Frozen decisions", "",
        "- `mini_medium` là `primary_semantic_candidate`.",
        "- `nano_medium` là `cost_sensitive_comparator`.",
        "- Prompt, schema, hai validator và six-vote rules không được chỉnh tiếp dựa trên sáu scenes này.",
        "- Hai incident được giữ nguyên: Mini-medium v1 gửi tham số không tương thích trước inference; Nano-medium scorer v1 gặp lỗi wiring offline. Cả hai đều không bị xóa hay che giấu.",
        f"- Tổng chi phí đã ghi nhận của bốn cells: ${manifest['totals']['accounted_cost_usd']:.6f}.",
        "", "Không có API call, BOSS fit, cohort generation hoặc holdout access trong checkpoint này.", "",
    ]
    return "\n".join(lines).encode("utf-8")


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_freeze_authorized":
        raise RuntimeError("pilot checkpoint is not authorized")
    matrix: list[dict[str, Any]] = []
    dependencies: list[dict[str, Any]] = []
    for name in ("nano_none", "mini_none", "nano_medium", "mini_medium"):
        summary, items = matrix_row(name, cfg["matrix"][name], cfg)
        matrix.append(summary)
        dependencies.extend(items)
    contract_paths = [cfg["scope"]["exact_input_manifest"], *cfg["frozen_contract"].values()]
    contract_files = [value for value in contract_paths if isinstance(value, str) and (ROOT / value).is_file()]
    dependencies.extend(artifact(path) for path in contract_files)
    dependencies.extend(artifact(path) for path in cfg["incidents"])
    dependencies.append(artifact(SCRIPT.relative_to(ROOT).as_posix()))
    if len({row["path"] for row in dependencies}) != len(dependencies):
        unique = {row["path"]: row for row in dependencies}
        dependencies = [unique[key] for key in sorted(unique)]
    else:
        dependencies.sort(key=lambda row: row["path"])
    input_hashes = {
        load_json(cfg["matrix"][name]["audit"])["hashes"]["input_manifest"]
        for name in cfg["matrix"]
    }
    if len(input_hashes) != 1 or next(iter(input_hashes)) != digest(ROOT / cfg["scope"]["exact_input_manifest"]):
        raise RuntimeError("matrix cells did not use one byte-identical input manifest")
    totals = {
        "logical_calls": sum(row["logical_calls"] for row in matrix),
        "provider_attempts": sum(row["provider_attempts"] for row in matrix),
        "input_tokens": sum(row["usage"]["input_tokens"] for row in matrix),
        "output_tokens": sum(row["usage"]["output_tokens"] for row in matrix),
        "reasoning_tokens": sum(row["usage"]["reasoning_tokens"] for row in matrix),
        "accounted_cost_usd": sum(row["usage"]["accounted_cost_usd"] for row in matrix),
    }
    manifest = {
        "schema_version": "fourgraph.p1_v3_semantic_matrix_pilot_checkpoint.v1",
        "task": cfg["task"],
        "status": "FROZEN_COMPLETE",
        "matrix": matrix,
        "totals": totals,
        "frozen_roles": cfg["frozen_roles"],
        "frozen_contract": cfg["frozen_contract"],
        "incidents": [artifact(path) for path in cfg["incidents"]],
        "dependencies": dependencies,
        "checks": {
            "byte_identical_inputs_across_four_cells": True,
            "prompt_schema_validators_and_six_vote_rules_pinned": True,
            "all_usage_latency_and_cost_preserved": True,
            "all_registered_incidents_preserved": True,
            "mini_medium_is_primary_semantic_candidate": True,
            "nano_medium_is_cost_sensitive_comparator": True,
            "no_further_prompt_tuning_on_six_pilot_scenes": True,
            "development_diagnostic_only": True,
        },
        "evidence_boundary": cfg["execution_boundary"],
        "config_sha256": digest(CONFIG),
        "input_manifest_sha256": next(iter(input_hashes)),
    }
    freeze_body = line(manifest)
    audit = {
        "schema_version": "fourgraph.p1_v3_semantic_matrix_pilot_checkpoint_audit.v1",
        "task": cfg["task"],
        "status": "PASS_BYTE_EXACT_FREEZE",
        "freeze_manifest_sha256": hashlib.sha256(freeze_body).hexdigest().upper(),
        "matrix_cells": 4,
        "frozen_dependencies": len(dependencies),
        "api_calls": 0,
        "new_boss_or_bootstrap_fits": 0,
        "holdout_accessed": False,
        "next_action": cfg["execution_boundary"]["next_action"],
    }
    return {
        ROOT / cfg["outputs"]["freeze_manifest"]: freeze_body,
        ROOT / cfg["outputs"]["audit"]: line(audit),
        ROOT / cfg["outputs"]["report"]: report(manifest),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("semantic matrix pilot checkpoint reproduces byte-for-byte; API calls=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
        print(json.dumps(json.loads(audit_path.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
