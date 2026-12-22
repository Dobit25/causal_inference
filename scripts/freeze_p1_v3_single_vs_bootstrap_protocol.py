"""Freeze the offline P1-v3 Single-BOSS versus Bootstrap-BOSS protocol.

This script is intentionally metadata-only.  It must not load observations,
materialize cohorts, fit BOSS, run bootstrap repetitions, or call an API.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs/p1_v3_single_vs_bootstrap_comparison.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def dependency(path: str) -> dict[str, Any]:
    target = ROOT / path
    require(target.is_file(), f"Missing frozen dependency: {path}")
    return {"path": path, "sha256": sha256(target), "bytes": target.stat().st_size}


def validate_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    require(
        protocol["schema_version"]
        == "fourgraph.p1_v3_single_vs_bootstrap_comparison_protocol.v1",
        "Unexpected protocol schema version",
    )
    require(protocol["status"] == "design_frozen_execution_forbidden", "Protocol is not frozen")

    cohorts = protocol["cohorts"]
    cohort_counts = {
        "method_development": cohorts["method_development"]["scenes"],
        "semantic_calibration": cohorts["semantic_calibration"]["scenes"],
        "threshold_validation": cohorts["threshold_validation"]["scenes"],
        "existing_final_holdout": cohorts["existing_final_holdout"]["scenes"],
    }
    require(cohort_counts == {
        "method_development": 40,
        "semantic_calibration": 400,
        "threshold_validation": 400,
        "existing_final_holdout": 80,
    }, f"Unexpected cohort sizes: {cohort_counts}")
    require(cohorts["existing_final_holdout"]["status"] == "sealed", "Final holdout is not sealed")
    require(cohorts["exact_ids_materialized"] is False, "Cohort IDs must not exist at protocol freeze")
    require(cohorts["generation_authorized"] is False, "Cohort generation is not authorized")

    bootstrap = protocol["bootstrap_boss"]
    require(bootstrap["repetitions"] == 200, "Bootstrap repetitions must equal 200")
    require(bootstrap["sample_n"] == 2000, "Each bootstrap resample must contain N=2000 rows")
    adj = bootstrap["threshold_grid"]["adjacency_stability"]
    direction = bootstrap["threshold_grid"]["direction_stability"]
    require(len(adj) * len(direction) == 15, "Threshold grid must contain exactly 15 candidates")
    require(bootstrap["threshold_grid"]["candidates"] == 15, "Recorded threshold count is inconsistent")
    require(
        bootstrap["parent_construction"]["invalid_parent"] == "candidate_fail_no_repair",
        "Invalid parent graphs must fail without repair",
    )

    semantic = protocol["semantic_method"]
    require(semantic["model_snapshot"] == "gpt-5.4-nano-2026-03-17", "Model snapshot changed")
    require(semantic["input"] == "full_public_story", "Semantic input must be the full public story")
    require(semantic["retrieval"] == "none", "Retrieval is forbidden in this comparison")
    require(semantic["calls_per_scene"] == 18, "Expected three stories times six prompts")
    require(len(semantic["prompt_variants"]) == 6, "Exactly six balanced prompts are required")
    require(
        semantic["validation"]["invalid_pair_does_not_invalidate_other_pairs"] is True,
        "Pair-level invalidity isolation must remain enabled",
    )
    cache = protocol["common_semantic_cache"]
    require(cache["required"] is True, "Common B/C semantic cache is required")
    require(cache["independent_B_C_provider_calls"] == "forbidden", "B and C must not get independent calls")

    risk = protocol["risk_control"]
    require(
        risk["certified_auto"]["orientation_precision_lower_confidence_bound_minimum"] == 0.95,
        "Certified-auto precision lower bound changed",
    )
    require(
        risk["certified_auto"]["common_universe_coverage_lower_confidence_bound_minimum"] == 0.20,
        "Certified-auto common-universe coverage lower bound changed",
    )
    require(risk["review_required"]["point_orientation_precision_minimum"] == 0.90, "Review tier changed")
    require(risk["sensitivity_only"]["point_orientation_precision_minimum"] == 0.85, "Sensitivity tier changed")

    resources = protocol["resource_plan"]
    require(resources["bootstrap_boss_fits"]["single_boss_shared_A1_B"] == 840, "Single-BOSS fit count changed")
    require(resources["bootstrap_boss_fits"]["bootstrap_boss_C"] == 840 * 200, "Bootstrap fit count inconsistent")
    calls = resources["semantic_logical_calls"]
    require(calls["B_C_shared"] == 840 * 18, "B/C shared call count inconsistent")
    require(calls["A1_development_and_validation"] == (40 + 400) * 3, "A1 call count inconsistent")
    require(calls["nonedge_diagnostic"] == (20 + 40 + 40) * 18, "Diagnostic call count inconsistent")
    require(
        calls["maximum_total"]
        == calls["B_C_shared"] + calls["A1_development_and_validation"] + calls["nonedge_diagnostic"],
        "Maximum logical call count is not the component sum",
    )

    boundary = protocol["evidence_boundary"]
    require(boundary == {
        "bootstrap_boss_executions": 0,
        "single_boss_executions": 0,
        "cohorts_generated": 0,
        "semantic_api_calls": 0,
        "observations_loaded": False,
        "historical_results_modified": False,
        "existing_final_holdout_accessed": False,
    }, f"Evidence boundary is not purely offline: {boundary}")
    auth = protocol["authorization_after_freeze"]
    require(auth["offline_implementation_authorized"] is True, "Next offline stage must be authorized")
    for field in (
        "cohort_generation_authorized",
        "boss_execution_authorized",
        "bootstrap_execution_authorized",
        "semantic_api_calls_authorized",
        "final_holdout_access_authorized",
    ):
        require(auth[field] is False, f"Forbidden authorization enabled: {field}")

    historical_path = ROOT / protocol["branches"]["A0_historical"]["source"]
    historical = json.loads(historical_path.read_text(encoding="utf-8"))
    best = historical["best_candidate_by_precision_then_coverage"]
    recorded = protocol["branches"]["A0_historical"]["recorded"]
    correspondence = {
        "scenes": historical["counts"]["validation_scenes"],
        "orientation_correct": best["orientation_correct"],
        "answered_edges": best["answered_edges"],
        "orientation_precision": best["orientation_precision"],
        "orientation_coverage": best["orientation_coverage"],
        "abstention_rate": best["abstention_rate"],
        "direct_semantic_correct": best["direct_semantic_correct"],
        "direct_semantic_answered": best["direct_semantic_answered"],
        "closure_correct": best["closure_correct"],
        "closure_answered": best["closure_answered"],
        "oriented_false_adjacencies": best["oriented_false_adjacencies"],
        "graph_validity": best["graph_validity"],
        "tau_semantic": best["tau_semantic"],
        "tau_global": best["tau_global"],
    }
    require(recorded == correspondence, "A0 historical values do not match the immutable source audit")

    return {
        "cohort_counts": cohort_counts,
        "bootstrap_threshold_candidates": len(adj) * len(direction),
        "resource_counts": {
            "single_boss_fits": resources["bootstrap_boss_fits"]["single_boss_shared_A1_B"],
            "bootstrap_boss_fits": resources["bootstrap_boss_fits"]["bootstrap_boss_C"],
            "semantic_logical_calls_maximum": calls["maximum_total"],
        },
        "historical_values_verified": True,
        "forbidden_live_authorizations": 5,
    }


def build_report(protocol: dict[str, Any], checks: dict[str, Any], protocol_hash: str) -> str:
    a0 = protocol["branches"]["A0_historical"]["recorded"]
    return f"""# P1-v3 — Frozen protocol: Single-BOSS versus Bootstrap-BOSS

## Trạng thái

Protocol đã được đóng băng hoàn toàn offline. Không cohort nào được sinh, không dữ liệu quan sát nào được tải, không BOSS/Bootstrap-BOSS nào được chạy và không API semantic nào được gọi trong checkpoint này.

- Protocol SHA-256: `{protocol_hash}`
- Final holdout cũ: **80 scene, tiếp tục sealed**
- Bước kế tiếp được phép: **offline implementation và synthetic conformance**

## Câu hỏi và bốn nhánh

Câu hỏi chính là Bootstrap-BOSS có tạo statistical parent tốt hơn Single-BOSS và nhờ đó cải thiện Hybrid hay không, khi cả hai dùng đúng cùng một semantic pipeline.

- **A0 — historical H2:** mốc mô tả, không dùng để quy nguyên nhân. Kết quả đã ghi nhận là {a0['orientation_correct']}/{a0['answered_edges']} = {a0['orientation_precision'] * 100:.2f}% precision, coverage {a0['orientation_coverage'] * 100:.2f}%.
- **A1 — reproduced H2:** chạy lại old semantic H2 trên cohort mới, Single-BOSS cố định; so A1–B để cô lập ảnh hưởng của semantic pipeline.
- **B — Single-BOSS + new semantic:** nhánh control chính.
- **C — Bootstrap-BOSS + new semantic:** nhánh treatment chính. So B–C để cô lập ảnh hưởng của statistical parent.

## Thiết kế đã khóa

- Cohort độc lập theo scene: development 40, calibration 400, validation 400; holdout cũ 80 chưa mở.
- Bootstrap-BOSS: 200 resamples/scene, mỗi resample N=2000 có hoàn lại; lưới 5 adjacency thresholds × 3 direction thresholds = {checks['bootstrap_threshold_candidates']} candidates.
- Model semantic: `gpt-5.4-nano-2026-03-17`; full story; sáu prompt cân bằng; 18 whole-scene calls/scene.
- Chỉ hỏi union các cạnh undirected mà B hoặc một Bootstrap candidate có thể dùng. Response được cache một lần và tái sử dụng cho B/C.
- Pair invalid chỉ loại pair đó, không làm mất các pair hợp lệ khác trong cùng response.
- Non-edge diagnostic là nhánh riêng để đo hallucination; không sửa graph và không tham gia chọn threshold.

## Risk tiers

- **Certified-auto:** lower confidence bound của orientation precision ≥95%, lower bound của common-universe coverage ≥20%, graph validity 100% và đủ answered edges.
- **Review-required:** point precision ≥90%; chỉ đưa suggestion, chưa tự sửa graph.
- **Sensitivity-only:** point precision ≥85%; chỉ báo mô tả.

Không có certified candidate thì dừng trước final holdout; không hạ gate sau khi đã xem validation.

## Resource ceiling đã đăng ký

- Single-BOSS fits dùng chung A1/B: {checks['resource_counts']['single_boss_fits']:,}
- Bootstrap-BOSS fits của C: {checks['resource_counts']['bootstrap_boss_fits']:,}
- Semantic logical calls tối đa: {checks['resource_counts']['semantic_logical_calls_maximum']:,}

Đây là ceiling thiết kế, **không phải tài nguyên đã tiêu thụ**. Mỗi live phase sau này cần authorization riêng, cost projection trước chạy và usage report sau chạy.

## Evidence boundary tại freeze

`0 API calls · 0 Single-BOSS fits · 0 Bootstrap-BOSS fits · 0 cohorts generated · 0 observations loaded · holdout not accessed`
"""


def generate(config_path: Path) -> tuple[dict[str, Any], str, dict[str, Any]]:
    protocol = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    checks = validate_protocol(protocol)
    schema_path = ROOT / protocol["artifacts"]["schema"]
    require(schema_path.is_file(), "Protocol JSON schema is missing")

    dependency_paths = [
        "configs/p1_evidence_selective_v1.yaml",
        "data/manifests/p1_evidence_selective_protocol_freeze.json",
        "data/manifests/p1_v3_cohort_design.json",
        "data/manifests/p1_v3_prospective_power.json",
        "data/manifests/t21_v3d_validation_audit.json",
        "prompts/p1_semantic_empirical_reliability_v3.md",
        "schemas/semantic_whole_graph_response_v3.schema.json",
        "src/fourgraph/bootstrap_boss.py",
        "src/fourgraph/bootstrap_boss_reference.py",
        "data/manifests/p1_v3_bootstrap_boss_conformance_audit.json",
        "data/manifests/p1_v3_pilot_v4_paired_comparison_audit.json",
    ]
    dependencies = [dependency(path) for path in dependency_paths]
    manifest = {
        "schema_version": "fourgraph.p1_v3_single_vs_bootstrap_protocol_freeze.v1",
        "task": protocol["task"],
        "status": "FROZEN_OFFLINE",
        "protocol": dependency(relative(config_path)),
        "protocol_schema": dependency(relative(schema_path)),
        "dependencies": dependencies,
        "verified_invariants": checks,
        "frozen_decisions": {
            "branches": ["A0_historical", "A1_reproduced_h2", "B_single_boss_new_semantic", "C_bootstrap_boss_new_semantic"],
            "primary_comparison": "B_vs_C",
            "semantic_model": protocol["semantic_method"]["model_snapshot"],
            "semantic_call_granularity": "whole_scene_story_prompt",
            "primary_statistical_method": "bootstrap_boss",
            "scd_ensemble": "deferred",
            "risk_tiers": ["certified_auto", "review_required", "sensitivity_only"],
        },
        "evidence_boundary": protocol["evidence_boundary"],
        "authorization_after_freeze": protocol["authorization_after_freeze"],
        "verdict": {
            "protocol_frozen": True,
            "offline_only": True,
            "boss_execution_authorized": False,
            "cohort_generation_authorized": False,
            "semantic_api_calls_authorized": False,
            "final_holdout_access_authorized": False,
        },
    }
    report = build_report(protocol, checks, manifest["protocol"]["sha256"])
    manifest_bytes = canonical_bytes(manifest)
    report_bytes = report.encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_single_vs_bootstrap_protocol_audit.v1",
        "task": protocol["task"],
        "status": "PASS_OFFLINE",
        "checks": checks,
        "dependencies_verified": len(dependencies),
        "outputs": [
            {
                "path": protocol["artifacts"]["freeze_manifest"],
                "sha256": hashlib.sha256(manifest_bytes).hexdigest().upper(),
                "bytes": len(manifest_bytes),
            },
            {
                "path": protocol["artifacts"]["report"],
                "sha256": hashlib.sha256(report_bytes).hexdigest().upper(),
                "bytes": len(report_bytes),
            },
        ],
        "implementation": dependency(relative(Path(__file__))),
        "evidence_boundary": protocol["evidence_boundary"],
        "verdict": manifest["verdict"],
    }
    return manifest, report, audit


def write_or_check(path: Path, content: bytes, check: bool) -> None:
    if check:
        require(path.is_file(), f"Missing frozen output: {relative(path)}")
        require(path.read_bytes() == content, f"Frozen output is not byte-for-byte reproducible: {relative(path)}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    protocol = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    manifest, report, audit = generate(config_path)
    write_or_check(ROOT / protocol["artifacts"]["freeze_manifest"], canonical_bytes(manifest), args.check)
    write_or_check(ROOT / protocol["artifacts"]["report"], report.encode("utf-8"), args.check)
    write_or_check(ROOT / protocol["artifacts"]["audit"], canonical_bytes(audit), args.check)
    print(json.dumps({
        "status": audit["status"],
        "check": args.check,
        "evidence_boundary": audit["evidence_boundary"],
        "next_action": manifest["authorization_after_freeze"]["next_action"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
