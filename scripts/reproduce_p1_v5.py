"""Unified 3-Level Reproducibility Runner for P1V5 v5.6 (Clean Branch).

Levels:
  --level 1 : Offline Verification & Replay (0 USD, Python-only).
              Verifies OSF SHA-256 manifests, runs the P1V5 pytest suite, replays
              one-shot confirmatory Gate 2 scoring from frozen caches (asserting
              bit-exact SHA-256 match), and runs offline Tier 1 / Tier 2(b) dry-runs.
  --level 2 : Offline Statistical & Corpus Re-run (0 USD; requires pinned Tetrad JAR,
              R 4.4.3 / bnlearn 5.3-20260901, and local Ollama qwen2.5:7b).
              Checks prerequisites and prints (or optionally executes into an isolated
              --out-root directory) the zero-API statistical and corpus pipeline.
  --level 3 : Full Live API Re-run (requires user-supplied keys in `.env`).
              Runs offline dry-runs, verifies key presence without printing secrets,
              and prints gated live commands writing into an isolated --out-root.
              Never touches SEALED_POSTPUB (`P1V5_POSTPUB_SEALED_SEED_20261209`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

FROZEN_TEST_CACHE_SHA256 = {
    "data/manifests/p1_v5_tier1_test/tier1_primary_openai_calls.jsonl": (
        "d8401417a29132a610b598be552d2b49f236427c7207573fede157aaac410b4a"
    ),
    "data/manifests/p1_v5_tier1_test/tier1_skeleton_oracle_openai_calls.jsonl": (
        "fab76788579fd4f47b678ea29214ed204fedff6d34ea7c1146e8db06f0a7e3a9"
    ),
    "data/manifests/p1_v5_tier2b_test/tier2b_openrouter_calls.jsonl": (
        "787c907929b5ba368d9684dcb764a59317e32c31eb7957f0acd4bfdcb6410ee5"
    ),
}

TETRAD_JAR_REL = "data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar"
TETRAD_JAR_SHA256 = "5a3ba56adece35da8a209b39db8b8bf29d4037fb79ed56c4b63f8d3b4c1a7051"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _base_env() -> dict[str, str]:
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(SRC) + (os.pathsep + existing if existing else "")
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    return env


def _verify_sha256_manifest(manifest_rel: str) -> tuple[int, list[str]]:
    manifest_path = ROOT / manifest_rel
    if not manifest_path.is_file():
        return 0, [f"MISSING_MANIFEST:{manifest_rel}"]
    errors: list[str] = []
    checked = 0
    for raw in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            errors.append(f"MALFORMED_LINE:{manifest_rel}:{line}")
            continue
        expected, rel = parts[0].lower(), parts[1].strip()
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"MISSING_FILE:{rel}")
            continue
        actual = sha256_file(target).lower()
        if actual != expected:
            errors.append(f"HASH_MISMATCH:{rel}:{actual}!={expected}")
        checked += 1
    return checked, errors


def _verify_v5_6_review_package(*, require_raw: bool) -> dict[str, Any]:
    pkg_path = ROOT / "data/manifests/p1_v5_6_review_package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for rel, expected in pkg["files"].items():
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"MISSING_FILE:{rel}")
            continue
        raw = target.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            errors.append(f"HASH_MISMATCH:{rel}")
        if rel in pkg["strict_text"]:
            if b"\r" in raw or raw.startswith(b"\xef\xbb\xbf") or not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
                errors.append(f"NONCANONICAL_TEXT:{rel}")
    if errors:
        raise RuntimeError(f"v5.6 review package check failed: {errors}")

    # Check tracked pins in verify_p1_v5_preregistration_hashes.py
    sys.path.insert(0, str(ROOT / "scripts"))
    import verify_p1_v5_preregistration_hashes as vph  # type: ignore

    tracked_checked = 0
    for rel, expected in vph.PINNED_SHA256.items():
        if rel.startswith("data/raw/"):
            continue
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"MISSING_PINNED_FILE:{rel}")
            continue
        actual = sha256_file(target).upper()
        if actual != expected.upper():
            errors.append(f"PINNED_HASH_MISMATCH:{rel}:{actual}!={expected}")
        tracked_checked += 1

    # Check v5.1 byte canonicality (read-only bit is enforced when running full verifier)
    v5_1 = ROOT / vph.V5_1_REL_PATH
    v5_1_bytes = v5_1.read_bytes()
    if b"\r" in v5_1_bytes or not v5_1_bytes.endswith(b"\n") or v5_1_bytes.endswith(b"\n\n"):
        errors.append(f"NONCANONICAL_V5_1:{vph.V5_1_REL_PATH}")
    if errors:
        raise RuntimeError(f"Tracked preregistration pin check failed: {errors}")

    # Optional full strict check via untouched scripts/verify_p1_v5_6_package.py when data/raw/ exists
    jar_present = (ROOT / TETRAD_JAR_REL).is_file()
    ca_manifest = ROOT / "data/manifests/p1_v4_causalarena_tranche50_exact_inputs.jsonl"
    ca_present = ca_manifest.is_file() and all(
        (ROOT / json.loads(line)["local_source_path"]).is_file()
        for line in ca_manifest.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )

    full_verifier_status = "SKIPPED_NO_LOCAL_DATA_RAW"
    if jar_present and ca_present:
        # Git checkouts on Windows reset the read-only attribute; restore it only for strict verifier check
        prev_mode = v5_1.stat().st_mode
        if bool(prev_mode & stat.S_IWRITE):
            os.chmod(v5_1, prev_mode & ~stat.S_IWRITE)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts/verify_p1_v5_6_package.py")],
            cwd=str(ROOT),
            env=_base_env(),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0 or "PASS_REVIEW_PACKAGE" not in proc.stdout:
            raise RuntimeError(f"verify_p1_v5_6_package.py FAILED:\n{proc.stdout}\n{proc.stderr}")
        full_verifier_status = proc.stdout.strip()
    elif require_raw:
        raise RuntimeError(
            f"--require-raw specified, but local data/raw/ binaries are missing "
            f"(tetrad_jar={jar_present}, causalarena_50_npz={ca_present})."
        )

    return {
        "review_package_files_verified": len(pkg["files"]),
        "tracked_legacy_pins_verified": tracked_checked,
        "full_verify_p1_v5_6_package": full_verifier_status,
    }


def _run_cmd(cmd: list[str], *, label: str) -> subprocess.CompletedProcess[str]:
    print(f"\n>>> [{label}] {' '.join(cmd)}")
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), env=_base_env(), text=True)
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"[{label}] FAILED with exit code {proc.returncode} after {dt:.2f}s")
    print(f"<<< [{label}] PASS ({dt:.2f}s)")
    return proc


def run_level_1(*, require_raw: bool, fast_tests: bool, rebuild_draft: bool) -> int:
    print("=" * 72)
    print("P1V5 v5.6 — LEVEL 1: OFFLINE VERIFICATION & REPLAY (0 USD, NO API)")
    print("=" * 72)

    # 1.1 Pre-DEV OSF #1 v5.6 Review Package + Legacy Pins
    pkg_report = _verify_v5_6_review_package(require_raw=require_raw)
    print(f"[1.1 PASS] Review package: {json.dumps(pkg_report)}")

    # 1.2 Amendment 1 Candidate Manifest (35/35 files)
    n_am1, err_am1 = _verify_sha256_manifest("data/manifests/p1_v5_amendment1_candidate.sha256")
    if err_am1 or n_am1 != 35:
        raise RuntimeError(f"Amendment 1 manifest check failed (checked={n_am1}): {err_am1}")
    print(f"[1.2 PASS] Amendment 1 manifest verified: {n_am1}/35 files exact SHA-256 match.")

    # 1.3 OSF Post-DEV Amendment Freeze (24/24 files, including SEALED_POSTPUB hash)
    n_pd, err_pd = _verify_sha256_manifest("data/manifests/p1_v5_post_dev_amendment_freeze.sha256")
    if err_pd or n_pd != 24:
        raise RuntimeError(f"Post-DEV OSF manifest check failed (checked={n_pd}): {err_pd}")
    print(f"[1.3 PASS] OSF Post-DEV Amendment freeze verified: {n_pd}/24 files exact SHA-256 match.")

    # 1.4 Frozen TEST caches + Gate 2 result SHA-256
    for rel, expected in FROZEN_TEST_CACHE_SHA256.items():
        actual = sha256_file(ROOT / rel)
        if actual != expected:
            raise RuntimeError(f"Frozen TEST cache drift: {rel} ({actual} != {expected})")
    n_res, err_res = _verify_sha256_manifest(
        "data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.sha256"
    )
    if err_res or n_res != 1:
        raise RuntimeError(f"Gate 2 results SHA-256 mismatch: {err_res}")
    print("[1.4 PASS] Frozen TEST caches (Tier 1 + Oracle + Tier 2(b)) & Gate 2 result SHA-256 verified.")

    # 1.5 P1V5 Test Suite
    test_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tests").glob("test_p1_v5_*.py"))
    if fast_tests:
        test_files = [p for p in test_files if not p.endswith("test_p1_v5_successor_equivalence.py")]
        print(f"[1.5 NOTE] --fast enabled: running {len(test_files)} test files (skipping slow 10,000-draw equivalence suite).")
    _run_cmd(
        [sys.executable, "-m", "pytest", "-o", "addopts=", "-q", *test_files],
        label=f"1.5 P1V5 Pytest Suite ({len(test_files)} files)",
    )

    # 1.6 Confirmatory Gate 2 Scoring Replay (assert bit-exact SHA-256 reproduction)
    res_json = ROOT / "data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.json"
    expected_res_sha = sha256_file(res_json)
    _run_cmd(
        [sys.executable, str(ROOT / "scripts/run_p1_v5_confirmatory_test_scoring.py")],
        label="1.6 Gate 2 Confirmatory TEST Scoring Replay",
    )
    replayed_res_sha = sha256_file(res_json)
    if replayed_res_sha != expected_res_sha:
        raise RuntimeError(
            f"Gate 2 replay SHA-256 drift: replayed={replayed_res_sha} != expected={expected_res_sha}"
        )
    print(f"[1.6 PASS] Bit-exact Gate 2 replay confirmed (SHA-256={replayed_res_sha}).")

    # 1.7 Offline Dry-Run of Tier 1 and Tier 2(b) TEST Runners (0 API, 0 .env)
    _run_cmd(
        [sys.executable, str(ROOT / "scripts/run_p1_v5_tier1_test.py"), "--dry-run"],
        label="1.7a Tier 1 TEST Runner Dry-Run (0 API)",
    )
    _run_cmd(
        [sys.executable, str(ROOT / "scripts/run_p1_v5_tier2b_test.py"), "--dry-run"],
        label="1.7b Tier 2(b) TEST Runner Dry-Run (0 API)",
    )

    # 1.8 Optional Report Draft Rebuild
    if rebuild_draft:
        _run_cmd(
            [sys.executable, str(ROOT / "scripts/build_p1_v5_tmlr_report_draft_vi.py")],
            label="1.8 Rebuild Vietnamese TMLR Draft HTML + 3 SVGs",
        )

    print("\n" + "=" * 72)
    print("LEVEL 1 COMPLETE: ALL OFFLINE CHECKS, TESTS, AND GATE 2 REPLAY PASSED.")
    print("=" * 72)
    return 0


def run_level_2(*, execute: bool, out_root: Path) -> int:
    print("=" * 72)
    print("P1V5 v5.6 — LEVEL 2: OFFLINE STATISTICAL & CORPUS RE-RUN (0 USD)")
    print("=" * 72)

    jar_path = ROOT / TETRAD_JAR_REL
    jar_ok = jar_path.is_file() and sha256_file(jar_path).lower() == TETRAD_JAR_SHA256
    rscript = shutil.which("Rscript") or (
        r"C:\Program Files\R\R-4.4.3\bin\x64\Rscript.exe"
        if Path(r"C:\Program Files\R\R-4.4.3\bin\x64\Rscript.exe").is_file()
        else None
    )
    print(f"Prerequisite check:")
    print(f"  - Pinned Tetrad JAR ({TETRAD_JAR_REL}): {'OK' if jar_ok else 'MISSING / HASH MISMATCH'}")
    print(f"  - Rscript (R 4.4.3 + bnlearn 5.3-20260901): {rscript or 'NOT FOUND ON PATH'}")
    print(f"  - Local Ollama endpoint (qwen2.5:7b-instruct-q4_K_M): http://127.0.0.1:11434")

    out_root = out_root.resolve()
    cmds = [
        ("2.1 Density sweep (avg_degree=2.5)", [sys.executable, "scripts/run_p1_v5_density_sweep.py"]),
        ("2.2 Stat timing preflight (B=200)", [sys.executable, "scripts/run_p1_v5_step3_2_stat_timing.py"]),
        (
            "2.3 DEV statistical parents (40 scenes, B=200)",
            [sys.executable, "scripts/run_p1_v5_dev_stat_parents.py", "--bootstrap-b", "200", "--out-dir", str(out_root / "dev_stat_parents")],
        ),
        (
            "2.4 TEST statistical parents (80 scenes, B=200)",
            [sys.executable, "scripts/run_p1_v5_test_stat_parents.py", "--bootstrap-b", "200", "--out-dir", str(out_root / "test_stat_parents")],
        ),
        (
            "2.5 Local Ollama paraphrased corpora (DEV + TEST)",
            [sys.executable, "scripts/run_p1_v5_build_corpora.py", "--out-dir", str(out_root / "corpora")],
        ),
        (
            "2.6 Two-human blind audit scorer (150 blocks)",
            [sys.executable, "scripts/score_p1_v5_human_audit_round1.py"],
        ),
    ]

    if not execute:
        print("\nDry-plan mode (pass `--execute --out-root <dir>` to run into an isolated directory):")
        for label, cmd in cmds:
            print(f"  [{label}]\n    {' '.join(cmd)}")
        return 0

    if not jar_ok:
        raise RuntimeError(f"Cannot execute Level 2 without pinned Tetrad JAR at {jar_path}.")
    out_root.mkdir(parents=True, exist_ok=True)
    for label, cmd in cmds:
        _run_cmd(cmd, label=label)
    print("\nLEVEL 2 COMPLETE.")
    return 0


def run_level_3(*, out_root: Path) -> int:
    print("=" * 72)
    print("P1V5 v5.6 — LEVEL 3: LIVE API RE-RUN PREFLIGHT & COMMAND GUIDE")
    print("=" * 72)

    dotenv = ROOT / ".env"
    present_keys: set[str] = set()
    if dotenv.is_file():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                if v.strip():
                    present_keys.add(k.strip())
    for k in ("OPENAI_API_KEY", "OPENROUTER_API_KEY"):
        if os.environ.get(k, "").strip():
            present_keys.add(k)

    print("API key presence (values never printed):")
    print(f"  - OPENAI_API_KEY     : {'SET' if 'OPENAI_API_KEY' in present_keys else 'NOT SET (copy .env.example -> .env)'}")
    print(f"  - OPENROUTER_API_KEY : {'SET' if 'OPENROUTER_API_KEY' in present_keys else 'NOT SET (copy .env.example -> .env)'}")

    # Always validate offline payload construction (0 API calls)
    _run_cmd(
        [sys.executable, str(ROOT / "scripts/run_p1_v5_tier1_test.py"), "--dry-run"],
        label="3.0a Tier 1 Offline Payload Check (0 API)",
    )
    _run_cmd(
        [sys.executable, str(ROOT / "scripts/run_p1_v5_tier2b_test.py"), "--dry-run"],
        label="3.0b Tier 2(b) Offline Payload Check (0 API)",
    )

    out_root = out_root.resolve()
    print("\nTo execute live calls into an ISOLATED directory (never overwriting frozen OSF caches):")
    print(f"  # 1) Step 3.3 DEV Selection (240 OpenAI calls, nominal ~$1.01 USD):")
    print(f"  python scripts/run_p1_v5_step3_3_dev_selection.py --live --out-dir \"{out_root / 'dev_selection'}\"")
    print(f"\n  # 2) Tier 1 TEST (480 OpenAI calls, nominal ~$2.29 USD + rule baseline + LLM-as-prior):")
    print(f"  python scripts/run_p1_v5_tier1_test.py --live --confirm-osf-post-dev-amended --phase all --out-dir \"{out_root / 'tier1_test'}\"")
    print(f"  python scripts/run_p1_v5_tier1_test.py --run-rule-baseline --out-dir \"{out_root / 'tier1_test'}\"")
    print(f"  python scripts/run_p1_v5_tier1_test.py --run-llm-as-prior --out-dir \"{out_root / 'tier1_test'}\"")
    print(f"\n  # 3) Tier 2(b) TEST (160 OpenRouter Google ZDR calls on Haiku-5.5, nominal ~$0.09 USD):")
    print(f"  python scripts/run_p1_v5_tier2b_test.py --live --confirm-osf-post-dev-amended --out-dir \"{out_root / 'tier2b_test'}\"")
    print("\nNOTE: SEALED_POSTPUB (`P1V5_POSTPUB_SEALED_SEED_20261209`) is strictly excluded from live API runs.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="P1V5 v5.6 3-Level Reproducibility Runner.")
    parser.add_argument(
        "--level",
        type=int,
        choices=(1, 2, 3),
        default=1,
        help="1 = Offline verify & replay (0 USD); 2 = Offline stat/corpus; 3 = Live API guide & preflight.",
    )
    parser.add_argument(
        "--require-raw",
        action="store_true",
        help="Level 1: fail if optional local data/raw/ binaries (Tetrad JAR + 50 CausalArena .npz) are absent.",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Level 1: skip slow 10,000-draw test_p1_v5_successor_equivalence.py (~6 min) during quick checks.",
    )
    parser.add_argument(
        "--rebuild-draft",
        action="store_true",
        help="Level 1: also run scripts/build_p1_v5_tmlr_report_draft_vi.py to rebuild SVG figures & HTML.",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Level 2: execute offline statistical/corpus commands into --out-root (default prints plan only).",
    )
    parser.add_argument(
        "--out-root",
        type=Path,
        default=ROOT / "repro_runs",
        help="Isolated output root for Level 2 / Level 3 re-runs (never overwrites frozen OSF manifests).",
    )
    args = parser.parse_args()

    if args.level == 1:
        return run_level_1(
            require_raw=args.require_raw,
            fast_tests=args.fast,
            rebuild_draft=args.rebuild_draft,
        )
    if args.level == 2:
        return run_level_2(execute=args.execute, out_root=args.out_root)
    return run_level_3(out_root=args.out_root)


if __name__ == "__main__":
    raise SystemExit(main())
