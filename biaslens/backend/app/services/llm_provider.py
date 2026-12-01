"""Optional OpenAI-compatible explanation provider.

The provider receives already-verified predictions and evidence.  It is never
used to create classifier labels.  All failures are non-fatal: the caller falls
back to deterministic templates.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You explain predictions made by a separate cognitive-bias classifier.
Rules:
- You must not add, remove, or change the predicted bias labels.
- You must not diagnose a person or infer protected characteristics.
- You must describe possibilities, not certainties.
- Do not invent quotations. If you quote text, copy it exactly from the supplied input.
- Refer only to the supplied evidence and definitions.
- Be concrete, concise, and practical.
Return only a JSON object with this shape:
{"items": [{"label": "...", "why": "...", "impact": "...",
"alternative_interpretation": "...", "recommendation": "...", "limitations": "..."}]}
Every supplied label must appear exactly once in items."""


class LLMProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.last_error: str | None = None

    @property
    def available(self) -> bool:
        return self.settings.is_llm_configured

    def _endpoint(self) -> str:
        return self.settings.llm_base_url.rstrip("/") + "/chat/completions"

    def _build_messages(self, payload: dict[str, Any]) -> list[dict[str, str]]:
        user_content = json.dumps(payload, indent=2, ensure_ascii=True)
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Explain these verified classifier predictions. Use only this "
                    "material:\n\n" + user_content
                ),
            },
        ]

    def generate(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Return parsed JSON or ``None`` on any failure. Never raises."""
        self.last_error = None
        if not self.available:
            self.last_error = "LLM provider is not configured."
            return None

        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.settings.llm_model,
            "messages": self._build_messages(payload),
            "temperature": 0.2,
            "max_tokens": 1600,
            "response_format": {"type": "json_object"},
        }

        for attempt in range(2):
            try:
                with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
                    response = client.post(self._endpoint(), headers=headers, json=body)
                if response.status_code in {429, 500, 502, 503, 504} and attempt == 0:
                    time.sleep(1.0)
                    continue
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "") for part in content if isinstance(part, dict)
                    )
                parsed = json.loads(content)
                if not isinstance(parsed, dict):
                    raise ValueError("LLM response was not a JSON object.")
                return parsed
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"
                logger.warning("LLM explanation attempt failed: %s", type(exc).__name__)
                if attempt == 0 and isinstance(exc, httpx.HTTPError):
                    continue
                break

        return None
