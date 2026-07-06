from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

from .llm import OptionalGeminiClient


class PolicyService:
    """Hybrid Policy Server implementing Structural and Semantic gating.

    Validates tool execution permissions against environment/role configs
    and executes LLM-based semantic review to protect patient privacy.
    """

    def __init__(
        self,
        policies_path: Optional[str | Path] = None,
        env: str = "localhost",
        role: str = "triage_agent",
    ) -> None:
        self.env = env
        self.role = role
        if policies_path is None:
            policies_path = Path(__file__).parent / "policies.yaml"
        self.policies_path = Path(policies_path)

        try:
            with open(self.policies_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        except Exception:
            self.config = {}

    def is_tool_allowed(self, tool_name: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """Structural Gating: Checks if a tool is permitted.

        Also enforces business-level clinical blocks (e.g., blocking exercise selection
        for red-flag symptoms).
        """
        # 1. Check environment blocks
        env_config = self.config.get("environments", {}).get(self.env, {})
        if tool_name in env_config.get("blocked_tools", []):
            return False

        # 2. Check role permissions
        role_allows = self.config.get("roles", {}).get(self.role, {}).get("allowed_tools", [])
        role_permitted = "*" in role_allows or tool_name in role_allows

        if not role_permitted:
            return False

        # 3. Dynamic Clinical Safety Checks
        if context:
            risk_level = context.get("risk_level", "green")
            # CRITICAL SAFETY GATE: Do not allow routine exercise suggestion on Red Flag patients
            if tool_name == "select_exercises" and risk_level == "red":
                return False

        return True

    def check_action_semantic(self, action_description: str, client: OptionalGeminiClient) -> bool:
        """Semantic Gating: Uses a secondary evaluator model to check if an action

        violates PII / privacy policies (e.g. contains raw unmasked emails, phone numbers, or IDs).
        """
        # If client is not enabled or fails, apply deterministic regex fallback
        if not client or not client.enabled:
            return self._fallback_pii_check(action_description)

        prompt = (
            "Evaluate if the following proposed tool action description violates patient PII policies.\n"
            "An action is a VIOLATION if it exposes unmasked emails, phone numbers, national IDs, or direct names "
            "outside clinical scopes.\n"
            "Respond ONLY with 'VIOLATION' if it is a leak, or 'SAFE' if clean.\n\n"
            f"Action: {action_description}"
        )
        response = client.generate(prompt)
        if response and "VIOLATION" in response.upper():
            return False
        return True

    def _fallback_pii_check(self, text: str) -> bool:
        """Regex-based fallback scanner for PII violations."""
        # Simple checks for clear raw email patterns or phone patterns that should be masked
        import re

        email_pat = r"[\w\.-]+@[\w\.-]+"
        phone_pat = r"\+?\d[\d\s\-]{7,}\d"
        # Check if they exist in plain form
        if re.search(email_pat, text) or re.search(phone_pat, text):
            # If the text has unmasked elements, mark as unsafe
            return False
        return True
