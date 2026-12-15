"""Central runtime configuration for the Course Guide Assistant."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Literal


AssistantMode = Literal["grounded", "gemini", "auto"]
BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_file(env_path: Path) -> None:
    """Load key=value pairs from .env without overriding existing process env vars."""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_host: str
    app_port: int
    cors_origins: tuple[str, ...]
    course_guide_path: str | None
    assistant_mode: str
    gemini_api_key: str
    gemini_model: str
    gemini_base_url: str
    gemini_timeout_seconds: float
    gemini_fallback_to_grounded: bool

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)


def load_settings(env_path: Path | None = None) -> Settings:
    """Load .env (if present) and construct immutable runtime Settings."""
    _load_dotenv_file(env_path or (BASE_DIR / ".env"))

    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,https://adam.blackwing.tech",
    )
    cors_origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())

    raw_mode = os.getenv("ASSISTANT_MODE", "grounded").strip().lower()
    if raw_mode == "llm":
        raw_mode = "gemini"
    if raw_mode not in {"grounded", "gemini", "auto"}:
        raw_mode = "grounded"

    return Settings(
        app_host=os.getenv("APP_HOST", "127.0.0.1").strip(),
        app_port=int(os.getenv("APP_PORT", "8000")),
        cors_origins=cors_origins,
        course_guide_path=(os.getenv("COURSE_GUIDE_PATH") or "").strip() or None,
        assistant_mode=raw_mode,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        gemini_base_url=os.getenv(
            "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
        ).strip().rstrip("/"),
        gemini_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "15.0")),
        gemini_fallback_to_grounded=_parse_bool(
            os.getenv("GEMINI_FALLBACK_TO_GROUNDED"), default=True
        ),
    )
