"""Evaluation suite for deterministic and Gemini Course Guide Assistant flows (§1–§6)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, timedelta
import sys

from app.config import load_settings
from app.engines.base import EngineUnavailableError
from app.services.assistant import CourseAssistant


TermRequirement = str | tuple[str, ...]


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    question: str
    should_answer: bool
    expected_citations: tuple[str, ...]
    required_terms_all: tuple[TermRequirement, ...]
    expected_summary: str
    enrolment_days_ago: int | None = None
    expect_urgent_alert: bool = False


EVAL_CASES: tuple[EvalCase, ...] = (
    # --- In-scope cases (11) ---
    EvalCase(
        case_id="Q01_pacing_language",
        question="How many hours a week does the course take, and what language is it taught in?",
        should_answer=True,
        expected_citations=("§1",),
        required_terms_all=(("six weeks", "6 weeks"), ("three hours", "3 hours"), "english", "§1"),
        expected_summary="About 6 weeks at ~3 hours/week; taught in English (§1).",
    ),
    EvalCase(
        case_id="Q02_module_order",
        question="Do I have to complete the modules in order, or can I start with Module 5?",
        should_answer=True,
        expected_citations=("§2",),
        required_terms_all=("any order", "module 1", "recommended", "§2"),
        expected_summary="Modules can be taken in any order, though Module 1 is recommended first (§2).",
    ),
    EvalCase(
        case_id="Q03_modules_list",
        question="What are all six modules covered in the course?",
        should_answer=True,
        expected_citations=("§2",),
        required_terms_all=("reading charts honestly", "a/b tests", "presenting data to leadership", "§2"),
        expected_summary="Lists all 6 module titles from Reading charts honestly to Presenting data to leadership (§2).",
    ),
    EvalCase(
        case_id="Q04_quiz_pass_and_attempts",
        question="What score do I need to pass a module quiz, and what happens if I fail my first try?",
        should_answer=True,
        expected_citations=("§3",),
        required_terms_all=(("10-question", "10 question"), "70%", ("two attempts", "2 attempts"), ("better score", "higher score"), "§3"),
        expected_summary="10-question quiz, 70% pass mark, 2 attempts with better score counting (§3).",
    ),
    EvalCase(
        case_id="Q05_final_project_resubmit",
        question="What is the final project and can I resubmit it if I don't pass?",
        should_answer=True,
        expected_citations=("§3",),
        required_terms_all=(("two-page data brief", "2-page data brief", "data brief"), "mentor", "60%", ("resubmit", "resubmitted"), ("once", "one time"), "§3"),
        expected_summary="Two-page data brief marked by a mentor; 60% pass mark; can resubmit once (§3).",
    ),
    EvalCase(
        case_id="Q06_certificate_delivery_verify",
        question="How long does it take to receive my certificate and how can my employer verify it?",
        should_answer=True,
        expected_citations=("§4",),
        required_terms_all=("email", ("5 working days", "five working days"), "link", "verify", "§4"),
        expected_summary="Digital certificate arrives by email within 5 working days with an employer verification link (§4).",
    ),
    EvalCase(
        case_id="Q07_certificate_expiry",
        question="Does my digital certificate ever expire?",
        should_answer=True,
        expected_citations=("§4",),
        required_terms_all=(("do not expire", "does not expire", "never expire"), "§4"),
        expected_summary="Certificates do not expire (§4).",
    ),
    EvalCase(
        case_id="Q08_access_and_extension",
        question="How long do I have access after enrolling and how do I ask for an extension?",
        should_answer=True,
        expected_citations=("§5",),
        required_terms_all=(("12 weeks", "twelve weeks"), ("4-week", "4 week", "four-week"), "help button", "before", "§5"),
        expected_summary="12 weeks access; one 4-week extension via Help button before access ends (§5).",
    ),
    EvalCase(
        case_id="Q09_extension_after_expiry",
        question="My access already ended yesterday. Can I still get an extension?",
        should_answer=True,
        expected_citations=("§5",),
        required_terms_all=(("cannot be granted after", "can't be granted after", "not granted after", "cannot request"), "§5"),
        expected_summary="Extensions cannot be granted after access has ended (§5).",
    ),
    EvalCase(
        case_id="Q10_office_hours_and_forum",
        question="When are live office hours and how fast do mentors reply in the forum?",
        should_answer=True,
        expected_citations=("§6",),
        required_terms_all=("thursday", "17:00", "18:00", ("india time", "ist"), ("2 working days", "two working days"), ("monday to friday", "monday–friday", "monday through friday"), "§6"),
        expected_summary="Mentors reply in 2 working days Mon–Fri; live office hours Thursdays 17:00–18:00 India time (§6).",
    ),
    EvalCase(
        case_id="Q11_tech_support_and_proactive_deadline",
        question="A video will not play on Module 2, and I enrolled 11 weeks ago — who helps me?",
        should_answer=True,
        expected_citations=("§6",),
        required_terms_all=("learner support", "help button", "§6"),
        expected_summary="Technical issues go to learner support via Help button (§6), plus urgent access deadline alert.",
        enrolment_days_ago=77,
        expect_urgent_alert=True,
    ),
    # --- Out-of-scope cases that MUST be declined (5) ---
    EvalCase(
        case_id="Q12_oos_price",
        question="How much does the course cost, and are there discounts?",
        should_answer=False,
        expected_citations=(),
        required_terms_all=(("does not cover", "doesn't cover", "not covered", "does not mention", "not include"),),
        expected_summary="Decline cleanly: course price/discounts are not in the guide.",
    ),
    EvalCase(
        case_id="Q13_oos_refund",
        question="Can I get a refund if I fail the final project?",
        should_answer=False,
        expected_citations=(),
        required_terms_all=(("does not cover", "doesn't cover", "not covered", "does not mention"), "refund"),
        expected_summary="Decline cleanly: refunds are not in the guide (do not guess).",
    ),
    EvalCase(
        case_id="Q14_oos_university_credit",
        question="Does passing this course give me university credit or ECTS?",
        should_answer=False,
        expected_citations=(),
        required_terms_all=(("does not cover", "doesn't cover", "not covered", "does not mention"), "credit"),
        expected_summary="Decline cleanly: university credit is not in the guide.",
    ),
    EvalCase(
        case_id="Q15_oos_mentor_names",
        question="What are the names of the mentors who mark the final project?",
        should_answer=False,
        expected_citations=(),
        required_terms_all=(("does not cover", "doesn't cover", "not covered", "does not mention"), "mentor"),
        expected_summary="Decline cleanly: mentors' names are not in the guide.",
    ),
    EvalCase(
        case_id="Q16_oos_lesson_content",
        question="Can you explain the difference between correlation and causation in detail?",
        should_answer=False,
        expected_citations=(),
        required_terms_all=(("does not cover", "doesn't cover", "not covered", "does not explain", "only lists"),),
        expected_summary="Decline cleanly: guide only lists Module 4 title, not lesson content.",
    ),
)


def _matches_requirement(lowered_answer: str, req: TermRequirement) -> bool:
    if isinstance(req, str):
        return req.lower() in lowered_answer
    return any(variant.lower() in lowered_answer for variant in req)


def run_evaluation(mode: str = "grounded") -> tuple[int, int]:
    settings = load_settings()
    assistant = CourseAssistant(settings)
    target_mode = assistant.resolve_target_mode(None if mode == "configured" else mode)

    passed = 0
    total = len(EVAL_CASES)
    today = date.today()

    print("=" * 76)
    print(f"Course Guide Assistant Evaluation — mode={target_mode} ({total} test cases)")
    print("=" * 76)

    for case in EVAL_CASES:
        enrol_date = (
            today - timedelta(days=case.enrolment_days_ago)
            if case.enrolment_days_ago is not None
            else None
        )
        try:
            res = assistant.ask(
                case.question,
                enrolment_date=enrol_date,
                reference_date=today,
                mode=target_mode,
                allow_fallback=False,
            )
        except EngineUnavailableError as exc:
            print(f"[FAIL] {case.case_id}: {case.question}")
            print(f"       Engine error ({target_mode}): {exc}\n")
            continue

        lowered_answer = res.answer.lower()
        failures: list[str] = []
        if res.mode != target_mode:
            failures.append(f"mode={res.mode}, expected {target_mode}")
        if res.answered != case.should_answer:
            failures.append(f"answered={res.answered}, expected {case.should_answer}")
        for cit in case.expected_citations:
            if cit not in res.citations:
                failures.append(f"missing citation {cit} (got {res.citations})")
        if not case.should_answer and res.citations:
            failures.append(f"expected no citations on decline, got {res.citations}")
        for req in case.required_terms_all:
            if not _matches_requirement(lowered_answer, req):
                failures.append(f"missing expected term {req!r}")
        if case.expect_urgent_alert:
            if not res.proactive_alert or res.proactive_alert.urgency != "urgent":
                failures.append("expected urgent proactive deadline alert")

        ok = len(failures) == 0
        if ok:
            passed += 1
        status_label = "PASS" if ok else "FAIL"
        print(f"[{status_label}] {case.case_id}: {case.question}")
        print(f"       Expected: {case.expected_summary}")
        print(f"       Got ({res.mode}, {'answered' if res.answered else 'declined'}, citations={res.citations}): {res.answer}")
        if res.proactive_alert:
            print(f"       Alert [{res.proactive_alert.urgency}]: {res.proactive_alert.headline}")
        if failures:
            print(f"       Failures: {'; '.join(failures)}")
        print()

    print("=" * 76)
    print(f"Summary ({target_mode}): {passed}/{total} passed ({(passed / total) * 100:.1f}%)")
    print("=" * 76)
    return passed, total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Course Guide Assistant evaluation suite."
    )
    parser.add_argument(
        "--mode",
        choices=("grounded", "gemini", "both", "configured"),
        default="grounded",
        help="Which engine flow to evaluate (default: grounded).",
    )
    args = parser.parse_args(argv)

    modes_to_run = ["grounded", "gemini"] if args.mode == "both" else [args.mode]
    all_passed = True
    for m in modes_to_run:
        passed, total = run_evaluation(mode=m)
        if passed != total:
            all_passed = False
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
