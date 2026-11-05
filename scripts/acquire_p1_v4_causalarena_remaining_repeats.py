"""Acquire only the 200 frozen CausalArena obs-only rep001–004 files.

Source acquisition only. No reference graph member is decoded and no discovery
or semantic operation is performed. Existing downloaded files are never replaced.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
IDENTITIES = ROOT / "data/manifests/p1_v4_causalarena_semantic_obs_only_250_identities.jsonl"
RAW = ROOT / "data/raw/benchmark_portfolio/causalarena/obs_only_repeats_001_004"
HASH_MANIFEST = ROOT / "data/manifests/p1_v4_causalarena_remaining_200_source_hashes.jsonl"
REVISION = "130d89da6eaac2b0763fff7495721c4b399b776d"
BASE = f"https://huggingface.co/datasets/LAMDA-Tabular/CausalArena/resolve/{REVISION}/"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def planned() -> list[dict]:
    rows = [json.loads(line) for line in IDENTITIES.read_text(encoding="utf-8").splitlines() if line]
    selected = [row for row in rows if row["repeat"] in (1, 2, 3, 4)]
    if len(rows) != 250 or len(selected) != 200 or len({row["source_relative_path"] for row in selected}) != 200:
        raise ValueError("Frozen 250-identity manifest has invalid repeat cardinality")
    for row in selected:
        path = row["source_relative_path"]
        if row["source_revision"] != REVISION or not path.startswith("scm/semantic/data/semantic_obs_only/"):
            raise ValueError("Unrecognized source revision/path")
        if ".." in Path(path).parts or not path.endswith(f"__rep{row['repeat']:03d}.npz"):
            raise ValueError("Unsafe or unexpected source path")
    return selected


def acquire(row: dict) -> dict:
    name = Path(row["source_relative_path"]).name
    target = RAW / name
    partial = target.with_suffix(".part")
    if partial.exists():
        raise RuntimeError(f"Pre-existing partial file requires inspection: {partial}")
    if not target.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                request = Request(BASE + row["source_relative_path"], headers={"User-Agent": "P1V4-source-freeze/1.0"})
                with urlopen(request, timeout=90) as response, partial.open("xb") as output:
                    if response.status != 200:
                        raise RuntimeError(f"HTTP {response.status}")
                    while block := response.read(1024 * 1024):
                        output.write(block)
                partial.replace(target)
                last_error = None
                break
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if partial.exists():
                    partial.unlink()
                if attempt < 2:
                    time.sleep(2 ** attempt)
        if last_error is not None:
            raise RuntimeError(f"Unable to acquire {name}: {last_error}") from last_error
    if target.stat().st_size <= 0:
        raise ValueError(f"Empty source file: {name}")
    return {"scm_id": row["scm_id"], "repeat": row["repeat"],
            "source_revision": REVISION, "source_relative_path": row["source_relative_path"],
            "local_path": str(target.relative_to(ROOT)).replace("\\", "/"),
            "bytes": target.stat().st_size, "sha256": sha256(target)}


def canonical(rows: list[dict]) -> bytes:
    return b"".join((json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for row in rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.execute == args.check:
        raise SystemExit("Choose exactly one of --execute or --check")
    rows = planned()
    if args.execute:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(acquire, rows))
        data = canonical(results)
        if HASH_MANIFEST.exists():
            if HASH_MANIFEST.read_bytes() != data:
                raise SystemExit("Existing hash manifest differs; fail closed")
        else:
            HASH_MANIFEST.write_bytes(data)
    else:
        if not HASH_MANIFEST.exists():
            raise SystemExit("Hash manifest not yet frozen")
        results = []
        for row in rows:
            target = RAW / Path(row["source_relative_path"]).name
            if not target.is_file():
                raise SystemExit(f"Missing source file: {target}")
            results.append({"scm_id": row["scm_id"], "repeat": row["repeat"],
                            "source_revision": REVISION, "source_relative_path": row["source_relative_path"],
                            "local_path": str(target.relative_to(ROOT)).replace("\\", "/"),
                            "bytes": target.stat().st_size, "sha256": sha256(target)})
        if HASH_MANIFEST.read_bytes() != canonical(results):
            raise SystemExit("Byte-for-byte source hash replay mismatch")
    print(json.dumps({"status": "PASS_SOURCE_HASH_FREEZE", "files": len(results),
                      "bytes": sum(row["bytes"] for row in results),
                      "manifest_sha256": hashlib.sha256(canonical(results)).hexdigest().upper()}, sort_keys=True))


if __name__ == "__main__":
    main()
