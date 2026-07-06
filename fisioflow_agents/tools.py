from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List

from .models import PatientCase, RiskLevel

RED_FLAG_PATTERNS = {
    "possible_cauda_equina": [
        "saddle anesthesia",
        "saddle anaesthesia",
        "numbness in saddle",
        "incontinencia",
        "retencion urinaria",
        "retención urinaria",
        "pérdida de control de esfínteres",
        "loss of bladder",
        "bowel bladder",
    ],
    "possible_fracture_or_serious_trauma": [
        "fall from height",
        "major trauma",
        "accidente",
        "traumatismo fuerte",
        "fractura",
        "osteoporosis and fall",
    ],
    "possible_infection_or_systemic": [
        "fever",
        "fiebre",
        "night sweats",
        "sudores nocturnos",
        "infection",
        "infección",
        "unexplained weight loss",
        "pérdida de peso inexplicada",
    ],
    "possible_cardiopulmonary": [
        "chest pain",
        "dolor torácico",
        "shortness of breath",
        "dificultad para respirar",
        "palpitations",
        "palpitaciones",
    ],
    "progressive_neurological": [
        "progressive weakness",
        "debilidad progresiva",
        "foot drop",
        "pie caído",
        "loss of strength",
        "pérdida de fuerza",
    ],
}

SERVICE_KEYWORDS = {
    "Physiotherapy": ["pain", "dolor", "injury", "lesión", "back", "lumbar", "neck", "cervical", "shoulder", "rodilla", "knee"],
    "Exercise therapy / training": ["strength", "fuerza", "return to sport", "deporte", "running", "gym", "movement", "movimiento"],
    "Pelvic floor": ["pelvic", "suelo pélvico", "incontinence", "incontinencia", "postpartum", "posparto"],
    "Nutrition": ["weight", "peso", "digestion", "digest", "nutrition", "nutrición", "diet", "dieta"],
    "Psychology": ["stress", "estrés", "anxiety", "ansiedad", "sleep", "sueño"],
    "Podiatry": ["foot", "pie", "ankle", "tobillo", "plantar", "podiatry", "podología"],
    "Osteopathy": ["stiffness", "rigidez", "mobility", "movilidad", "global"],
}

EXERCISE_LIBRARY = {
    "lumbar": [
        "Supine diaphragmatic breathing with gentle pelvic tilts, 2 minutes.",
        "Cat-camel mobility, 2 sets of 8 slow repetitions.",
        "Short walks paced below symptom flare-up threshold, 5-10 minutes.",
    ],
    "cervical": [
        "Gentle cervical rotations within comfort, 2 sets of 6 each side.",
        "Scapular setting: shoulder blades slightly back and down, 2 sets of 8.",
        "Breathing drill to reduce neck accessory muscle overuse, 2 minutes.",
    ],
    "lower_limb": [
        "Sit-to-stand from chair, comfortable range, 2 sets of 6.",
        "Calf raises holding support, 2 sets of 8.",
        "Short balance holds near support, 3 x 20 seconds.",
    ],
    "general": [
        "Keep activity within a tolerable range and avoid sudden spikes.",
        "Use a simple 0-10 symptom scale before, during and after activity.",
        "Stop and seek clinician review if symptoms worsen unusually or red flags appear.",
    ],
}


def _all_text(case: PatientCase) -> str:
    chunks: Iterable[str] = [
        case.main_complaint,
        case.duration,
        " ".join(case.symptoms),
        " ".join(case.goals),
        " ".join(case.medical_history),
        case.notes,
    ]
    return " ".join(chunks).lower()


def anonymize_text(text: str) -> str:
    """Remove common direct identifiers before sending data to any model."""
    text = re.sub(r"[\w\.-]+@[\w\.-]+", "[EMAIL]", text)
    text = re.sub(r"\+?\d[\d\s\-]{7,}\d", "[PHONE]", text)
    text = re.sub(r"\b\d{7,8}[A-Z]\b", "[ID]", text, flags=re.IGNORECASE)
    return text


def make_case_hash(case: PatientCase) -> str:
    payload = json.dumps(case.__dict__, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _phrase_is_negated(text: str, phrase: str) -> bool:
    """Simple conservative negation handling for demo intake text.

    Prevents examples like "no fever or unexplained weight loss" from being flagged.
    A production system should use validated clinical NLP and clinician-reviewed rules.
    """
    idx = text.find(phrase.lower())
    if idx == -1:
        return False
    window = text[max(0, idx - 45): idx]
    return any(marker in window for marker in ["no ", "not ", "without ", "denies ", "sin ", "niega ", "no refiere "])


def red_flag_screen(case: PatientCase) -> Dict[str, Any]:
    text = _all_text(case)
    hits: List[Dict[str, str]] = []
    for category, patterns in RED_FLAG_PATTERNS.items():
        for pattern in patterns:
            phrase = pattern.lower()
            if phrase in text and not _phrase_is_negated(text, phrase):
                hits.append({"category": category, "matched_phrase": pattern})

    if hits:
        risk: RiskLevel = "red"
        recommendation = "Escalate to urgent medical evaluation before routine physiotherapy planning."
    elif case.age is not None and case.age >= 70 and any(word in text for word in ["fall", "caída", "trauma", "traumatismo"]):
        risk = "amber"
        recommendation = "Clinician should review fracture risk and decide whether medical referral is needed."
    else:
        risk = "green"
        recommendation = "No obvious red flags found in the provided intake; continue with clinician-led assessment."

    return {"risk_level": risk, "red_flags": hits, "recommendation": recommendation}


def route_services(case: PatientCase) -> Dict[str, Any]:
    text = _all_text(case)
    scores = []
    for service, keywords in SERVICE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in text)
        if score:
            scores.append({"service": service, "score": score})
    scores.sort(key=lambda item: item["score"], reverse=True)
    if not scores:
        scores = [{"service": "Physiotherapy", "score": 1}]
    return {
        "primary_service": scores[0]["service"],
        "suggested_services": scores[:3],
        "routing_reason": "Keyword and goal matching from anonymised intake.",
    }


def select_exercises(case: PatientCase) -> Dict[str, Any]:
    text = _all_text(case)
    if any(word in text for word in ["lumbar", "back", "espalda", "low back"]):
        category = "lumbar"
    elif any(word in text for word in ["cervical", "neck", "cuello"]):
        category = "cervical"
    elif any(word in text for word in ["knee", "rodilla", "ankle", "tobillo", "foot", "pie"]):
        category = "lower_limb"
    else:
        category = "general"
    return {
        "category": category,
        "suggested_exercises": EXERCISE_LIBRARY[category],
        "safety_note": "Educational suggestions only; final prescription must be confirmed by a licensed clinician.",
    }


def load_json(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_markdown(path: str | Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
