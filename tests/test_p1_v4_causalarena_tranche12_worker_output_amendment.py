import json
from pathlib import Path

import pytest

from scripts.causalarena_tranche12_fit_worker import write_worker_output


def test_worker_creates_missing_parent_in_clean_workspace(tmp_path: Path):
    output = tmp_path / "clean" / "nested" / "worker" / "run.json"
    assert not output.parent.exists()
    payload = {"run_id": "fixture", "status": "VALID", "graph": {"nodes": [], "directed": [], "undirected": []}}
    write_worker_output(output, payload)
    assert output.is_file()
    assert json.loads(output.read_text(encoding="utf-8")) == payload


def test_worker_output_remains_write_once(tmp_path: Path):
    output = tmp_path / "worker" / "run.json"
    write_worker_output(output, {"run_id": "fixture"})
    with pytest.raises(ValueError, match="already exists"):
        write_worker_output(output, {"run_id": "replacement"})
