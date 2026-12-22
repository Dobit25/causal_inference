"""Recover the S1 diagnostic cache after overlapping resume processes.

The recovery rule is content-blind: retain the first record observed for every
``call_id`` and preserve the complete pre-recovery log as incident evidence.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/raw/p1_v3_cpdag_conditioned_diagnostic/openai_calls.jsonl"
INCIDENT = ROOT / "results/raw/p1_v3_cpdag_conditioned_diagnostic/openai_calls_overlap_incident.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_cpdag_conditioned_cache_recovery_audit.json"


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    original = RAW.read_bytes()
    rows = [json.loads(line) for line in original.decode("utf-8").splitlines() if line.strip()]
    kept: dict[str, dict] = {}
    duplicates: dict[str, int] = {}
    for row in rows:
        call_id = row["call_id"]
        if call_id in kept:
            duplicates[call_id] = duplicates.get(call_id, 1) + 1
        else:
            kept[call_id] = row
    recovered = b"".join(canonical(row) for row in kept.values())
    incident = original
    audit = {
        "schema_version": "fourgraph.p1_v3_cpdag_conditioned_cache_recovery.v1",
        "rule": "retain_first_observed_record_per_call_id_content_blind",
        "original_records": len(rows),
        "recovered_records": len(kept),
        "duplicate_call_ids": len(duplicates),
        "discarded_duplicate_records": len(rows) - len(kept),
        "duplicate_ids": sorted(duplicates),
        "original_sha256": sha256(original),
        "recovered_sha256": sha256(recovered),
        "scientific_outputs_inspected_for_selection": False,
    }
    INCIDENT.parent.mkdir(parents=True, exist_ok=True)
    INCIDENT.write_bytes(incident)
    RAW.write_bytes(recovered)
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT.write_bytes(canonical(audit))
    print(json.dumps(audit, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
