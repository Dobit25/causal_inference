"""Offline scoring under the explicit authorization for the frozen study."""
import json
from pathlib import Path
import sys

from freeze_p1_v4_semantic_stress_gold_scoring_authorization import OUT, ROOT, read, require, sha

CHECKPOINT_SHA = "acd56488201b1d7dbd2ee153841fca2caaa4160bb0f08692d3ee290bf4a41945"
PREFIX = "data/manifests/p1_v4_semantic_stress_study_"


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main():
    body = read(OUT)
    require(sha(body) == CHECKPOINT_SHA, "checkpoint drift")
    gate = json.loads(body)
    require(gate["status"] == "PASS_CHECKPOINT_EXECUTION_LOCKED", "checkpoint not ready")
    pins = gate["sha256_verified"]
    for name, digest in pins.items():
        require(sha(read(name)) == digest, "pin drift: " + name)
    pred_path = PREFIX + "predictions_replay.jsonl"
    prediction_bytes = read(pred_path)
    require(sha(prediction_bytes) == pins[pred_path], "prediction drift")
    gold = gate["gold_labels"]
    label_bytes = read(gold["path"])
    require(sha(label_bytes) == gold["sha256_expected_at_execution"], "gold hash drift")
    labels = [json.loads(line) for line in label_bytes.splitlines()]
    predictions = [json.loads(line) for line in prediction_bytes.splitlines()]
    require(len(labels) == 240 and {r["input_id"]: r["text_sha256"] for r in labels}
            == gate["input_ids_and_text_sha256"], "gold scope mismatch")
    require(len(predictions) == gate["prediction_rows"], "prediction count mismatch")
    sys.path.insert(0, str(ROOT / "src"))
    from fourgraph.semantic_stress_pair_v2 import BOOTSTRAP_SEED, CONTRASTS, score

    require(BOOTSTRAP_SEED == gate["bootstrap_seed"]
            and ["-".join(pair) for pair in CONTRASTS] == gate["primary_contrasts"], "scorer policy drift")
    result = score(predictions, labels, repetitions=gate["bootstrap_repetitions"])
    result_bytes = encode(result)
    require(result_bytes == encode(score(predictions, labels, repetitions=gate["bootstrap_repetitions"])),
            "non-deterministic score replay")
    require(result["paired_clusters"] == 120 and result["quarantined"] == 0, "scored scope mismatch")
    results_path = PREFIX + "gold_scoring_results.json"
    audit = {
        "status": "PASS_GOLD_SCORING_OFFLINE",
        "authorization": "Explicit user authorization for this frozen checkpoint only",
        "checkpoint_sha256": CHECKPOINT_SHA, "gold_sha256": sha(label_bytes),
        "predictions_sha256": sha(prediction_bytes), "results_sha256": sha(result_bytes),
        "executor_sha256": sha(Path(__file__).read_bytes()),
        "scored_inputs": len(labels), "prediction_rows": len(predictions), "scenarios": 120,
        "byte_for_byte_replay": True, "new_api_calls": 0, "prediction_reruns": 0,
        "scope": "Human-annotated textual support, not real-world causal truth",
    }
    outputs = {results_path: result_bytes, PREFIX + "gold_scoring_execution_audit.json": encode(audit)}
    for name, data in outputs.items():
        path = ROOT / name
        if path.exists():
            require(path.read_bytes() == data, "existing artifact differs: " + name)
    for name, data in outputs.items():
        path = ROOT / name
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
    print(json.dumps({"audit": audit, "metrics": result["metrics"]}))


if __name__ == "__main__":
    main()
