import importlib.util
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def module():
    path = ROOT / "scripts/run_p1_v4_causalarena_tranche12_tabcausal_replacements.py"
    spec = importlib.util.spec_from_file_location("tabfix", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_replacement_scope_and_incident_hashes():
    mod = module()
    cfg = mod.yaml.safe_load(mod.CFG.read_text())
    plan = mod.freeze(cfg)
    assert len(plan["jobs"]) == 12
    assert {j["method"] for j in plan["jobs"]} == {"TabCausal"}
    assert len(plan["original_failure_hashes"]) == 12
    assert plan["reference_graph_access"] == 0


def test_official_observational_conversion_has_zero_flags():
    src = ROOT / "data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal"
    conda = os.environ.get("CONDA_EXE", r"D:\Coding\Anaconda\Scripts\conda.exe")
    code = (
        "import sys,numpy as np;"
        f"sys.path.insert(0,{str(src)!r});"
        "from tabcausal.preprocessing import _as_two_channel;"
        "x=np.arange(24,dtype=float).reshape(8,3);y=_as_two_channel(x);"
        "print(y.shape, int(np.count_nonzero(y[...,1])), bool(np.array_equal(y[...,0],x.astype(np.float32))))"
    )
    result = subprocess.run([conda, "run", "-n", "causalarena_tabcausal", "python", "-c", code],
                            cwd=ROOT, check=True, capture_output=True, text=True)
    assert "(8, 3, 2) 0 True" in result.stdout
