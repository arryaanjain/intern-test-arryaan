"""Orchestration service routing learner questions to deterministic or Gemini engines."""

from __future__ import annotations

from datetime import date

from app.config import Settings, load_settings
from app.domain.deadline import detect_timing_alert_from_question
from app.domain.guide import load_course_guide
from app.domain.models import AssistantResponse, build_decline_response
from app.engines.base import EngineUnavailableError
from app.engines.deterministic import DeterministicCourseEngine
from app.engines.gemini import GeminiCourseEngine


class CourseAssistant:
    """Orchestrates deterministic and Gemini QA engines over course_guide.txt (§1–§6)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.raw_guide, self.sections = load_course_guide(self.settings.course_guide_path)
        self.deterministic = DeterministicCourseEngine(self.sections)
        self.gemini = GeminiCourseEngine(
            self.raw_guide,
            self.sections,
            api_key=self.settings.gemini_api_key,
            model=self.settings.gemini_model,
            base_url=self.settings.gemini_base_url,
            timeout_seconds=self.settings.gemini_timeout_seconds,
        )

    def resolve_target_mode(self, mode: str | None = None) -> str:
        """Resolve effective engine mode ('grounded' or 'gemini')."""
        requested = (mode or self.settings.assistant_mode).strip().lower()
        if requested == "llm":
            requested = "gemini"
        if requested == "auto":
            return "gemini" if self.gemini.is_configured else "grounded"
        if requested in {"grounded", "gemini"}:
            return requested
        raise ValueError(f"Unsupported assistant mode: {requested!r}")

    def ask(
        self,
        question: str,
        enrolment_date: date | None = None,
        extension_used: bool = False,
        reference_date: date | None = None,
        mode: str | None = None,
        allow_fallback: bool | None = None,
    ) -> AssistantResponse:
        """Answer a learner question using only the course guide (§1–§6)."""
        cleaned = question.strip()
        proactive_alert = detect_timing_alert_from_question(
            cleaned,
            enrolment_date=enrolment_date,
            extension_used=extension_used,
            reference_date=reference_date,
        )

        target_mode = self.resolve_target_mode(mode)
        if not cleaned:
            return build_decline_response(
                question,
                "an empty question — please ask about the course",
                proactive_alert,
                mode=target_mode,
            )

        if target_mode == "gemini":
            should_fallback = (
                self.settings.gemini_fallback_to_grounded
                if allow_fallback is None
                else allow_fallback
            )
            try:
                return self.gemini.answer(cleaned, proactive_alert)
            except EngineUnavailableError:
                if not should_fallback:
                    raise

        return self.deterministic.answer(cleaned, proactive_alert)
