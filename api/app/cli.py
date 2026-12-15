"""Command-line interface for the Course Guide Assistant."""

from __future__ import annotations

import argparse
from datetime import date
import sys

from app.config import load_settings
from app.engines.base import EngineUnavailableError
from app.services.assistant import CourseAssistant


def print_response(
    assistant: CourseAssistant,
    question: str,
    enrolment_date: date | None,
    extension_used: bool,
    mode: str | None,
    allow_fallback: bool | None,
) -> int:
    try:
        res = assistant.ask(
            question,
            enrolment_date=enrolment_date,
            extension_used=extension_used,
            mode=mode,
            allow_fallback=allow_fallback,
        )
    except EngineUnavailableError as exc:
        print(f"\nError: {exc}\n", file=sys.stderr)
        return 1

    print()
    print(f"Answer [{res.mode}]: {res.answer}")
    if res.citations:
        print(f"Citations: {', '.join(res.citations)}")
    else:
        print("Citations: none (out of scope)")
    if res.proactive_alert:
        print(f"[Access Check — {res.proactive_alert.urgency.upper()}] {res.proactive_alert.headline}")
        print(f"  {res.proactive_alert.guidance}")
    print()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ask questions about Data Literacy for Managers using only §1–§6."
    )
    parser.add_argument("question", nargs="*", help="Question to ask (omit for interactive mode)")
    parser.add_argument(
        "--mode",
        choices=("auto", "grounded", "gemini"),
        default=None,
        help="Engine mode override (defaults to ASSISTANT_MODE from .env).",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="Fail instead of falling back to deterministic mode if Gemini is unavailable.",
    )
    parser.add_argument(
        "--enrolment-date",
        type=date.fromisoformat,
        default=None,
        help="Optional enrolment date (YYYY-MM-DD) for proactive access deadline checks.",
    )
    parser.add_argument(
        "--extension-used",
        action="store_true",
        help="Set if the one-time 4-week extension has already been used.",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    assistant = CourseAssistant(settings)
    allow_fallback = False if args.no_fallback else None

    if args.question:
        return print_response(
            assistant,
            " ".join(args.question),
            args.enrolment_date,
            args.extension_used,
            args.mode,
            allow_fallback,
        )

    active_mode = assistant.resolve_target_mode(args.mode)
    print(f"Data Literacy for Managers — Course Guide Assistant (§1–§6) [mode={active_mode}]")
    print("Type a question, or 'quit' to exit.\n")
    while True:
        try:
            line = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.lower() in {"quit", "exit", "q"}:
            break
        print_response(
            assistant,
            line,
            args.enrolment_date,
            args.extension_used,
            args.mode,
            allow_fallback,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
