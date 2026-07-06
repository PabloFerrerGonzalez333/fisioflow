from fisioflow_agents.models import PatientCase
from fisioflow_agents.tools import red_flag_screen, route_services, anonymize_text


def test_red_flag_screen_detects_cauda_equina_terms():
    case = PatientCase.from_dict({
        "case_id": "x",
        "age": 60,
        "main_complaint": "Low back pain",
        "symptoms": ["saddle anesthesia", "loss of bladder control"],
        "consent_for_ai_assist": True,
    })
    result = red_flag_screen(case)
    assert result["risk_level"] == "red"
    assert result["red_flags"]


def test_service_router_defaults_to_physiotherapy():
    case = PatientCase.from_dict({"case_id": "x", "age": 30, "main_complaint": "general discomfort"})
    result = route_services(case)
    assert result["primary_service"] == "Physiotherapy"


def test_privacy_scrubber_masks_contact_data():
    assert "[EMAIL]" in anonymize_text("Contact me at patient@example.com")
    assert "[PHONE]" in anonymize_text("Phone +34 600 123 456")
