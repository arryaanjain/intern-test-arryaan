"""Course guide loader and grounded atomic knowledge units."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


API_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_GUIDE_PATH = API_ROOT / "data" / "course_guide.txt"


@dataclass(frozen=True)
class GuideSection:
    """Represents one numbered section (§1..§6) from the course guide."""

    section_id: str  # e.g. "§3"
    title: str       # e.g. "Assessment"
    text: str        # Verbatim body text from course_guide.txt


@dataclass(frozen=True)
class KnowledgeFact:
    """An atomic plain-language fact anchored to a single guide section."""

    fact_id: str
    section_id: str
    statement: str
    keywords: tuple[str, ...]
    phrases: tuple[str, ...] = ()
    anti_keywords: tuple[str, ...] = ()


def load_course_guide(path: str | Path | None = None) -> tuple[str, dict[str, GuideSection]]:
    """Load and parse the course guide text file into ordered sections."""
    guide_path = Path(path) if path else DEFAULT_GUIDE_PATH
    if not guide_path.is_absolute():
        guide_path = API_ROOT / guide_path
    raw_text = guide_path.read_text(encoding="utf-8").strip()

    sections: dict[str, GuideSection] = {}
    blocks = re.split(r"\n\s*\n", raw_text)
    for block in blocks:
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if not lines:
            continue
        header_match = re.match(r"^(§\d+)\s+(.+)$", lines[0])
        if not header_match:
            continue
        section_id = header_match.group(1)
        title = header_match.group(2).strip()
        body = " ".join(lines[1:]).strip()
        sections[section_id] = GuideSection(section_id=section_id, title=title, text=body)

    if not sections:
        raise ValueError(f"No sections found in course guide at {guide_path}")

    return raw_text, sections


# Each fact states only what is explicitly written in the corresponding section.
ATOMIC_FACTS: tuple[KnowledgeFact, ...] = (
    KnowledgeFact(
        fact_id="overview_format",
        section_id="§1",
        statement=(
            "Data Literacy for Managers is a self-paced certificate course "
            "made up of six modules (§1)."
        ),
        keywords=("overview", "course", "self", "paced", "self-paced", "modules", "format", "literacy", "managers", "schedule", "cohort", "start"),
        phrases=("about the course", "what is this course", "how is the course structured", "self paced", "how many modules", "start date", "when does the course start"),
    ),
    KnowledgeFact(
        fact_id="overview_duration",
        section_id="§1",
        statement=(
            "Most learners finish in about six weeks by spending around "
            "three hours a week (§1)."
        ),
        keywords=("long", "finish", "complete", "duration", "weeks", "hours", "week", "time", "pace", "workload", "study", "commit", "commitment"),
        phrases=("how long does it take", "hours per week", "hours a week", "time commitment", "average time", "typically finish"),
    ),
    KnowledgeFact(
        fact_id="overview_language",
        section_id="§1",
        statement="The course is taught in English (§1).",
        keywords=("english", "language", "languages", "taught", "spanish", "french", "hindi", "german", "subtitle", "subtitles", "translated", "translation"),
        phrases=("what language", "taught in", "is it in english", "other languages"),
    ),
    KnowledgeFact(
        fact_id="modules_list",
        section_id="§2",
        statement=(
            "The six modules are: Module 1: Reading charts honestly; "
            "Module 2: Averages, medians and outliers; "
            "Module 3: Sampling and survey bias; "
            "Module 4: Correlation and causation; "
            "Module 5: A/B tests for decision makers; and "
            "Module 6: Presenting data to leadership (§2)."
        ),
        keywords=("module", "modules", "topics", "curriculum", "syllabus", "cover", "covers", "learn", "charts", "averages", "medians", "outliers", "sampling", "survey", "bias", "correlation", "causation", "ab", "a/b", "leadership", "presenting"),
        phrases=("what are the modules", "module list", "what topics", "what is module", "what does the course cover", "which modules"),
    ),
    KnowledgeFact(
        fact_id="modules_order",
        section_id="§2",
        statement=(
            "You can take the modules in any order, though Module 1 is "
            "recommended first (§2)."
        ),
        keywords=("order", "sequence", "skip", "prerequisite", "unlock", "locked", "module"),
        phrases=("any order", "in order", "skip module", "start with module", "take module", "do i have to", "recommended first", "which module first", "first module"),
    ),
    KnowledgeFact(
        fact_id="assessment_quiz_rules",
        section_id="§3",
        statement=(
            "Each module ends with a 10-question quiz with a 70% pass mark (§3)."
        ),
        keywords=("quiz", "quizzes", "questions", "test", "exam", "pass", "passing", "mark", "score", "grade", "70", "assessment", "assessments", "graded"),
        phrases=("pass mark", "passing score", "how many questions", "each module", "quiz score"),
    ),
    KnowledgeFact(
        fact_id="assessment_quiz_attempts",
        section_id="§3",
        statement=(
            "You get two attempts per quiz, and your better score counts (§3)."
        ),
        keywords=("attempt", "attempts", "retake", "retakes", "retry", "fail", "failed", "quiz", "quizzes", "score", "counts", "twice", "second"),
        phrases=("fail a quiz", "if i fail", "how many attempts", "retake a quiz", "better score", "highest score", "two attempts"),
    ),
    KnowledgeFact(
        fact_id="assessment_final_project",
        section_id="§3",
        statement=(
            "The course ends with a final project: a two-page data brief on a "
            "topic of your choice, marked by a mentor, with a 60% pass mark (§3)."
        ),
        keywords=("final", "project", "brief", "data", "page", "two-page", "topic", "choice", "mentor", "marked", "graded", "pass", "60", "assessment"),
        phrases=("final project", "data brief", "two page", "who marks", "pass mark for the final", "how is the project graded", "topic of my choice"),
    ),
    KnowledgeFact(
        fact_id="assessment_project_resubmit",
        section_id="§3",
        statement="If you fail the final project, you can resubmit it once (§3).",
        keywords=("resubmit", "resubmission", "fail", "failed", "final", "project", "retry", "retake", "second", "attempt"),
        phrases=("fail the final project", "resubmit the final project", "resubmit once", "redo the project"),
    ),
    KnowledgeFact(
        fact_id="certificate_requirements",
        section_id="§4",
        statement=(
            "A digital certificate is issued once you pass all six quizzes "
            "and the final project (§4)."
        ),
        keywords=("certificate", "certified", "digital", "paper", "printed", "issued", "earn", "receive", "get", "pass", "requirements"),
        phrases=("get a certificate", "earn the certificate", "certificate requirements", "how do i get my certificate", "paper certificate", "printed certificate"),
    ),
    KnowledgeFact(
        fact_id="certificate_delivery_verify",
        section_id="§4",
        statement=(
            "Your certificate arrives by email within 5 working days and "
            "includes a link that employers can use to verify it (§4)."
        ),
        keywords=("certificate", "email", "arrive", "arrives", "delivery", "working", "days", "5", "verify", "verification", "link", "employer", "employers", "check"),
        phrases=("how long does the certificate", "arrive by email", "verify the certificate", "employer verify", "5 working days", "when will i receive my certificate"),
    ),
    KnowledgeFact(
        fact_id="certificate_expiry",
        section_id="§4",
        statement="Certificates do not expire (§4).",
        keywords=("certificate", "expire", "expires", "expiry", "expiration", "valid", "validity", "lifetime", "renew", "renewal"),
        phrases=("do certificates expire", "how long is the certificate valid", "does my certificate expire"),
    ),
    KnowledgeFact(
        fact_id="access_duration",
        section_id="§5",
        statement=(
            "Enrolment gives you 12 weeks of access from your enrolment date (§5)."
        ),
        keywords=("access", "enrolment", "enrollment", "enrolled", "12", "weeks", "deadline", "expire", "expires", "end", "window", "long", "duration"),
        phrases=("how long do i have access", "access last", "12 weeks", "from enrolment", "when does access end", "how much time do i have"),
    ),
    KnowledgeFact(
        fact_id="access_extension",
        section_id="§5",
        statement=(
            "You can request one 4-week extension through the Help button on "
            "the course page before your access ends (§5)."
        ),
        keywords=("extension", "extend", "4", "weeks", "more", "time", "help", "button", "request", "deadline", "extra", "second"),
        phrases=("get an extension", "extend my access", "request an extension", "more time", "4 weeks", "second extension", "another extension"),
    ),
    KnowledgeFact(
        fact_id="access_after_end",
        section_id="§5",
        statement="Extensions cannot be granted after your access has ended (§5).",
        keywords=("ended", "expired", "missed", "late", "past", "extension", "extend", "access"),
        phrases=("after access has ended", "after my access ends", "after it ends", "access already ended", "access expired", "missed the deadline", "ended yesterday"),
    ),
    KnowledgeFact(
        fact_id="help_mentors_forum",
        section_id="§6",
        statement=(
            "Mentors answer questions in the course discussion forum within "
            "2 working days, Monday to Friday (§6)."
        ),
        keywords=("mentor", "mentors", "forum", "discussion", "question", "questions", "reply", "response", "working", "days", "monday", "friday", "weekend", "help", "stuck"),
        phrases=("ask a mentor", "discussion forum", "how fast do mentors", "reply time", "weekend", "contact a mentor"),
    ),
    KnowledgeFact(
        fact_id="help_office_hours",
        section_id="§6",
        statement=(
            "Live office hours run every Thursday from 17:00 to 18:00 India time (§6)."
        ),
        keywords=("live", "office", "hours", "thursday", "17:00", "18:00", "india", "ist", "timezone", "time", "session", "call", "webinar"),
        phrases=("office hours", "live session", "what time", "when are office hours", "india time"),
    ),
    KnowledgeFact(
        fact_id="help_technical_support",
        section_id="§6",
        statement=(
            "Technical problems, such as a video that will not play, go to "
            "learner support through the Help button (§6)."
        ),
        keywords=("technical", "problem", "problems", "issue", "issues", "bug", "error", "video", "play", "playing", "load", "loading", "support", "help", "button", "broken", "login"),
        phrases=("video will not play", "video won't play", "technical problem", "technical issue", "learner support", "help button", "not working"),
    ),
)
