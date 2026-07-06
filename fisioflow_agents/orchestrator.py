from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from .agents import AdminAgent, CarePathwayAgent, IntakeAgent, QualityReviewerAgent, SafetyAgent
from .models import AgentReport, PatientCase


class FisioFlowOrchestrator:
    """Sequential multi-agent workflow with traceable outputs and lightweight memory."""

    def __init__(self, memory_path: str | Path = ".memory/session_history.jsonl") -> None:
        self.memory_path = Path(memory_path)
        self.intake_agent = IntakeAgent()
        self.safety_agent = SafetyAgent()
        self.pathway_agent = CarePathwayAgent()
        self.admin_agent = AdminAgent()
        self.quality_agent = QualityReviewerAgent()

    def run(self, raw_case: Dict[str, Any]) -> Dict[str, Any]:
        case = PatientCase.from_dict(raw_case)
        reports: List[AgentReport] = []

        intake = self.intake_agent.run(case)
        reports.append(intake)

        safety = self.safety_agent.run(case)
        reports.append(safety)

        pathway = self.pathway_agent.run(case, safety.output)
        reports.append(pathway)

        admin = self.admin_agent.run(case, safety.output, pathway.output)
        reports.append(admin)

        quality = self.quality_agent.run(reports)
        reports.append(quality)

        result = {
            "project": "FisioFlow Agents",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case_hash": intake.output["case_hash"],
            "risk_level": safety.output["risk_level"],
            "approved_for_demo": quality.output["approved_for_demo"],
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
            "# FisioFlow Agents Report",
            "",
            "> AI-assisted intake and workflow support for physiotherapy clinics. Not a diagnosis. Final decisions require clinician review.",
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
