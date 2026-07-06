from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

RiskLevel = Literal["green", "amber", "red"]


@dataclass
class AgentReport:
    """Single agent output captured for traceability and demo."""

    name: str
    role: str
    output: Dict[str, Any]
    tools_used: List[str] = field(default_factory=list)


@dataclass
class PatientCase:
    """Minimal anonymised intake format expected by the workflow."""

    case_id: str
    age: Optional[int]
    main_complaint: str
    duration: str = ""
    symptoms: List[str] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)
    medical_history: List[str] = field(default_factory=list)
    notes: str = ""
    consent_for_ai_assist: bool = False

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "PatientCase":
        return cls(
            case_id=str(raw.get("case_id", "case-unknown")),
            age=raw.get("age"),
            main_complaint=str(raw.get("main_complaint", "")).strip(),
            duration=str(raw.get("duration", "")).strip(),
            symptoms=list(raw.get("symptoms", [])),
            goals=list(raw.get("goals", [])),
            medical_history=list(raw.get("medical_history", [])),
            notes=str(raw.get("notes", "")).strip(),
            consent_for_ai_assist=bool(raw.get("consent_for_ai_assist", False)),
        )
