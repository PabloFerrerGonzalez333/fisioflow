from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict

from .llm import OptionalGeminiClient
from .models import PatientCase


class IntakeExtractorAgent:
    """Agent that takes unstructured patient messages or referral notes

    and extracts structured patient data matching PatientCase schema.
    """

    def __init__(self, llm: OptionalGeminiClient | None = None) -> None:
        self.llm = llm or OptionalGeminiClient()

    def extract(self, raw_text: str) -> Dict[str, Any]:
        """Translates raw unstructured text into structured PatientCase dictionary."""
        if self.llm.enabled:
            prompt = (
                "You are an Intake Data Extractor Agent for a health clinic.\n"
                "Extract structured data from the following unstructured patient description.\n"
                "Identify: age (integer or null), main_complaint (string), duration (string), "
                "symptoms (list of strings), goals (list of strings), medical_history (list of strings), "
                "notes (string), and consent_for_ai_assist (boolean - assume true if they fill this clinic channel, "
                "but scan if they explicitly deny it).\n\n"
                f"Patient Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
                "Respond ONLY with a valid JSON block containing these fields. Do not include any other markdown formatting."
            )
            response = self.llm.generate(prompt)
            if response:
                try:
                    cleaned = re.sub(r"```json\s*|\s*```", "", response.strip())
                    data = json.loads(cleaned)
                    data["case_id"] = "extracted-" + hashlib_short(raw_text)
                    return data
                except Exception:
                    pass

        # Fallback offline parsing (Rule-based Regex heuristics)
        return self._offline_parse(raw_text)

    def _offline_parse(self, text: str) -> Dict[str, Any]:
        """Heuristic rule-based regex parsing for offline environments."""
        # Try to find age
        age = None
        age_match = re.search(r"\b(\d{1,2})\s*(years|yo|yo\.?|años|edad)\b", text, re.IGNORECASE)
        if age_match:
            try:
                age = int(age_match.group(1))
            except ValueError:
                pass
        else:
            # check simple digit
            digits = re.findall(r"\b\d{1,2}\b", text)
            if digits:
                # choose first
                try:
                    age = int(digits[0])
                except ValueError:
                    pass

        # Check consent
        consent = True
        if any(w in text.lower() for w in ["no consent", "no doy consentimiento", "deniego"]):
            consent = False

        # Extract medical history keywords
        history = []
        for term in ["osteoporosis", "cancer", "cáncer", "trauma", "accidente", "diabetes"]:
            if term in text.lower():
                history.append(term)

        # Simple split for symptoms
        symptoms = []
        for line in text.split("."):
            if any(w in line.lower() for w in ["siento", "tengo", "pain", "dolor", "numbness", "symptom"]):
                symptoms.append(line.strip())

        return {
            "case_id": "extracted-offline-" + hashlib_short(text),
            "age": age,
            "main_complaint": text.split("\n")[0][:100],  # Use first line as complaint
            "duration": "unknown",
            "symptoms": symptoms[:4],
            "goals": ["assessment"],
            "medical_history": history,
            "notes": text,
            "consent_for_ai_assist": consent
        }


def hashlib_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
