#!/usr/bin/env python3
"""Frozen scorer boundary; dry-run never decodes the reference member `g`."""

import argparse, hashlib, json
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/"configs/p1_v4_causalarena_tranche12_reference_scoring_protocol.yaml"

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main():
 parser=argparse.ArgumentParser();parser.add_argument("mode",choices=("dry-run","execute"));args=parser.parse_args()
 cfg=yaml.safe_load(CFG.read_text(encoding="utf-8")); refs=ROOT/cfg["outputs"]["reference_identity_manifest"]
 rows=[json.loads(x) for x in refs.read_text(encoding="utf-8").splitlines() if x.strip()]
 if len(rows)!=12 or len({r["source_identity"] for r in rows})!=12:raise RuntimeError("reference identity freeze is not exact 12")
 for row in rows:
  container=ROOT/row["container_path"]
  if not container.is_file() or sha(container)!=row["container_sha256"]:raise RuntimeError("reference container drift")
 if args.mode=="execute":
  raise RuntimeError("Reference scoring remains locked pending separate authorization and frozen baseline predictions")
 print(json.dumps({"status":"PASS_DRY_RUN_REFERENCE_NOT_DECODED","registered_inputs":12,"conditions":len(cfg["conditions"]),"reference_graph_decodes":0,"metric_rows":0,"baseline_predictions_frozen":False},sort_keys=True))
if __name__=="__main__":main()
