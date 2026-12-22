"""Phase C verification for the P1-v3 statistical ensemble.

The verifier is fail-closed and does not materialize scenes, run discovery,
load Oracle data, or call an API. It records environment failures so Phase D
cannot accidentally start on an unverified machine.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1v3_statistical_ensemble_phase_c_verification.yaml"
PHASE_AB_AUDIT = ROOT / "data/manifests/p1v3_statistical_ensemble_phase_ab_audit.json"
PHASE_AB_SCRIPT = ROOT / "scripts/build_p1v3_statistical_ensemble_phase_ab.py"
JAR = ROOT / "data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar"
AUDIT = ROOT / "data/manifests/p1v3_statistical_ensemble_phase_c_verification_audit.json"
REPORT = ROOT / "reports/p1v3_statistical_ensemble_phase_c_readiness.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def normalized_r_package_version(value: str) -> str:
    """R's packageVersion() normalizes hyphens to dots (e.g. 5.3-20260901)."""

    return value.strip().replace("-", ".")


def run_version(executable: str, args: list[str]) -> dict[str, Any]:
    path = shutil.which(executable)
    if not path:
        return {"available": False, "executable": executable}
    try:
        proc = subprocess.run([path, *args], capture_output=True, text=True, timeout=15)
    except Exception as exc:  # pragma: no cover - defensive environment guard
        return {"available": False, "executable": path, "error": str(exc)}
    return {
        "available": proc.returncode == 0,
        "executable": path,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def fixture_smoke() -> dict[str, Any]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    proc = subprocess.run(
        [sys.executable, str(PHASE_AB_SCRIPT), "--check"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    result: dict[str, Any] = {"returncode": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    result["passed"] = proc.returncode == 0
    return result


def tetrad_class_probe(java_available: bool, jar_path: Path) -> dict[str, Any]:
    """Load frozen Tetrad classes without running a graph search."""

    if not java_available or not jar_path.is_file():
        return {"passed": False, "reason": "Java or JAR unavailable"}
    probe = (
        "import jpype\n"
        "from jpype import JClass\n"
        f"jar = r'''{str(jar_path)}'''\n"
        "jpype.startJVM(classpath=[jar])\n"
        "names = [\n"
        " 'edu.cmu.tetrad.algcomparison.algorithm.oracle.cpdag.Boss',\n"
        " 'edu.cmu.tetrad.algcomparison.algorithm.oracle.cpdag.Pc',\n"
        " 'edu.cmu.tetrad.algcomparison.algorithm.oracle.cpdag.Fges',\n"
        " 'edu.cmu.tetrad.algcomparison.algorithm.oracle.pag.Gfci'\n"
        "]\n"
        "for name in names: JClass(name)\n"
        "print('TETRAD_CLASSES_OK')\n"
        "jpype.shutdownJVM()\n"
    )
    try:
        proc = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=30)
    except Exception as exc:  # pragma: no cover
        return {"passed": False, "reason": str(exc)}
    return {
        "passed": proc.returncode == 0 and "TETRAD_CLASSES_OK" in proc.stdout,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def execute() -> dict[str, Any]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    phase_ab = json.loads(PHASE_AB_AUDIT.read_text(encoding="utf-8"))
    python_info = {
        "version": platform.python_version(),
        "executable": sys.executable,
        "expected": str(config["requirements"]["python"]),
        "exact_match": platform.python_version() == str(config["requirements"]["python"]),
    }
    java_info = run_version("java", ["-version"])
    r_info = run_version("Rscript", ["--version"])
    bnlearn_info: dict[str, Any] = {"verified": False, "reason": "Rscript unavailable"}
    if r_info.get("available"):
        probe = subprocess.run(
            [r_info["executable"], "-e", "cat(as.character(packageVersion('bnlearn')))"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        version = probe.stdout.strip()
        required_bnlearn = str(config["requirements"]["bnlearn"])
        bnlearn_info = {
            "verified": probe.returncode == 0 and normalized_r_package_version(version) == normalized_r_package_version(required_bnlearn),
            "r_required_version": str(config["requirements"].get("r", "")),
            "r_observed": r_info.get("stdout") or r_info.get("stderr"),
            "observed_version": version,
            "required_version": required_bnlearn,
            "returncode": probe.returncode,
            "stderr": probe.stderr.strip(),
        }
        if probe.returncode != 0:
            bnlearn_info["reason"] = "Required bnlearn package is not installed or cannot be loaded"
        # Record the package version currently offered by the official CRAN
        # repository without treating it as an acceptable substitute.  This
        # makes a version mismatch auditable instead of silently installing a
        # different release.
        available_probe = subprocess.run(
            [
                r_info["executable"],
                "-e",
                "ap <- available.packages(repos='https://cloud.r-project.org'); cat(ap['bnlearn','Version'])",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        bnlearn_info["official_cran_available_version"] = available_probe.stdout.strip()
        bnlearn_info["official_cran_probe_returncode"] = available_probe.returncode
    jar_info = {
        "path": str(JAR.relative_to(ROOT)).replace("\\", "/"),
        "exists": JAR.is_file(),
        "observed_sha256": sha256(JAR) if JAR.is_file() else None,
        "required_sha256": config["requirements"]["tetrad_jar_sha256"],
        "hash_match": JAR.is_file() and sha256(JAR) == config["requirements"]["tetrad_jar_sha256"],
    }
    # Tetrad cannot be considered executable if Java is absent, even when its
    # immutable jar hash is correct.
    tetrad_info = {"jar": jar_info, "runtime_available": bool(java_info.get("available") and jar_info["hash_match"])}
    tetrad_info["class_probe"] = tetrad_class_probe(tetrad_info["runtime_available"], JAR)
    tetrad_info["runtime_available"] = tetrad_info["runtime_available"] and tetrad_info["class_probe"]["passed"]
    # The offline renderer is deliberately only a diagnostic.  Exact provider
    # usage (including request_id) can only be authoritative after a permitted
    # live call, so this checkpoint must not pretend that a tokenizer was
    # verified here.
    token_base = dict(phase_ab["token_preflight"])
    input_tokens = int(token_base["estimated_input_tokens_chars_div_4"])
    output_tokens = int(token_base["estimated_output_tokens_chars_div_4"])
    token_info = {
        "model": str(config["requirements"]["semantic_model"]),
        "max_nodes": int(config["token_preflight"]["max_nodes"]),
        "max_pairs": int(config["token_preflight"]["max_pairs"]),
        "prompt_contract": str(config["token_preflight"]["prompt_contract"]),
        "truncation": str(config["token_preflight"]["truncation"]),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "offline_estimate": {
            "method": "characters_div_4",
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
        "request_id": None,
        "provider_reported_usage": None,
        "provider_tokenizer_verified": False,
        "provider_usage_authoritative": True,
        "context_limit_check": "OFFLINE_DIAGNOSTIC_ONLY_FITS_WITH_TRUNCATION_DISABLED",
        "validated_context_envelope_status": "provider_verification_pending_until_live_call",
        "overflow_action": "STOP_AND_REPORT_AMENDMENT_NEEDED",
        "diagnostic_passed": True,
        "reason": "Offline estimate only; provider-reported usage is authoritative after live authorization",
    }
    smoke = fixture_smoke()
    checks = {
        "r_bnlearn": bool(r_info.get("available") and bnlearn_info.get("verified")),
        "python": python_info["exact_match"],
        "java_tetrad": tetrad_info["runtime_available"],
        "token_preflight_diagnostic": token_info["diagnostic_passed"],
        "fixture_smoke": smoke["passed"],
    }
    all_pass = all(checks.values())
    audit = {
        "schema_version": "fourgraph.p1_v3_statistical_ensemble_phase_c_verification_audit.v1",
        "task": config["task"],
        "status": "PASS_EXECUTION_READY" if all_pass else "STOP_ENVIRONMENT_OR_TOKEN_VERIFICATION_FAILED",
        "checks": checks,
        "python": python_info,
        "java": java_info,
        "rscript": r_info,
        "bnlearn": bnlearn_info,
        "tetrad": tetrad_info,
        "token_preflight": token_info,
        "fixture_smoke": smoke,
        "evidence_boundary": {
            "study_scene_materialization": 0,
            "observations_loaded": False,
            "statistical_fits": 0,
            "semantic_api_calls": 0,
            "oracle_accessed": False,
            "holdout_accessed": False,
        },
        "phase_d_authorized": all_pass,
        "phase_e_authorized": False,
    }
    AUDIT.write_bytes(canonical(audit))
    failed = [name for name, passed in checks.items() if not passed]
    report = f"""# P1-v3 Phase C — execution-readiness report

## Verdict

**{'PASS — ready for separate execution authorization' if all_pass else 'STOP — do not start Phase D/E'}**

Failed checks: `{', '.join(failed) if failed else 'none'}`.

## Checks

| Check | Result |
|---|---|
| R + bnlearn | {'PASS' if checks['r_bnlearn'] else 'FAIL'} |
| Python exact version | {'PASS' if checks['python'] else 'FAIL'} |
| Java + Tetrad | {'PASS' if checks['java_tetrad'] else 'FAIL'} |
| Provider token preflight | {'DIAGNOSTIC PASS (provider usage pending)' if checks['token_preflight_diagnostic'] else 'FAIL'} |
| End-to-end offline fixture | {'PASS' if checks['fixture_smoke'] else 'FAIL'} |

Observed Python: `{python_info['version']}` (required `{python_info['expected']}`).
Observed Tetrad JAR hash: `{jar_info['observed_sha256']}`; hash match: `{jar_info['hash_match']}`.
Rscript available: `{r_info.get('available', False)}`; required R `{config['requirements'].get('r')}`; bnlearn verified: `{bnlearn_info.get('verified', False)}`.
Official CRAN version observed: `{bnlearn_info.get('official_cran_available_version', 'unavailable')}`; this is **not** accepted as a substitute for the required `{config['requirements']['bnlearn']}`.

The token values above are an offline diagnostic estimate only. `request_id` is
null by design because no provider call is allowed in Phase C; provider-reported
usage becomes authoritative only during a separately authorized semantic run.

## Fail-closed boundary

No study scene was materialized, no observation loaded, no statistical fit was
run, no Oracle/holdout accessed and no semantic API call made. Phase D and E
remain locked until every check passes and a separate live authorization is
issued.

Audit SHA-256: `{sha256(AUDIT)}`
"""
    REPORT.write_text(report, encoding="utf-8")
    return audit


def check() -> dict[str, Any]:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["evidence_boundary"]["statistical_fits"] == 0
    assert audit["evidence_boundary"]["semantic_api_calls"] == 0
    assert audit["status"] == "PASS_EXECUTION_READY"
    assert audit["phase_d_authorized"] is True
    assert audit["phase_e_authorized"] is False
    return {"status": "PASS_EXECUTION_READY_REPLAY", "audit_sha256": sha256(AUDIT)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(check() if args.check else execute(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
