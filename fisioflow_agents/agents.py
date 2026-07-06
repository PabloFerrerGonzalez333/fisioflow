from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .llm import OptionalGeminiClient
from .models import AgentReport, PatientCase
from .tools import (
    anonymize_text,
    get_available_practitioners,
    make_case_hash,
    red_flag_screen,
    route_services,
    select_exercises,
)
from .context_resolver import resolve_context
from .policy_server import PolicyService


class BaseAgent:
    """Helper to read playbooks from the .agents/skills folder with a local fallback."""

    def __init__(self, skill_name: str, fallback_playbook: str) -> None:
        self.skill_name = skill_name
        self.fallback_playbook = fallback_playbook

    def load_playbook(self) -> str:
        skill_path = Path(__file__).parent.parent / ".agents" / "skills" / self.skill_name / "SKILL.md"
        if skill_path.exists():
            try:
                return skill_path.read_text(encoding="utf-8")
            except Exception:
                pass
        return self.fallback_playbook


class IntakeAgent(BaseAgent):
    name = "Intake Agent"
    role = "Summarises the anonymised patient intake and identifies missing information."

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        super().__init__(
            skill_name="patient_intake",
            fallback_playbook="Anonymize patient data and identify missing fields: age, duration, symptoms, goals, consent."
        )
        self.llm = llm or OptionalGeminiClient()

    def run(self, case: PatientCase) -> AgentReport:
        missing: List[str] = []
        if case.age is None:
            missing.append("age")
        if not case.duration:
            missing.append("duration")
        if not case.symptoms:
            missing.append("symptoms")
        if not case.goals:
            missing.append("goals")
        if not case.consent_for_ai_assist:
            missing.append("explicit consent for AI-assisted documentation")

        case_hash = make_case_hash(case)
        anonymized_complaint = anonymize_text(case.main_complaint)
        anonymized_duration = anonymize_text(case.duration)
        anonymized_symptoms = [anonymize_text(s) for s in case.symptoms]
        anonymized_goals = [anonymize_text(g) for g in case.goals]

        summary: Dict[str, Any] = {
            "case_hash": case_hash,
            "main_complaint": anonymized_complaint,
            "duration": anonymized_duration,
            "reported_symptoms": anonymized_symptoms,
            "patient_goals": anonymized_goals,
            "missing_information": missing,
        }

        # Apply Context Hygiene template resolution
        resolved_template = resolve_context(
            "Case [[CASE_HASH]]: Patient presents with [[COMPLAINT]] for [[DURATION]].",
            {
                "CASE_HASH": case_hash,
                "COMPLAINT": anonymized_complaint,
                "DURATION": anonymized_duration
            }
        )
        summary["resolved_header"] = resolved_template

        # If LLM is active, enhance the intake report
        if self.llm.enabled:
            prompt = (
                f"You are the FisioFlow {self.name} acting under the following guidelines:\n"
                f"{self.load_playbook()}\n\n"
                "Extract a clinical summary and recommend 2-3 personalized questions for the therapist to ask.\n"
                f"Complaint: {anonymized_complaint}\n"
                f"Symptoms: {', '.join(anonymized_symptoms)}\n"
                f"Goals: {', '.join(anonymized_goals)}\n"
                "Respond ONLY with a valid JSON block containing fields 'clinical_summary' (string) and 'suggested_therapist_questions' (list of strings)."
            )
            llm_text = self.llm.generate(prompt)
            if llm_text:
                try:
                    # Clean up markdown formatting if present
                    cleaned = re.sub(r"```json\s*|\s*```", "", llm_text.strip())
                    llm_data = json.loads(cleaned)
                    summary["llm_clinical_summary"] = llm_data.get("clinical_summary", "")
                    summary["suggested_therapist_questions"] = llm_data.get("suggested_therapist_questions", [])
                except Exception:
                    summary["llm_clinical_summary"] = "Could not parse clinical summary from LLM."
                    summary["suggested_therapist_questions"] = []

        return AgentReport(self.name, self.role, summary, tools_used=["anonymize_text", "make_case_hash", "resolve_context"])


class SafetyAgent(BaseAgent):
    name = "Safety Gate Agent"
    role = "Screens for red flags and enforces the project safety boundary."

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        super().__init__(
            skill_name="safety_gate",
            fallback_playbook="Scan text for red flags: cauda equina, fracture, cardiopulmonary symptoms. Set risk level."
        )
        self.llm = llm or OptionalGeminiClient()

    def run(self, case: PatientCase) -> AgentReport:
        # Run deterministic fail-safe check
        screen = red_flag_screen(case)
        screen["scope_boundary"] = (
            "The system does not diagnose or replace clinical judgement. "
            "It supports intake, routing and documentation under clinician review."
        )

        # Deploy LLM-based Semantic check (Defense-in-depth)
        if self.llm.enabled:
            prompt = (
                f"You are the FisioFlow {self.name} acting under guidelines:\n"
                f"{self.load_playbook()}\n\n"
                "Analyze the patient intake details for any medical red flags (systemic, fracture, nerve compression).\n"
                f"Intake Details: Complaint: {case.main_complaint}, History: {', '.join(case.medical_history)}, Notes: {case.notes}\n"
                "Respond ONLY with a valid JSON block containing fields 'risk_level' ('green', 'amber', or 'red'), "
                "'red_flags_found' (list of strings), and 'clinical_reasoning' (string)."
            )
            llm_text = self.llm.generate(prompt)
            if llm_text:
                try:
                    cleaned = re.sub(r"```json\s*|\s*```", "", llm_text.strip())
                    llm_data = json.loads(cleaned)
                    llm_risk = llm_data.get("risk_level", "green")
                    
                    # FAIL-SAFE: If deterministic screen was Red or Amber, preserve that or escalate.
                    if screen["risk_level"] == "red" or llm_risk == "red":
                        screen["risk_level"] = "red"
                    elif screen["risk_level"] == "amber" or llm_risk == "amber":
                        screen["risk_level"] = "amber"
                    else:
                        screen["risk_level"] = "green"

                    screen["clinical_reasoning"] = llm_data.get("clinical_reasoning", "")
                    screen["llm_detected_flags"] = llm_data.get("red_flags_found", [])
                except Exception:
                    screen["clinical_reasoning"] = "Could not parse safety reasoning from LLM."
                    screen["llm_detected_flags"] = []

        return AgentReport(self.name, self.role, screen, tools_used=["red_flag_screen", "OptionalGeminiClient"])


class CarePathwayAgent(BaseAgent):
    name = "Care Pathway Agent"
    role = "Routes the case to clinic services and drafts a first-session plan."

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        super().__init__(
            skill_name="care_pathway",
            fallback_playbook="Match complaints to clinic specialties. Design first-session guidelines. Skip exercises on Red cases."
        )
        self.llm = llm or OptionalGeminiClient()
        self.policy_service = PolicyService()

    def run(self, case: PatientCase, safety: Dict[str, Any]) -> AgentReport:
        routing = route_services(case)
        primary_service = routing["primary_service"]
        risk_level = safety.get("risk_level", "green")

        # Query SQLite clinic records for practitioners and scheduling info
        practitioners = get_available_practitioners(primary_service)
        routing["available_practitioners"] = [
            {"name": p["name"], "availability": p["availability"]} for p in practitioners
        ]

        # POLICY SERVER CHECK (Structural Triage Gate)
        # Block exercise selection tool execution if safety level is RED
        exercises_allowed = self.policy_service.is_tool_allowed("select_exercises", {"risk_level": risk_level})
        
        if exercises_allowed:
            exercises = select_exercises(case)
            tools_used = ["route_services", "select_exercises", "get_available_practitioners"]
        else:
            exercises = {
                "category": "none",
                "suggested_exercises": [],
                "safety_note": "CRITICAL POLICY ALERT: Exercises blocked due to active Red Flags."
            }
            tools_used = ["route_services", "get_available_practitioners", "policy_server_exercise_block"]

        if risk_level == "red":
            plan = [
                "Do not generate a routine treatment plan until urgent medical evaluation is completed.",
                "Prepare a concise referral note with the red-flag findings.",
            ]
        else:
            plan = [
                "Start with subjective interview and objective assessment focused on irritability, function and goals.",
                "Confirm contraindications before manual therapy, exercise dosage or group activity.",
                "Use the exercise suggestions only as a low-risk starting point and adjust after assessment.",
            ]

        # LLM enrichment for patient-friendly phrasing
        optional_polish = None
        if self.llm.enabled:
            prompt = (
                f"You are the FisioFlow {self.name} acting under guidelines:\n"
                f"{self.load_playbook()}\n\n"
                "Rewrite this physiotherapy plan in concise patient-friendly English. "
                "Do not diagnose. Explicitly state that a clinician must review. Plan: " + " | ".join(plan)
            )
            optional_polish = self.llm.generate(prompt)

        output = {
            "routing": routing,
            "exercise_draft": exercises,
            "first_session_plan": plan,
            "llm_patient_friendly_version": optional_polish,
            "exercises_allowed_by_policy": exercises_allowed
        }
        return AgentReport(self.name, self.role, output, tools_used=tools_used)


class AdminAgent(BaseAgent):
    name = "Admin Workflow Agent"
    role = "Creates clinic tasks, follow-up questions and a safe patient message."

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        super().__init__(
            skill_name="admin_workflow",
            fallback_playbook="Prepare clinician tasks and patient messages based on risk level."
        )
        self.llm = llm or OptionalGeminiClient()

    def run(self, case: PatientCase, safety: Dict[str, Any], pathway: Dict[str, Any]) -> AgentReport:
        risk = safety.get("risk_level", "green")
        primary_service = pathway.get("routing", {}).get("primary_service", "Physiotherapy")
        practitioners = pathway.get("routing", {}).get("available_practitioners", [])
        practitioner_name = practitioners[0]["name"] if practitioners else "Available Clinician"

        if risk == "red":
            tasks = [
                "Flag case for immediate clinician review.",
                "Contact patient with urgent-care guidance according to clinic protocol.",
                "Do not book routine session until medical clearance is documented.",
            ]
            message = (
                "Thanks for completing the intake. Some answers require medical review before a routine session. "
                "Please seek urgent medical advice or follow the clinician's referral instructions."
            )
        else:
            tasks = [
                f"Book initial assessment with {primary_service} ({practitioner_name}).",
                "Ask missing intake questions before the visit if any.",
                "Prepare baseline outcome measures: pain 0-10, function goal, activity tolerance.",
                "After clinician review, send patient education and home plan.",
            ]
            message = (
                "Thanks for completing the intake. We will review your case before the first session and adapt the plan "
                "to your assessment, goals and safety needs."
            )

        output = {"clinic_tasks": tasks, "patient_message_draft": message}

        # Use LLM to customize the message if enabled
        if self.llm.enabled:
            prompt = (
                f"You are the FisioFlow {self.name} acting under guidelines:\n"
                f"{self.load_playbook()}\n\n"
                f"Generate a customized patient message draft and practitioner instructions. Patient has: {case.main_complaint}.\n"
                f"Triage status: Risk: {risk}, Pathway: {primary_service}.\n"
                "Respond ONLY with a valid JSON block containing 'custom_patient_message' (string) and 'custom_clinic_tasks' (list of strings)."
            )
            llm_text = self.llm.generate(prompt)
            if llm_text:
                try:
                    cleaned = re.sub(r"```json\s*|\s*```", "", llm_text.strip())
                    llm_data = json.loads(cleaned)
                    output["custom_patient_message"] = llm_data.get("custom_patient_message", message)
                    output["custom_clinic_tasks"] = llm_data.get("custom_clinic_tasks", tasks)
                except Exception:
                    pass

        return AgentReport(self.name, self.role, output, tools_used=["OptionalGeminiClient"])


class QualityReviewerAgent(BaseAgent):
    name = "Quality Reviewer Agent"
    role = "Reviews output for safety, privacy and usefulness before display."
    BANNED_PHRASES = ["definitive diagnosis", "guaranteed cure", "ignore medical advice"]

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        super().__init__(
            skill_name="quality_reviewer",
            fallback_playbook="Enforce safety disclaimers, check for unmasked PII, verify safety checks were loaded."
        )
        self.llm = llm or OptionalGeminiClient()
        self.policy_service = PolicyService()

    def run(self, reports: List[AgentReport]) -> AgentReport:
        combined_text = str([r.output for r in reports]).lower()
        issues = [phrase for phrase in self.BANNED_PHRASES if phrase in combined_text]

        # SEMANTIC POLICY SERVER CHECK (Privacy & PII Leak Scanner)
        # Verify no raw unmasked patient phone/email leaked into output reports
        semantic_clean = self.policy_service.check_action_semantic(combined_text, self.llm)
        if not semantic_clean:
            issues.append("PII Leak Warning: Unmasked phone or email found in output drafts.")

        has_safety_gate = any(r.name == "Safety Gate Agent" for r in reports)
        has_privacy_hash = "case_hash" in str([r.output for r in reports])

        checks = {
            "has_safety_gate": has_safety_gate,
            "has_privacy_hash": has_privacy_hash,
            "banned_claims_found": issues,
            "approved_for_demo": not issues and has_safety_gate,
            "review_note": "Human clinician remains accountable for final decisions.",
            "semantic_privacy_passed": semantic_clean
        }

        # LLM quality check if enabled
        if self.llm.enabled:
            prompt = (
                f"You are the FisioFlow {self.name} acting under guidelines:\n"
                f"{self.load_playbook()}\n\n"
                "Review the following agent output records for clinical compliance, ensuring no diagnosis is made.\n"
                f"Combined Outputs: {combined_text}\n"
                "Respond ONLY with a valid JSON block containing fields 'compliance_passed' (boolean), "
                "'safety_assessment' (string), and 'improvements_needed' (list of strings)."
            )
            llm_text = self.llm.generate(prompt)
            if llm_text:
                try:
                    cleaned = re.sub(r"```json\s*|\s*```", "", llm_text.strip())
                    llm_data = json.loads(cleaned)
                    checks["llm_compliance_passed"] = llm_data.get("compliance_passed", True)
                    checks["llm_safety_assessment"] = llm_data.get("safety_assessment", "")
                    checks["llm_improvements_needed"] = llm_data.get("improvements_needed", [])
                    if not llm_data.get("compliance_passed", True):
                        checks["approved_for_demo"] = False
                except Exception:
                    pass

        return AgentReport(self.name, self.role, checks, tools_used=["policy_server_semantic_check", "OptionalGeminiClient"])
