"""Google Gemini Q&A engine strictly grounded in §1–§6."""

from __future__ import annotations

import json

from app.domain.deadline import AccessStatus
from app.domain.guide import GuideSection
from app.domain.models import AssistantResponse, build_matched_sections
from app.engines.base import EngineUnavailableError


class GeminiCourseEngine:
    """Calls Google Gemini generateContent with strict JSON schema & citation checks."""

    mode = "gemini"

    def __init__(
        self,
        raw_guide: str,
        sections: dict[str, GuideSection],
        *,
        api_key: str,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 15.0,
    ) -> None:
        self.raw_guide = raw_guide
        self.sections = sections
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.base_url = base_url.strip().rstrip("/")
        self.timeout_seconds = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _build_system_prompt(self) -> str:
        return (
            "You are a strict Course Guide Assistant for 'Data Literacy for Managers'.\n"
            "Answer ONLY using the course guide below (§1 to §6).\n"
            "Rules:\n"
            "1. Answer in plain, concise language.\n"
            "2. Cite section numbers inline like (§3) and list them in citations.\n"
            "3. If the guide does not cover the question (including price, refunds, university credit, "
            "mentors' names, prerequisites, detailed statistical concepts beyond module titles, or anything "
            "absent from §1–§6), set answered=false and clearly state that the course guide does not cover "
            "it instead of guessing.\n"
            "4. Respond with valid JSON matching the schema.\n\n"
            f"COURSE GUIDE:\n{self.raw_guide}"
        )

    def answer(
        self,
        question: str,
        proactive_alert: AccessStatus | None = None,
    ) -> AssistantResponse:
        """Synthesize a grounded response via Gemini or raise EngineUnavailableError."""
        if not self.api_key:
            raise EngineUnavailableError("GEMINI_API_KEY is not configured.")

        try:
            import httpx
        except ImportError as exc:
            raise EngineUnavailableError(
                "httpx is not installed; install api/requirements.txt to use Gemini mode."
            ) from exc

        try:
            resp = httpx.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                headers={
                    "x-goog-api-key": self.api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "system_instruction": {"parts": [{"text": self._build_system_prompt()}]},
                    "contents": [{"role": "user", "parts": [{"text": question}]}],
                    "generationConfig": {
                        "temperature": 0.0,
                        "responseMimeType": "application/json",
                        "responseSchema": {
                            "type": "OBJECT",
                            "properties": {
                                "answered": {"type": "BOOLEAN"},
                                "answer": {"type": "STRING"},
                                "citations": {
                                    "type": "ARRAY",
                                    "items": {"type": "STRING"},
                                },
                            },
                            "required": ["answered", "answer", "citations"],
                        },
                    },
                },
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            payload = resp.json()
            content = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(content)
        except Exception as exc:
            raise EngineUnavailableError(f"Gemini request failed: {exc}") from exc

        answered = bool(parsed.get("answered", False))
        answer_text = str(parsed.get("answer", "")).strip()
        raw_citations = parsed.get("citations") or []
        valid_citations = sorted(
            {c for c in raw_citations if isinstance(c, str) and c in self.sections},
            key=lambda s: int(s.lstrip("§")),
        )

        if not answer_text:
            raise EngineUnavailableError("Gemini returned an empty answer.")

        if answered and not valid_citations:
            raise EngineUnavailableError(
                "Gemini returned a positive answer without valid §1–§6 citations."
            )

        return AssistantResponse(
            question=question,
            answered=answered,
            answer=answer_text,
            citations=valid_citations,
            matched_sections=build_matched_sections(valid_citations, self.sections),
            proactive_alert=proactive_alert,
            mode=self.mode,
            out_of_scope_reason=None if answered else "not covered by the course guide",
        )
