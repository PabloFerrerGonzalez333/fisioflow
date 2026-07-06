import os
import sqlite3
from pathlib import Path

from fisioflow_agents.context_resolver import resolve_context
from fisioflow_agents.policy_server import PolicyService
from fisioflow_agents.tools import (
    init_db,
    get_available_practitioners,
    save_triage_booking,
    approve_booking,
    get_all_bookings,
)


def test_context_resolver_variables():
    # Test resolving context placeholders
    template = "Welcome patient [[PATIENT_NAME]] for your [[SERVICE]] session."
    override = {"PATIENT_NAME": "Clara", "SERVICE": "Physiotherapy"}
    resolved = resolve_context(template, override)
    assert resolved == "Welcome patient Clara for your Physiotherapy session."


def test_context_resolver_env_variables():
    # Test fallback to environment variables
    os.environ["CLINIC_NAME"] = "FisioFlow Madrid"
    template = "Welcome to [[CLINIC_NAME]]."
    resolved = resolve_context(template)
    assert resolved == "Welcome to FisioFlow Madrid."
    del os.environ["CLINIC_NAME"]


def test_policy_server_structural_gating(tmp_path):
    # Test allowed tools based on policy yaml
    policy_yaml = """
environments:
  localhost:
    blocked_tools:
      - direct_email
roles:
  triage_agent:
    allowed_tools:
      - select_exercises
  """
    policy_file = tmp_path / "policies_test.yaml"
    policy_file.write_text(policy_yaml, encoding="utf-8")

    policy_service = PolicyService(policies_path=policy_file, env="localhost", role="triage_agent")
    
    # Allowed role tool
    assert policy_service.is_tool_allowed("select_exercises") is True
    # Blocked environment tool
    assert policy_service.is_tool_allowed("direct_email") is False
    # Tool not in allowlist
    assert policy_service.is_tool_allowed("route_services") is False


def test_policy_server_clinical_safety_gate():
    # Critical business check: select_exercises must be blocked for Red risk cases
    policy_service = PolicyService()
    
    # Exercise allowed on green risk
    assert policy_service.is_tool_allowed("select_exercises", {"risk_level": "green"}) is True
    # Exercise blocked on red risk
    assert policy_service.is_tool_allowed("select_exercises", {"risk_level": "red"}) is False


def test_sqlite_clinic_records_integration(tmp_path):
    db_path = tmp_path / "test_records.db"
    
    # 1. Initialize
    init_db(str(db_path))
    assert db_path.exists()

    # 2. Query practitioners
    practitioners = get_available_practitioners("Physiotherapy", db_path=str(db_path))
    assert len(practitioners) > 0
    assert any(p["specialty"] == "Physiotherapy" for p in practitioners)

    # 3. Add booking
    booking_id = save_triage_booking(
        case_hash="hash-123",
        patient_age=40,
        service="Physiotherapy",
        scheduled_at="Friday 9am",
        notes="Test notes",
        db_path=str(db_path)
    )
    assert booking_id > 0

    # 4. Check bookings
    bookings = get_all_bookings(db_path=str(db_path))
    assert len(bookings) == 1
    assert bookings[0]["case_hash"] == "hash-123"
    assert bookings[0]["clinician_approved"] == 0

    # 5. Approve booking
    approve_booking(booking_id, "Clinician review passed", db_path=str(db_path))
    updated_bookings = get_all_bookings(db_path=str(db_path))
    assert updated_bookings[0]["clinician_approved"] == 1
    assert "Clinician review passed" in updated_bookings[0]["notes"]
