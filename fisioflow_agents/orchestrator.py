from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from .agents import AdminAgent, CarePathwayAgent, IntakeAgent, QualityReviewerAgent, SafetyAgent
from .extractor import IntakeExtractorAgent
from .llm import OptionalGeminiClient
from .models import AgentReport, PatientCase


class FisioFlowOrchestrator:
    """Sequential multi-agent workflow with traceable outputs and lightweight memory."""

    def __init__(
        self,
        memory_path: str | Path = ".memory/session_history.jsonl",
        model: str = "gemini-2.5-flash",
    ) -> None:
        self.memory_path = Path(memory_path)
        self.llm = OptionalGeminiClient(model=model)
        
        self.intake_agent = IntakeAgent(self.llm)
        self.safety_agent = SafetyAgent(self.llm)
        self.pathway_agent = CarePathwayAgent(self.llm)
        self.admin_agent = AdminAgent(self.llm)
        self.quality_agent = QualityReviewerAgent(self.llm)

    def run(self, raw_input: str | Dict[str, Any]) -> Dict[str, Any]:
        """Runs the clinical triage multi-agent workflow.

        Accepts raw unstructured string notes or a structured dictionary.
        """
        unstructured_extraction = None
        if isinstance(raw_input, str):
            # 0. Raw text -> Unstructured Intake Extractor Agent
            extractor = IntakeExtractorAgent(self.llm)
            raw_case = extractor.extract(raw_input)
            unstructured_extraction = {
                "raw_patient_text": raw_input,
                "extracted_fields": raw_case
            }
        else:
            raw_case = raw_input

        case = PatientCase.from_dict(raw_case)
        reports: List[AgentReport] = []

        # 1. Intake Agent Summary & Anonymization
        intake = self.intake_agent.run(case)
        reports.append(intake)

        # 2. Safety Gate Agent Screening
        safety = self.safety_agent.run(case)
        reports.append(safety)

        # 3. Care Pathway Agent Routing & Guidelines
        pathway = self.pathway_agent.run(case, safety.output)
        reports.append(pathway)

        # 4. Admin Workflow Tasks & Message Draft
        admin = self.admin_agent.run(case, safety.output, pathway.output)
        reports.append(admin)

        # 5. Quality Reviewer Compliance Gating
        quality = self.quality_agent.run(reports)
        reports.append(quality)

        result = {
            "project": "FisioFlow Agents",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case_hash": intake.output["case_hash"],
            "risk_level": safety.output["risk_level"],
            "approved_for_demo": quality.output["approved_for_demo"],
            "unstructured_extraction": unstructured_extraction,
            "reports": [r.__dict__ for r in reports],
            "markdown_report": self.to_markdown(reports),
        }
        self._append_memory(result)
        return result

    def _append_memory(self, result: Dict[str, Any]) -> None:
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "generated_at": result["generated_at"],
            "case_hash": result["case_hash"],
            "risk_level": result["risk_level"],
            "approved_for_demo": result["approved_for_demo"],
        }
        with open(self.memory_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    @staticmethod
    def to_markdown(reports: List[AgentReport]) -> str:
        lines = [
            "# FisioFlow Clinical Triage Report",
            "",
            "> **AI-assisted Triage & Intake Support**. Not a final clinical diagnosis. Final decisions, prescription, and scheduling require clinician validation and signature.",
            "",
        ]
        for report in reports:
            lines.append(f"## {report.name}")
            lines.append(f"**Role:** {report.role}")
            if report.tools_used:
                lines.append(f"**Tools used:** {', '.join(report.tools_used)}")
            lines.append("```json")
            lines.append(json.dumps(report.output, indent=2, ensure_ascii=False))
            lines.append("```")
            lines.append("")
        return "\n".join(lines)
