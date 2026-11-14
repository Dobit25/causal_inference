import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/freeze_p1_v4_causalarena_tranche50_paper_package.py"


def test_paper_package_replays_and_preserves_boundaries():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    manifest_path = ROOT / "data/manifests/p1_v4_causalarena_tranche50_paper_result_package.json"
    before = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    after = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    package = json.loads(manifest_path.read_text())
    audit = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_paper_result_package_audit.json").read_text())
    assert before == after
    assert package["status"] == "PASS_FROZEN"
    assert audit["status"] == "PASS_PAPER_PACKAGE_FROZEN"
    assert audit["new_fits"] == audit["new_baseline_predictions"] == audit["reference_graph_decodes"] == 0
    assert audit["semantic_api_calls"] == audit["p1v4_holdout_access"] == 0
    assert audit["full250_authorized"] is False


def test_paper_tables_and_figure_are_complete():
    package = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_paper_result_package.json").read_text())
    assert package["contents"]["main_table_rows"] == 12
    assert package["contents"]["paired_effect_rows"] == 8
    svg = (ROOT / "reports/paper/p1_v4_causalarena_tranche50_forest_plot.svg").read_text(encoding="utf-8")
    assert "CausalArena: paired effects across 50 scenarios" in svg
    assert "Bootstrap-BOSS vs FoundCause" in svg
