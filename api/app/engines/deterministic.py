"""Deterministic section-grounded Q&A engine backed strictly by §1–§6."""

from __future__ import annotations

import math
import re

from app.domain.deadline import AccessStatus
from app.domain.guide import ATOMIC_FACTS, GuideSection, KnowledgeFact
from app.domain.models import (
    AssistantResponse,
    build_decline_response,
    build_matched_sections,
)


STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
        "do", "does", "for", "from", "get", "have", "how", "i", "if", "in", "is",
        "it", "me", "my", "of", "on", "or", "our", "so", "that", "the", "their",
        "there", "they", "this", "to", "us", "was", "we", "what", "when", "where",
        "which", "who", "will", "with", "would", "you", "your",
    }
)

OUT_OF_SCOPE_RULES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "course price or payment",
        "course price, fees, discounts, or payment details",
        (
            "price", "cost", "costing", "fee", "fees", "tuition", "pay", "payment",
            "discount", "scholarship", "coupon", "free", "expensive", "cheap",
            "invoice", "vat", "billing", "subscription", "how much is",
            "how much does", "worth paying",
        ),
    ),
    (
        "refunds",
        "refunds or cancellation policies",
        (
            "refund", "refunds", "money back", "cancel", "cancellation",
            "withdraw", "withdrawal", "reimburse", "reimbursement",
        ),
    ),
    (
        "university credit",
        "university credit, degrees, or accreditation",
        (
            "university credit", "college credit", "academic credit", "credit",
            "credits", "ects", "ceu", "degree", "accreditation", "accredited",
            "transcript", "gpa", "mba",
        ),
    ),
    (
        "mentors' names or profiles",
        "mentors' names, biographies, or personal contact details",
        (
            "mentor name", "mentors name", "mentors names", "mentor's name",
            "names of the mentors", "who is the mentor", "who are the mentors",
            "who teaches", "instructor name", "instructors", "lecturer",
            "teacher name", "mentor email", "who marks", "name of my mentor",
            "who grades",
        ),
    ),
    (
        "prerequisites or required tools",
        "prerequisites, prior knowledge, or software/hardware requirements",
        (
            "prerequisite", "prerequisites", "prior knowledge", "coding",
            "programming", "python", "sql", "excel", "tableau", "power bi",
            "software", "hardware", "laptop", "mac", "windows", "textbook",
            "books", "install",
        ),
    ),
    (
        "lesson content beyond module titles",
        "detailed lesson explanations (the guide only lists the six module titles)",
        (
            "explain correlation", "correlation vs causation", "correlation and causation in detail",
            "difference between correlation and causation", "difference between average and median",
            "difference between mean and median", "what is a p-value",
            "p-value", "statistical significance", "how to calculate median",
            "calculate standard deviation", "sample size formula",
            "how to design an a/b test", "how do a/b tests work", "teach me",
        ),
    ),
    (
        "captions, offline access, or physical certificates",
        "captions, transcripts, offline downloads, or printed/physical certificates",
        (
            "caption", "captions", "subtitle", "subtitles", "offline",
            "mobile app", "ios", "android", "paper certificate",
            "printed certificate", "physical certificate", "postal", "shipping",
        ),
    ),
)

TOKEN_NORMALIZATIONS: dict[str, str] = {
    "quizzes": "quiz",
    "modules": "module",
    "extensions": "extension",
    "extend": "extension",
    "extending": "extension",
    "extended": "extension",
    "certificates": "certificate",
    "cert": "certificate",
    "mentors": "mentor",
    "attempts": "attempt",
    "resubmit": "resubmission",
    "resubmitted": "resubmission",
    "resubmitting": "resubmission",
    "retake": "attempt",
    "retry": "attempt",
    "failing": "fail",
    "failed": "fail",
    "enrolled": "enrolment",
    "enroll": "enrolment",
    "enrollment": "enrolment",
    "enrol": "enrolment",
    "weeks": "week",
    "days": "day",
    "hours": "hour",
    "questions": "question",
    "employers": "employer",
    "verify": "verification",
    "verified": "verification",
    "expires": "expire",
    "expired": "expire",
    "expiry": "expire",
    "expiration": "expire",
    "issues": "issue",
    "problems": "problem",
    "videos": "video",
    "languages": "language",
    "topics": "topic",
    "scores": "score",
    "passing": "pass",
    "passed": "pass",
    "marks": "mark",
    "marked": "mark",
    "grading": "grade",
    "graded": "grade",
    "thursdays": "thursday",
    "ist": "india",
}


def normalize_tokens(text: str) -> list[str]:
    """Tokenize text, lowercase, normalize common inflections, and drop stopwords."""
    raw_tokens = re.findall(r"[a-z0-9/]+", text.lower())
    normalized: list[str] = []
    for tok in raw_tokens:
        tok = TOKEN_NORMALIZATIONS.get(tok, tok)
        if tok in STOPWORDS or len(tok) <= 1:
            continue
        normalized.append(tok)
    return normalized


class DeterministicCourseEngine:
    """Zero-dependency retrieval + rule-grounded QA engine over §1–§6."""

    mode = "grounded"

    def __init__(self, sections: dict[str, GuideSection]) -> None:
        self.sections = sections
        self._verify_fact_anchors()
        self._idf = self._compute_idf()

    def _verify_fact_anchors(self) -> None:
        for fact in ATOMIC_FACTS:
            if fact.section_id not in self.sections:
                raise ValueError(
                    f"Fact {fact.fact_id} references unknown section {fact.section_id}"
                )

    def _compute_idf(self) -> dict[str, float]:
        docs = [set(normalize_tokens(sec.text + " " + sec.title)) for sec in self.sections.values()]
        n_docs = len(docs)
        df: dict[str, int] = {}
        for doc in docs:
            for tok in doc:
                df[tok] = df.get(tok, 0) + 1
        return {
            tok: math.log((n_docs + 1) / (count + 1)) + 1.0
            for tok, count in df.items()
        }

    def _detect_out_of_scope(self, question: str) -> tuple[str, str] | None:
        lowered = question.lower().strip()
        for label, description, triggers in OUT_OF_SCOPE_RULES:
            for trigger in triggers:
                if " " in trigger:
                    if trigger in lowered:
                        if trigger in ("who marks", "who grades") and "name" not in lowered:
                            continue
                        return label, description
                else:
                    if re.search(rf"\b{re.escape(trigger)}\b", lowered):
                        if trigger == "free" and "feel free" in lowered:
                            continue
                        return label, description
        return None

    def _score_fact(self, question: str, q_tokens: list[str], fact: KnowledgeFact) -> float:
        lowered = question.lower()
        q_set = set(q_tokens)
        score = 0.0

        for phrase in fact.phrases:
            if phrase in lowered:
                score += 3.5

        fact_kw_norm = {
            normalize_tokens(kw)[0] if normalize_tokens(kw) else kw
            for kw in fact.keywords
        }
        for tok in q_set & fact_kw_norm:
            score += 1.2 * self._idf.get(tok, 1.0)

        stmt_tokens = set(normalize_tokens(fact.statement))
        for tok in q_set & stmt_tokens:
            score += 0.6 * self._idf.get(tok, 1.0)

        if fact.fact_id == "modules_order" and any(
            w in lowered for w in ("order", "skip", "sequence", "any order", "first module", "which module first")
        ):
            score += 2.5
        if fact.fact_id == "overview_language" and any(
            w in lowered for w in ("english", "language", "spanish", "french", "hindi", "german")
        ):
            score += 3.0
        if fact.fact_id == "certificate_expiry" and any(
            w in lowered for w in ("expire", "expiry", "expiration", "valid", "lifetime", "renew")
        ):
            score += 2.5
        if fact.fact_id == "access_after_end" and any(
            w in lowered for w in ("already ended", "ended yesterday", "expired", "missed the deadline", "after access")
        ):
            score += 2.5
        if fact.fact_id == "access_extension" and any(
            w in lowered for w in ("extension", "extend", "more time", "second", "ask for an extension", "request an extension")
        ):
            score += 2.5
        if fact.fact_id == "help_office_hours" and any(
            w in lowered for w in ("office", "thursday", "india", "live", "17:00", "18:00")
        ):
            score += 2.5
        if fact.fact_id == "help_technical_support" and any(
            w in lowered for w in ("video", "technical", "bug", "error", "play", "login", "support")
        ):
            score += 2.5

        return score

    def _detect_broad_section(self, question: str) -> list[str]:
        lowered = question.lower()
        broad_sections: list[str] = []
        if any(p in lowered for p in ("overview", "about the course", "tell me about the course", "course summary")):
            broad_sections.append("§1")
        if any(p in lowered for p in ("what are the modules", "list the modules", "all modules", "course modules", "curriculum")):
            broad_sections.append("§2")
        if any(p in lowered for p in ("how is the course assessed", "assessment", "grading", "how am i graded")):
            broad_sections.append("§3")
        if any(p in lowered for p in ("about the certificate", "certificate details")):
            broad_sections.append("§4")
        if any(p in lowered for p in ("access and extensions", "extension policy")):
            broad_sections.append("§5")
        if any(p in lowered for p in ("how do i get help", "getting help", "support options")):
            broad_sections.append("§6")
        return broad_sections

    def answer(
        self,
        question: str,
        proactive_alert: AccessStatus | None = None,
    ) -> AssistantResponse:
        """Answer a learner question deterministically using §1–§6 or decline."""
        oos = self._detect_out_of_scope(question)
        if oos is not None:
            _, description = oos
            return build_decline_response(question, description, proactive_alert, self.mode)

        lowered = question.lower().strip()
        q_tokens = normalize_tokens(question)
        if not q_tokens:
            return build_decline_response(
                question,
                "this question — please ask a specific question about the course",
                proactive_alert,
                self.mode,
            )

        broad_sections = self._detect_broad_section(question)
        scored: list[tuple[float, KnowledgeFact]] = [
            (self._score_fact(question, q_tokens, fact), fact)
            for fact in ATOMIC_FACTS
        ]
        scored.sort(key=lambda item: item[0], reverse=True)

        top_score = scored[0][0]
        min_threshold = 2.0

        selected_facts: list[KnowledgeFact] = []
        if broad_sections:
            for fact in ATOMIC_FACTS:
                if fact.section_id in broad_sections:
                    selected_facts.append(fact)

        if top_score >= min_threshold:
            cutoff = max(min_threshold, top_score * 0.58)
            for score, fact in scored:
                if score >= cutoff and fact not in selected_facts:
                    selected_facts.append(fact)
                if len(selected_facts) >= 5 and not broad_sections:
                    break

        if not selected_facts:
            return build_decline_response(question, "this topic", proactive_alert, self.mode)

        fact_order = {fact.fact_id: idx for idx, fact in enumerate(ATOMIC_FACTS)}
        selected_facts.sort(key=lambda f: fact_order[f.fact_id])

        extra_notes: list[str] = []
        if any(lang in lowered for lang in ("spanish", "french", "hindi", "german", "mandarin", "other language")):
            extra_notes.append(
                "Note: The guide only states that the course is taught in English (§1) and does not mention other languages."
            )
        if "second extension" in lowered or "another extension" in lowered or "more than one extension" in lowered:
            extra_notes.append(
                "Specifically, only one 4-week extension can be requested, and only before your access ends (§5)."
            )
        if "fail both" in lowered or "both attempts" in lowered or "fail twice" in lowered:
            extra_notes.append(
                "Note: The guide does not say what happens if both quiz attempts are failed, only that all six quizzes must be passed to receive the certificate (§3, §4)."
            )
        if re.search(r"\b(utc|gmt|est|pst|cdt|cet|london|new york|time zone|timezone)\b", lowered):
            extra_notes.append(
                "Note: The guide only states the schedule in India time (17:00 to 18:00 every Thursday) (§6)."
            )

        parts: list[str] = [fact.statement for fact in selected_facts]
        parts.extend(extra_notes)
        answer_text = " ".join(parts)

        citations: list[str] = []
        for fact in selected_facts:
            if fact.section_id not in citations:
                citations.append(fact.section_id)
        for sec_id in re.findall(r"§\d+", answer_text):
            if sec_id in self.sections and sec_id not in citations:
                citations.append(sec_id)
        citations.sort(key=lambda s: int(s.lstrip("§")))

        return AssistantResponse(
            question=question,
            answered=True,
            answer=answer_text,
            citations=citations,
            matched_sections=build_matched_sections(citations, self.sections),
            proactive_alert=proactive_alert,
            mode=self.mode,
        )
