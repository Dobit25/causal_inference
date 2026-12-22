"""Freeze scope only. Never load gold labels or invoke the scorer."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "data/manifests/p1_v4_semantic_stress_"
OUT = BASE + "gold_scoring_authorization_checkpoint.json"
METHODS = {"historical_template", "general_rule", "small_nb", "mini_p1", "mini_six"}


def read(path):
    return (ROOT / path).read_bytes()


def sha(body):
    return hashlib.sha256(body).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def build():
    pins = {}

    def pin(path, expected=None):
        body = read(path)
        pins[path] = sha(body)
        require(expected is None or pins[path] == expected.lower(), "hash drift: " + path)
        return body

    gold_audit = json.loads(pin(BASE + "gold_freeze_audit.json"))
    require(gold_audit["status"] == "PASS_GOLD_FROZEN" and gold_audit["inputs"] == 240
            and gold_audit["scenarios"] == 120 and gold_audit["quarantined_inputs"] == 0, "gold freeze gate")
    gold_path = gold_audit["private_gold_manifest_path"]
    gold = json.loads(pin(gold_path, gold_audit["private_gold_manifest_sha256"]))
    labels_path = str(Path(gold_path).with_name("gold_annotations_FINAL.jsonl").as_posix())
    require((ROOT / labels_path).is_file(), "missing gold file")
    replay = json.loads(pin(BASE + "study_response_freeze_replay_audit.json"))
    require(replay["status"] == "PASS_RESPONSE_FREEZE_AND_OFFLINE_REPLAY_GOLD_LOCKED"
            and replay["byte_replay_pass"] and replay["gold_reads"] == 0
            and replay["raw_responses"] == 1440 and replay["six_vote_groups"] == 240
            and not replay["accuracy_computed"], "response freeze gate")
    pred_path = BASE + "study_predictions_replay.jsonl"
    for path, digest in replay["output_sha256"].items():
        pin(path, digest)
    corpus = "reports/annotation/semantic_stress_final_v1/"
    corpus_pin = json.loads(pin(corpus + "corpus_manifest_FINAL.json"))
    tasks = [json.loads(line) for line in pin(corpus + "public_tasks_FINAL.jsonl", corpus_pin["tasks_sha256"]).splitlines()]
    ready = json.loads(pin(BASE + "pair_v2_readiness.json"))
    require(ready["status"] == "PASS_DEV_PAIR_READINESS", "DEV scorer readiness gate")
    for path, digest in ready["dependencies_sha256"].items():
        pin(path, digest)
    pin("configs/p1_v4_semantic_stress_protocol.yaml")
    pin("scripts/freeze_p1_v4_semantic_stress_gold_scoring_authorization.py")
    pred = [json.loads(line) for line in pin(pred_path, replay["output_sha256"][pred_path]).splitlines()]
    ids = {t["input_id"]: t["text_sha256"] for t in tasks}
    require(len(tasks) == len(ids) == 240 and len({i.rsplit("/", 1)[0] for i in ids}) == 120, "corpus scope")
    require(len(pred) == 1200 and {(r["input_id"], r["method"]) for r in pred}
            == {(i, m) for i in ids for m in METHODS}, "prediction scope")
    require(all(ids[r["input_id"]] == r["text_sha256"] for r in pred), "prediction text drift")
    return {
        "checkpoint": "P1_V4_SEMANTIC_STRESS_GOLD_SCORING_AUTHORIZATION_CHECKPOINT",
        "status": "PASS_CHECKPOINT_EXECUTION_LOCKED",
        "gold_scoring_execution_authorized": False,
        "gold_label_reads": 0, "scoring_runs": 0, "api_calls": 0,
        "sha256_verified": pins, "input_ids_and_text_sha256": ids,
        "gold_labels": {"path": labels_path, "sha256_expected_at_execution": gold["output_hashes"][labels_path].lower()},
        "prediction_rows": len(pred), "methods": sorted(METHODS), "scenarios": 120,
        "scorer_entrypoint": "fourgraph.semantic_stress_pair_v2.score",
        "scope": "Textual support only, pre/post Tier-2; primary paired contrasts pre-Tier-2.",
        "bootstrap_repetitions": 10000,
        "bootstrap_seed": 2026111601,
        "primary_contrasts": ["mini_p1-general_rule", "mini_p1-small_nb", "mini_six-mini_p1"],
        "execution_gate": "Separate explicit authorization required. Verify all pins and gold-label hash before scoring; require exact ID/text pairing. No API, predictor rerun, or tuning.",
    }


if __name__ == "__main__":
    body = (json.dumps(build(), sort_keys=True, indent=2) + "\n").encode()
    require(body == (json.dumps(build(), sort_keys=True, indent=2) + "\n").encode(), "non-deterministic checkpoint")
    path = ROOT / OUT
    if path.exists():
        require(path.read_bytes() == body, "existing checkpoint differs")
    else:
        with path.open("xb") as stream:
            stream.write(body)
    print(OUT, sha(body))
