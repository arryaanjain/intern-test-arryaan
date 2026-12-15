"""FastAPI application for the Data Literacy for Managers Course Assistant."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import load_settings
from app.domain.deadline import evaluate_access_window
from app.engines.base import EngineUnavailableError
from app.services.assistant import CourseAssistant


settings = load_settings()
assistant = CourseAssistant(settings)

app = FastAPI(
    title="Course Guide Assistant API",
    description="Answers learner questions strictly from the Data Literacy for Managers guide (§1–§6).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    enrolment_date: date | None = None
    extension_used: bool = False
    mode: Literal["auto", "grounded", "gemini"] | None = None


class AccessCheckRequest(BaseModel):
    enrolment_date: date
    extension_used: bool = False


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "mode": settings.assistant_mode,
        "gemini_configured": settings.gemini_configured,
        "available_modes": ["grounded", "gemini"],
    }


@app.get("/api/guide")
def get_guide() -> dict[str, object]:
    return {
        "course_title": "Data Literacy for Managers",
        "sections": [asdict(section) for section in assistant.sections.values()],
    }


@app.get("/api/examples")
def get_examples() -> dict[str, list[dict[str, str]]]:
    return {
        "examples": [
            {"label": "Quiz pass mark", "question": "What score do I need to pass each quiz, and how many attempts do I get?", "kind": "covered"},
            {"label": "Module order", "question": "Do I have to take the modules in order?", "kind": "covered"},
            {"label": "Final project", "question": "What is the final project and what happens if I fail it?", "kind": "covered"},
            {"label": "Certificate", "question": "When do I get my certificate and can employers verify it?", "kind": "covered"},
            {"label": "Extension deadline", "question": "I enrolled 11 weeks ago. Can I still request an extension?", "kind": "covered"},
            {"label": "Office hours & help", "question": "When are live office hours and how fast do mentors reply?", "kind": "covered"},
            {"label": "Course price (out of scope)", "question": "How much does the course cost?", "kind": "out_of_scope"},
            {"label": "Refund policy (out of scope)", "question": "Can I get a refund if I stop taking the course?", "kind": "out_of_scope"},
            {"label": "University credit (out of scope)", "question": "Does this course count toward university credit?", "kind": "out_of_scope"},
            {"label": "Mentor names (out of scope)", "question": "What are the mentors' names?", "kind": "out_of_scope"},
        ]
    }


@app.post("/api/ask")
def ask_question(payload: AskRequest) -> dict[str, object]:
    try:
        response = assistant.ask(
            payload.question,
            enrolment_date=payload.enrolment_date,
            extension_used=payload.extension_used,
            mode=payload.mode,
        )
    except EngineUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return response.to_dict()


@app.post("/api/access-check")
def check_access(payload: AccessCheckRequest) -> dict[str, object]:
    status = evaluate_access_window(
        enrolment_date=payload.enrolment_date,
        extension_used=payload.extension_used,
    )
    return asdict(status)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )
