"""Fetch only the predeclared CausalArena semantic obs-only rep000 source files.

Source acquisition only: never executes an SCM, runs discovery, or reads graph labels.
"""

from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/benchmark_portfolio/causalarena"
SPLIT = RAW / "release_split_manifest.json"
REVISION = "130d89da6eaac2b0763fff7495721c4b399b776d"
BASE = f"https://huggingface.co/datasets/LAMDA-Tabular/CausalArena/resolve/{REVISION}/scm/semantic/"


def identities() -> list[tuple[str, str, str]]:
    manifest = json.loads(SPLIT.read_text(encoding="utf-8"))
    selected = []
    for domain, scenarios in sorted(manifest["domains"].items()):
        for scenario in scenarios:
            files = [name for name in scenario["data_files"]
                     if name.startswith("data/semantic_obs_only/") and name.endswith("__rep000.npz")]
            if len(files) != 1:
                raise ValueError(f"Expected one obs-only rep000 source: {domain}/{scenario['scenario_dir']}")
            relative = files[0]
            if ".." in Path(relative).parts or not relative.startswith("data/semantic_obs_only/"):
                raise ValueError("Unsafe source path")
            selected.append((domain, scenario["scenario_dir"], relative))
    if len(selected) != 50 or len({item[2] for item in selected}) != 50:
        raise ValueError("Expected exactly 50 unique source identities")
    return selected


def acquire(item: tuple[str, str, str]) -> tuple[str, int]:
    relative = item[2]
    target = RAW / "obs_only_rep000" / Path(relative).name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return (relative, target.stat().st_size)
    part = target.with_suffix(".part")
    if part.exists():
        raise RuntimeError(f"Pre-existing partial download; inspect manually: {part}")
    with urlopen(BASE + relative, timeout=90) as response, part.open("xb") as output:
        while block := response.read(1024 * 1024):
            output.write(block)
    part.rename(target)
    return (relative, target.stat().st_size)


if __name__ == "__main__":
    jobs = identities()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = sorted(pool.map(acquire, jobs))
    print(json.dumps({"revision": REVISION, "downloaded_or_cached": len(results),
                      "total_bytes": sum(size for _, size in results)}, sort_keys=True))
