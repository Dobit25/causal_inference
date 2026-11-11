#!/usr/bin/env python3
"""Corrected resume after an output-free external interruption."""

from pathlib import Path
import run_p1_v4_causalarena_tranche12_successor as successor

ROOT = Path(__file__).resolve().parents[1]
successor.PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v5.json"
successor.READINESS = ROOT / "data/manifests/p1_v4_causalarena_tranche12_interruption_resume_v5_readiness_audit.json"
successor.AUTHORIZATION = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v5.json"
successor.INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_interruption_incident_audit.json"
successor.REPLACEMENT_RUN_ID = "C6D86259E5783C3BD6CA02B692EA6940F91CD58391CF5B486A20C3033F0C370C"

if __name__ == "__main__": successor.main()
