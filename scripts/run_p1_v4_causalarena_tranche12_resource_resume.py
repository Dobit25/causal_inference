#!/usr/bin/env python3
"""Run the resource-disposition successor using the shared fail-closed runner."""

from pathlib import Path

import run_p1_v4_causalarena_tranche12_successor as successor


ROOT = Path(__file__).resolve().parents[1]
successor.PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v3.json"
successor.READINESS = ROOT / "data/manifests/p1_v4_causalarena_tranche12_resource_resume_readiness_audit.json"
successor.AUTHORIZATION = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v3.json"
successor.INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_successor_resource_incident_audit.json"
successor.REPLACEMENT_RUN_ID = "A79ADE6AF672A39E6E9B615D19489D6539534C7C42A57B00C326AC11DF9C5DD0"


if __name__ == "__main__":
    successor.main()
