from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


class OptionalGeminiClient:
    """Tiny adapter: use Gemini when credentials/dependencies exist, otherwise keep demo deterministic."""

    def __init__(self, model: str = "gemini-2.5-flash") -> None:
        self.model = model
        self.enabled = False
        self._client = None

        # Load environment variables from .env file if it exists
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    if "=" in line and not line.strip().startswith("#"):
                        k, v = line.split("=", 1)
                        os.environ[k.strip()] = v.strip()
            except Exception:
                pass

        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            return
        try:
            from google import genai  # type: ignore

            self._client = genai.Client(api_key=api_key)
            self.enabled = True
        except Exception:
            self._client = None
            self.enabled = False

    def generate(self, prompt: str) -> Optional[str]:
        if not self.enabled or self._client is None:
            return None
        try:
            response = self._client.models.generate_content(model=self.model, contents=prompt)
            return getattr(response, "text", None)
        except Exception:
            return None
