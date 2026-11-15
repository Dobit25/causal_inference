import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_p1_v4_manuscript_draft_v1.py"


def test_manuscript_build_replays_and_preserves_boundaries():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    manuscript = ROOT / "reports/paper/p1_v4_manuscript_draft_v1.md"
    release_path = ROOT / "data/manifests/p1_v4_manuscript_v1_clean_release_manifest.json"
    before = hashlib.sha256(manuscript.read_bytes()).hexdigest()
    release_before = hashlib.sha256(release_path.read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True)
    after = hashlib.sha256(manuscript.read_bytes()).hexdigest()
    release_after = hashlib.sha256(release_path.read_bytes()).hexdigest()
    audit = json.loads((ROOT / "data/manifests/p1_v4_manuscript_draft_v1_build_audit.json").read_text())
    assert before == after
    assert release_before == release_after
    assert audit["status"] == "PASS_MANUSCRIPT_V1_BUILT"
    assert audit["new_metrics"] == audit["new_fits"] == audit["semantic_api_calls"] == 0
    assert audit["oracle_access"] == audit["p1v4_holdout_access"] == 0


def test_core_figures_tables_and_release_manifest():
    for rel in ("reports/paper/p1_v4_figure1_framework_pipeline.svg", "reports/paper/p1_v4_figure2_validation_selective_performance.svg"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "<svg" in text
    for rel in ("reports/paper/p1_v4_figure1_framework_pipeline.png", "reports/paper/p1_v4_figure2_validation_selective_performance.png"):
        assert (ROOT / rel).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    table1 = (ROOT / "reports/paper/p1_v4_table1_publication_states.csv").read_text().splitlines()
    table2 = (ROOT / "reports/paper/p1_v4_table2_validation_look160.csv").read_text().splitlines()
    assert len(table1) == 5
    assert len(table2) == 3
    release = json.loads((ROOT / "data/manifests/p1_v4_manuscript_v1_clean_release_manifest.json").read_text())
    assert release["status"] == "PASS_WHITELIST_FROZEN"
    assert release["policy"]["bulk_add_forbidden"] is True
    assert release["policy"]["historical_dirty_worktree_not_part_of_release"] is True


def test_manuscript_uses_frozen_numbers_and_cautious_claims():
    text = (ROOT / "reports/paper/p1_v4_manuscript_draft_v1.md").read_text(encoding="utf-8")
    assert "889/889" in text and "513/513" in text
    assert "80.70%" in text and "46.96%" in text
    assert "descriptive point results rather than a certified validation claim" in text
    assert "does not evaluate the semantic stage" in text or "evaluates only the statistical layer" in text
