"""Domain models, course guide loader, and deadline advisor."""

from app.domain.deadline import AccessStatus, detect_timing_alert_from_question, evaluate_access_window
from app.domain.guide import ATOMIC_FACTS, GuideSection, KnowledgeFact, load_course_guide
from app.domain.models import (
    AssistantResponse,
    SectionMatch,
    build_decline_response,
    build_matched_sections,
)

__all__ = [
    "ATOMIC_FACTS",
    "AccessStatus",
    "AssistantResponse",
    "GuideSection",
    "KnowledgeFact",
    "SectionMatch",
    "build_decline_response",
    "build_matched_sections",
    "detect_timing_alert_from_question",
    "evaluate_access_window",
    "load_course_guide",
]
