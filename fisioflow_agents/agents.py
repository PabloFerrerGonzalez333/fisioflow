from __future__ import annotations

from typing import Any, Dict, List

from .llm import OptionalGeminiClient
from .models import AgentReport, PatientCase
from .tools import anonymize_text, make_case_hash, red_flag_screen, route_services, select_exercises


class IntakeAgent:
    name = "Intake Agent"
    role = "Summarises the anonymised patient intake and identifies missing information."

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

        summary = {
            "case_hash": make_case_hash(case),
            "main_complaint": anonymize_text(case.main_complaint),
            "duration": anonymize_text(case.duration),
            "reported_symptoms": [anonymize_text(s) for s in case.symptoms],
            "patient_goals": [anonymize_text(g) for g in case.goals],
            "missing_information": missing,
        }
        return AgentReport(self.name, self.role, summary, tools_used=["anonymize_text", "make_case_hash"])


class SafetyAgent:
    name = "Safety Gate Agent"
    role = "Screens for red flags and enforces the project safety boundary."

    def run(self, case: PatientCase) -> AgentReport:
        screen = red_flag_screen(case)
        screen["scope_boundary"] = (
            "The system does not diagnose or replace clinical judgement. "
            "It supports intake, routing and documentation under clinician review."
        )
        return AgentReport(self.name, self.role, screen, tools_used=["red_flag_screen"])


class CarePathwayAgent:
    name = "Care Pathway Agent"
    role = "Routes the case to clinic services and drafts a first-session plan."

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        self.llm = llm or OptionalGeminiClient()

    def run(self, case: PatientCase, safety: Dict[str, Any]) -> AgentReport:
        routing = route_services(case)
        exercises = select_exercises(case)
        if safety.get("risk_level") == "red":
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

        optional_polish = self.llm.generate(
            "Rewrite this physiotherapy plan in concise patient-friendly English. "
            "Do not diagnose. Include clinician review. Plan: " + " | ".join(plan)
        )

        output = {
            "routing": routing,
            "exercise_draft": exercises,
            "first_session_plan": plan,
            "llm_patient_friendly_version": optional_polish,
        }
        return AgentReport(self.name, self.role, output, tools_used=["route_services", "select_exercises", "OptionalGeminiClient"])


class AdminAgent:
    name = "Admin Workflow Agent"
    role = "Creates clinic tasks, follow-up questions and a safe patient message."

    def run(self, case: PatientCase, safety: Dict[str, Any], pathway: Dict[str, Any]) -> AgentReport:
        risk = safety.get("risk_level")
        primary_service = pathway.get("routing", {}).get("primary_service", "Physiotherapy")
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
                f"Book initial assessment with {primary_service}.",
                "Ask missing intake questions before the visit if any.",
                "Prepare baseline outcome measures: pain 0-10, function goal, activity tolerance.",
                "After clinician review, send patient education and home plan.",
            ]
            message = (
                "Thanks for completing the intake. We will review your case before the first session and adapt the plan "
                "to your assessment, goals and safety needs."
            )
        return AgentReport(
            self.name,
            self.role,
            {"clinic_tasks": tasks, "patient_message_draft": message},
            tools_used=[],
        )


class QualityReviewerAgent:
    name = "Quality Reviewer Agent"
    role = "Reviews output for safety, privacy and usefulness before display."

    BANNED_PHRASES = ["definitive diagnosis", "guaranteed cure", "ignore medical advice"]

    def run(self, reports: List[AgentReport]) -> AgentReport:
        combined = str([r.output for r in reports]).lower()
        issues = [phrase for phrase in self.BANNED_PHRASES if phrase in combined]
        checks = {
            "has_safety_gate": any(r.name == "Safety Gate Agent" for r in reports),
            "has_privacy_hash": "case_hash" in str([r.output for r in reports]),
            "banned_claims_found": issues,
            "approved_for_demo": not issues,
            "review_note": "Human clinician remains accountable for final decisions.",
        }
        return AgentReport(self.name, self.role, checks, tools_used=["rule_based_quality_checks"])
