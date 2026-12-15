"""Proactive Access & Deadline Advisor grounded strictly in §1, §3, §5, and §6."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re


INITIAL_ACCESS_WEEKS = 12
EXTENSION_WEEKS = 4
TYPICAL_PACE_WEEKS = 6
TYPICAL_HOURS_PER_WEEK = 3
URGENT_WINDOW_DAYS = 14


@dataclass(frozen=True)
class AccessStatus:
    """Computed learner access window and proactive guidance."""

    enrolment_date: str | None
    reference_date: str
    initial_end_date: str | None
    extended_end_date: str | None
    effective_end_date: str | None
    days_remaining: int | None
    extension_used: bool
    extension_eligible: bool | None
    urgency: str  # "healthy" | "watch" | "urgent" | "expired"
    headline: str
    guidance: str
    citations: tuple[str, ...]


def evaluate_access_window(
    enrolment_date: date,
    extension_used: bool = False,
    reference_date: date | None = None,
) -> AccessStatus:
    """Compute access dates and grounded action guidance from an enrolment date."""
    today = reference_date or date.today()
    initial_end = enrolment_date + timedelta(weeks=INITIAL_ACCESS_WEEKS)
    extended_end = initial_end + timedelta(weeks=EXTENSION_WEEKS)
    effective_end = extended_end if extension_used else initial_end
    days_remaining = (effective_end - today).days

    if days_remaining < 0:
        return AccessStatus(
            enrolment_date=enrolment_date.isoformat(),
            reference_date=today.isoformat(),
            initial_end_date=initial_end.isoformat(),
            extended_end_date=extended_end.isoformat(),
            effective_end_date=effective_end.isoformat(),
            days_remaining=days_remaining,
            extension_used=extension_used,
            extension_eligible=False,
            urgency="expired",
            headline="Your access window has ended",
            guidance=(
                f"Your {'extended 16-week' if extension_used else '12-week'} access window ended on "
                f"{effective_end.isoformat()} ({abs(days_remaining)} day(s) ago). "
                "Extensions cannot be granted after access has ended (§5). "
                "If you believe there is a technical or account issue, reach out to learner support "
                "through the Help button (§6)."
            ),
            citations=("§5", "§6"),
        )

    if days_remaining <= URGENT_WINDOW_DAYS:
        if not extension_used:
            return AccessStatus(
                enrolment_date=enrolment_date.isoformat(),
                reference_date=today.isoformat(),
                initial_end_date=initial_end.isoformat(),
                extended_end_date=extended_end.isoformat(),
                effective_end_date=effective_end.isoformat(),
                days_remaining=days_remaining,
                extension_used=False,
                extension_eligible=True,
                urgency="urgent",
                headline=f"Access ends in {days_remaining} day(s) — request extension now if needed",
                guidance=(
                    f"Your 12-week access ends on {effective_end.isoformat()}. If you still need time "
                    "for quizzes or the two-page final project (which allows one resubmission if failed) (§3), "
                    "request your one-time 4-week extension via the Help button BEFORE your access ends—"
                    "extensions cannot be granted afterward (§5). Note that mentors answer forum questions "
                    "within 2 working days, Monday to Friday (§6)."
                ),
                citations=("§3", "§5", "§6"),
            )
        return AccessStatus(
            enrolment_date=enrolment_date.isoformat(),
            reference_date=today.isoformat(),
            initial_end_date=initial_end.isoformat(),
            extended_end_date=extended_end.isoformat(),
            effective_end_date=effective_end.isoformat(),
            days_remaining=days_remaining,
            extension_used=True,
            extension_eligible=False,
            urgency="urgent",
            headline=f"Final {days_remaining} day(s) of your extended access",
            guidance=(
                f"Your extended 4-week window ends on {effective_end.isoformat()}, and only one "
                "extension is available (§5). Prioritise passing all six 10-question quizzes (70% pass mark) "
                "and submitting your two-page final project (60% pass mark) (§3, §4)."
            ),
            citations=("§3", "§4", "§5"),
        )

    weeks_left = max(1, days_remaining // 7)
    if weeks_left <= 4:
        return AccessStatus(
            enrolment_date=enrolment_date.isoformat(),
            reference_date=today.isoformat(),
            initial_end_date=initial_end.isoformat(),
            extended_end_date=extended_end.isoformat(),
            effective_end_date=effective_end.isoformat(),
            days_remaining=days_remaining,
            extension_used=extension_used,
            extension_eligible=not extension_used,
            urgency="watch",
            headline=f"{days_remaining} days ({weeks_left} weeks) of access remaining",
            guidance=(
                f"Your access runs until {effective_end.isoformat()}. Most learners finish the six modules "
                f"in about {TYPICAL_PACE_WEEKS} weeks at ~{TYPICAL_HOURS_PER_WEEK} hours a week (§1). "
                + (
                    "Keep in mind you have one 4-week extension available via the Help button if requested "
                    "before your access ends (§5)."
                    if not extension_used
                    else "You have already used your one-time 4-week extension (§5)."
                )
            ),
            citations=("§1", "§5"),
        )

    return AccessStatus(
        enrolment_date=enrolment_date.isoformat(),
        reference_date=today.isoformat(),
        initial_end_date=initial_end.isoformat(),
        extended_end_date=extended_end.isoformat(),
        effective_end_date=effective_end.isoformat(),
        days_remaining=days_remaining,
        extension_used=extension_used,
        extension_eligible=not extension_used,
        urgency="healthy",
        headline=f"{days_remaining} days of access remaining (ends {effective_end.isoformat()})",
        guidance=(
            f"You have plenty of time in your {INITIAL_ACCESS_WEEKS}-week access window (§5). "
            f"At the typical pace of about {TYPICAL_HOURS_PER_WEEK} hours a week, most learners complete "
            f"all six modules in roughly {TYPICAL_PACE_WEEKS} weeks (§1)."
        ),
        citations=("§1", "§5"),
    )


def detect_timing_alert_from_question(
    question: str,
    enrolment_date: date | None = None,
    extension_used: bool = False,
    reference_date: date | None = None,
) -> AccessStatus | None:
    """Detect deadline proximity either from explicit enrolment_date or natural-language cues."""
    today = reference_date or date.today()
    if enrolment_date is not None:
        return evaluate_access_window(
            enrolment_date=enrolment_date,
            extension_used=extension_used,
            reference_date=today,
        )

    lowered = question.lower()

    weeks_ago_match = re.search(
        r"\b(?:enrolled|started|joined)\s+(\d+)\s+weeks?\s+ago\b", lowered
    )
    if weeks_ago_match:
        weeks_elapsed = int(weeks_ago_match.group(1))
        inferred_enrolment = today - timedelta(weeks=weeks_elapsed)
        status = evaluate_access_window(
            enrolment_date=inferred_enrolment,
            extension_used=extension_used,
            reference_date=today,
        )
        if status.urgency in ("urgent", "expired", "watch"):
            return status

    days_left_match = re.search(
        r"\b(?:access|course|deadline)\s+(?:ends|expires|runs out)\s+in\s+(\d+)\s+days?\b",
        lowered,
    )
    if days_left_match:
        days_left = int(days_left_match.group(1))
        inferred_enrolment = today + timedelta(days=days_left) - timedelta(weeks=INITIAL_ACCESS_WEEKS)
        return evaluate_access_window(
            enrolment_date=inferred_enrolment,
            extension_used=extension_used,
            reference_date=today,
        )

    if re.search(r"\b(?:access|course|deadline)\s+(?:ends|expires|is)\s+(?:tomorrow|today|this week|next week)\b", lowered):
        days_left = 1 if "tomorrow" in lowered else (0 if "today" in lowered else 5)
        inferred_enrolment = today + timedelta(days=days_left) - timedelta(weeks=INITIAL_ACCESS_WEEKS)
        return evaluate_access_window(
            enrolment_date=inferred_enrolment,
            extension_used=extension_used,
            reference_date=today,
        )

    iso_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lowered)
    if iso_match and any(w in lowered for w in ("enrol", "enroll", "start", "join", "access")):
        try:
            parsed_date = date.fromisoformat(iso_match.group(1))
            return evaluate_access_window(
                enrolment_date=parsed_date,
                extension_used=extension_used,
                reference_date=today,
            )
        except ValueError:
            pass

    return None
