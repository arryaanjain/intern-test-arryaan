"""Common protocol and exceptions for QA engines."""

from __future__ import annotations

from typing import Protocol

from app.domain.deadline import AccessStatus
from app.domain.models import AssistantResponse


class EngineUnavailableError(RuntimeError):
    """Raised when an external LLM engine cannot serve a response."""


class CourseEngine(Protocol):
    """Interface implemented by deterministic and LLM-backed QA engines."""

    mode: str

    def answer(
        self,
        question: str,
        proactive_alert: AccessStatus | None = None,
    ) -> AssistantResponse:
        ...
