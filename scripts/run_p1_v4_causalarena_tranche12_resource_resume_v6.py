#!/usr/bin/env python3
"""Resume tranche-12 after the second dispositioned RAM-floor stop."""

from pathlib import Path
import run_p1_v4_causalarena_tranche12_successor as successor

ROOT = Path(__file__).resolve().parents[1]
successor.PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v6.json"
successor.READINESS = ROOT / "data/manifests/p1_v4_causalarena_tranche12_resource_resume_v6_readiness_audit.json"
successor.AUTHORIZATION = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v6.json"
successor.INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_v5_resource_incident_audit.json"
successor.REPLACEMENT_RUN_ID = "280F1DF33526BA314999689895E3953DB0E1EB1E1F3DE164FCD67081BC26D1D8"

if __name__ == "__main__": successor.main()
