"""Offline verifier. No study data, scoring, network or writes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "data/manifests/p1_v5_6_review_package.json"


def check_bytes(data, expected, strict):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("hash drift")
    if strict and (b"\r" in data or data.startswith(b"\xef\xbb\xbf")
                   or not data.endswith(b"\n") or data.endswith(b"\n\n")):
        raise ValueError("noncanonical text")


def main():
    manifest = json.loads((ROOT / MANIFEST).read_bytes())
    for path, expected in manifest["files"].items():
        data = (ROOT / path).read_bytes()
        try:
            check_bytes(data, expected, path in manifest["strict_text"])
        except ValueError as e:
            raise ValueError(path) from e
        try:
            check_bytes(data + b"\n", expected, False)
        except ValueError:
            continue
        raise AssertionError("mutation not detected")
    legacy = subprocess.run([sys.executable, str(ROOT / "scripts/verify_p1_v5_preregistration_hashes.py")],
                            check=True, capture_output=True)
    if json.loads(legacy.stdout)["status"] != "PASS":
        raise ValueError("legacy pins")
    replay = subprocess.run([sys.executable, str(ROOT / "scripts/verify_p1_v5_causalarena_n.py")],
                            check=True, capture_output=True)
    if replay.stdout.replace(b"\r\n", b"\n") != (ROOT / "data/manifests/p1_v5_causalarena_n_provenance.json").read_bytes():
        raise ValueError("N provenance replay differs")
    print("PASS_REVIEW_PACKAGE; mutation checks PASS; legacy pins PASS; N replay PASS; NOT SIGNED")


if __name__ == "__main__":
    main()
