"""Freeze the separately user-authorized, Oracle-free replay checkpoint."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import score_p1_v4_validation_look160_overlay_corrected as scorer  # noqa: E402

AUDIT = ROOT / "data/manifests/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization_audit.json"
AUTH = ROOT / "data/manifests/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization.json"


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def digest(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def prepare(*, require_empty_outputs: bool) -> tuple[bytes, bytes]:
    request = yaml.safe_load(scorer.REQUEST.read_text(encoding="utf-8"))
    if request.get("status") != "PENDING_EXPLICIT_USER_AUTHORIZATION" or request.get("oracle_replay_authorized") is not False:
        raise RuntimeError("prior request is not a pending, Oracle-free checkpoint")
    cfg, _, scenes, parents, pools, groups = scorer.load_frozen()
    if request["pinned_correction"]["config_sha256"] != digest(scorer.CONFIG):
        raise RuntimeError("request config hash drift")
    if request["pinned_correction"]["scorer_sha256"] != cfg["scorer_sha256"]:
        raise RuntimeError("request scorer hash drift")
    audit_path = ROOT / request["pinned_correction"]["offline_audit_path"]
    if digest(audit_path) != request["pinned_correction"]["offline_audit_sha256"]:
        raise RuntimeError("request offline audit hash drift")
    prior_audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if prior_audit["status"] != "PASS_OFFLINE_FROZEN_AWAITING_SEPARATE_ORACLE_AUTHORIZATION":
        raise RuntimeError("offline scorer freeze is not PASS")
    scene_digest = digest_bytes((json.dumps(scenes, separators=(",", ":")) + "\n").encode("utf-8"))
    if scene_digest != request["exact_scope"]["ordered_scene_ids_sha256"]:
        raise RuntimeError("registered 160 scene identities drifted")
    if (len(scenes), len(parents), len(pools), len(groups)) != (160, 320, 160, 3042):
        raise RuntimeError("authorization scope cardinality drift")
    if require_empty_outputs and any((ROOT / path).exists() for path in cfg["outputs"].values()):
        raise RuntimeError("corrected outputs exist before authorization")
    boundary = {"semantic_api_calls": 0, "statistical_reruns": 0, "holdout_access": 0, "meek_closure": 0, "new_scenes": 0}
    audit = {
        "schema_version": "fourgraph.p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization_audit.v1",
        "status": "PASS_AUTHORIZATION_CHECKPOINT",
        "task": "P1_V4_VALIDATION_LOOK160_CORRECTED_OVERLAY_ORACLE_REPLAY_AUTHORIZATION",
        "user_authorization": "Explicit user authorization in current conversation for offline Oracle replay on the same 160 validation scenes only",
        "authorization_request_sha256": digest(scorer.REQUEST),
        "scorer_config_sha256": digest(scorer.CONFIG),
        "scorer_sha256": cfg["scorer_sha256"],
        "ordered_scene_ids_sha256": scene_digest,
        "exact_scenes": len(scenes),
        "parent_graphs": len(parents),
        "six_vote_groups": len(groups),
        "output_paths": cfg["outputs"],
        "oracle_access_during_authorization": 0,
        "metrics_calculated": 0,
        "boundary": boundary,
    }
    audit_blob = scorer.canonical(audit)
    authorization = {
        "schema_version": "fourgraph.p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization.v1",
        "status": scorer.EXPECTED_STATUS,
        "explicit_user_authorization": True,
        "authorization_request_sha256": digest(scorer.REQUEST),
        "scorer_config_sha256": digest(scorer.CONFIG),
        "scorer_sha256": cfg["scorer_sha256"],
        "exact_scene_ids": scenes,
        "ordered_scene_ids_sha256": scene_digest,
        "authorization_audit": {"path": str(AUDIT.relative_to(ROOT)).replace("\\", "/"), "sha256": digest_bytes(audit_blob)},
        "boundary": boundary,
    }
    return audit_blob, scorer.canonical(authorization)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["execute", "check"])
    args = parser.parse_args()
    audit_blob, authorization_blob = prepare(require_empty_outputs=args.mode == "execute")
    for path, payload in ((AUDIT, audit_blob), (AUTH, authorization_blob)):
        if args.mode == "execute":
            if path.exists():
                raise RuntimeError(f"authorization artifact already exists: {path}")
            path.write_bytes(payload)
        elif not path.is_file() or path.read_bytes() != payload:
            raise RuntimeError(f"authorization replay drift: {path}")
    print(json.dumps({"status": "PASS_AUTHORIZATION_CHECKPOINT", "exact_scenes": 160, "audit_sha256": digest(AUDIT), "authorization_sha256": digest(AUTH), "oracle_access": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
