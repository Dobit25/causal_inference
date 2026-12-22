"""Successor smoke runner bound to the fresh live-authorization artifact.

The implementation delegates request/scoring mechanics to the previously
frozen runner while replacing only the config and authorization guard.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import run_p1_v3_mini_medium_independent_confirmation_semantic as base


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.yaml"
RUNNER = Path(__file__).resolve()
base.CONFIG = CONFIG


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def require_successor_authorization(cfg: dict) -> dict:
    path = ROOT / cfg["outputs"]["authorization"]
    if not path.is_file():
        raise RuntimeError("successor smoke authorization artifact absent")
    auth = json.loads(path.read_text(encoding="utf-8"))
    if auth.get("semantic_smoke_authorized") is not True \
            or auth.get("status") != "ELIGIBLE_WAITING_FOR_SMOKE_EXECUTION_ORDER":
        raise RuntimeError("successor smoke remains fail-closed")
    if auth.get("config_sha256") != digest(CONFIG) or auth.get("runner_sha256") != digest(RUNNER):
        raise RuntimeError("successor authorization does not pin current config/runner")
    if auth.get("input_manifest_sha256") != cfg["parent"]["input_manifest_sha256"] \
            or auth.get("smoke_manifest_sha256") != cfg["parent"]["smoke_manifest_sha256"]:
        raise RuntimeError("successor authorization input hashes drift")
    if auth.get("authorized_logical_calls") != 12 or auth.get("provider_attempt_ceiling") != 16:
        raise RuntimeError("successor authorization ceiling drift")
    if auth.get("oracle_scoring_access") is not False \
            or auth.get("automatic_full_run_authorized") is not False:
        raise RuntimeError("successor authorization exceeds smoke boundary")
    return auth


base.require_authorization = require_successor_authorization


if __name__ == "__main__":
    raise SystemExit(base.main())
