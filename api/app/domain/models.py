"""Shared response models and builders for course assistant engines."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from app.domain.deadline import AccessStatus
from app.domain.guide import GuideSection


@dataclass(frozen=True)
class SectionMatch:
    """Verbatim excerpt from the course guide supporting the answer."""

    section_id: str
    title: str
    text: str


@dataclass(frozen=True)
class AssistantResponse:
    """Structured answer returned to CLI, API, UI, and evaluation harness."""

    question: str
    answered: bool
    answer: str
    citations: list[str]
    matched_sections: list[SectionMatch]
    proactive_alert: AccessStatus | None
    mode: str
    out_of_scope_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answered": self.answered,
            "answer": self.answer,
            "citations": self.citations,
            "matched_sections": [asdict(s) for s in self.matched_sections],
            "proactive_alert": asdict(self.proactive_alert) if self.proactive_alert else None,
            "mode": self.mode,
            "out_of_scope_reason": self.out_of_scope_reason,
        }


def build_matched_sections(
    citations: list[str],
    sections: dict[str, GuideSection],
) -> list[SectionMatch]:
    """Resolve sorted section IDs into verbatim SectionMatch objects."""
    return [
        SectionMatch(
            section_id=sec_id,
            title=sections[sec_id].title,
            text=sections[sec_id].text,
        )
        for sec_id in citations
        if sec_id in sections
    ]


def build_decline_response(
    question: str,
    reason: str,
    proactive_alert: AccessStatus | None,
    mode: str,
) -> AssistantResponse:
    """Build a standard out-of-scope decline response without guessing."""
    answer = (
        f"I can't answer that because the course guide does not cover {reason}. "
        "I can only answer questions using sections §1 to §6 of the Data Literacy for Managers guide "
        "(course overview, modules, assessment, certificate, access/extensions, and getting help)."
    )
    return AssistantResponse(
        question=question,
        answered=False,
        answer=answer,
        citations=[],
        matched_sections=[],
        proactive_alert=proactive_alert,
        mode=mode,
        out_of_scope_reason=reason,
    )
