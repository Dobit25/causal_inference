"""Print deterministic provenance JSON; check hashes and observation counts only."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "data/manifests/p1_v4_causalarena_tranche50_exact_inputs.jsonl"
sha = lambda b: hashlib.sha256(b).hexdigest()
body = (ROOT / MANIFEST).read_bytes()
if sha(body) != "30e55f77a1d9d3d82ec33234be4223385ae5261a96ab15b076df784623506d21":
    raise ValueError("manifest drift")
rows = []
for line in body.splitlines():
    r = json.loads(line)
    p = ROOT / r["local_source_path"]
    if sha(p.read_bytes()) != r["source_sha256"].lower():
        raise ValueError("container drift")
    with np.load(p, allow_pickle=False) as z:
        n, obs, it = len(z["x"]), int(z["n_obs"].item()), int(z["n_int"].item())
    if (n, obs, it) != (1000, 1000, 0):
        raise ValueError("observation count drift")
    rows.append(dict(id=r["source_identity"], sha256=r["source_sha256"], x_rows=n, n_obs=obs, n_int=it))
if len(rows) != 50 or len({r["id"] for r in rows}) != 50:
    raise ValueError("cohort mismatch")
print(json.dumps(dict(status="PASS", manifest=MANIFEST, manifest_sha256=sha(body),
                      script_sha256=sha(Path(__file__).read_bytes()), files=rows), sort_keys=True))
