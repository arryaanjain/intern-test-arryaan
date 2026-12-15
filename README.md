# Course Guide Assistant — *Data Literacy for Managers*

A grounded Q&A assistant, CLI, evaluation suite, FastAPI backend, and React + Tailwind UI that answers learner questions **strictly** using sections `§1`–`§6` of the course guide ([`api/data/course_guide.txt`](api/data/course_guide.txt)).

## What It Does
1. **Plain-language answers with inline citations:** Every claim cites the supporting section (e.g., `(§3)`) and returns the exact guide excerpt so learners can verify it.
2. **Refuses out-of-scope questions instead of guessing:** Explicitly declines questions not covered in `§1`–`§6` (such as course price, refunds, university credit, mentors' names, or detailed lesson explanations beyond module titles).
3. **Make it yours — Proactive Access & Deadline Advisor:** Detects time/urgency cues in questions (e.g., *"I enrolled 11 weeks ago"*) or an optional enrolment date in the UI/API to calculate the learner's 12-week deadline (`§5`) and alert them *before* the irreversible cutoff (*"Extensions cannot be granted after access has ended"*). Chosen because missing the `§5` extension window is the highest-impact, unrecoverable mistake a self-paced learner can make.

## Project Structure
- `api/` — FastAPI + Uvicorn backend, grounded QA engine (zero external deps required for `grounded` mode; optional Google Gemini `gemini` mode), CLI, and evaluation suite.
  - `api/data/course_guide.txt` — Verbatim course guide (`§1`–`§6`).
  - `api/app/config.py` — Central `.env` & runtime `Settings` loader (`grounded | gemini | auto`).
  - `api/app/domain/` — `guide.py` (section parser & atomic facts), `deadline.py` (Proactive Access & Deadline Advisor), `models.py` (shared response dataclasses).
  - `api/app/engines/` — `base.py` (`CourseEngine` protocol), `deterministic.py` (`DeterministicCourseEngine`), `gemini.py` (`GeminiCourseEngine`).
  - `api/app/services/assistant.py` — `CourseAssistant` orchestration & fallback router.
  - `api/app/main.py` — FastAPI app (`/health`, `/api/guide`, `/api/examples`, `/api/ask` with optional per-request `mode`, `/api/access-check`).
  - `api/app/cli.py` — Command-line runner (`--mode grounded|gemini|auto`, `--no-fallback`, `--enrolment-date`).
  - `api/app/evaluate.py` — 16-question evaluation suite (`--mode grounded|gemini|both|configured`).
- `ui/` — React + TypeScript + Vite + Tailwind v4 frontend (utility classes only, no custom CSS).
- `infra/` — Production Nginx site configs (`adam.blackwing.tech`, `adam-api.blackwing.tech`), `systemd` service (`adam-api.service`), and deployment commands ([`infra/README.md`](infra/README.md)).
- `BUSINESS.md` — One-page business note.
- `AI_USAGE.md` — Notes on AI tools, key prompts, bugs caught, and manual work.

## Running the CLI & Evaluation (works immediately with `api/venv`)
```bash
cd api

# Run the 16-question evaluation suite (deterministic grounded flow)
./venv/bin/python -m app.evaluate --mode grounded

# Evaluate Gemini flow strictly (or both flows side-by-side)
./venv/bin/python -m app.evaluate --mode gemini
./venv/bin/python -m app.evaluate --mode both

# Ask a single question from the command line (choose grounded or gemini)
./venv/bin/python -m app.cli --mode grounded "What score do I need to pass a quiz?"
./venv/bin/python -m app.cli --mode gemini --no-fallback "What score do I need to pass a quiz?"

# Interactive CLI mode with optional enrolment-date deadline tracking
./venv/bin/python -m app.cli --enrolment-date 2026-10-01
```

## Running the FastAPI Backend (`api/`)
Install the requirements into the existing virtual environment and start Uvicorn:
```bash
cd api
cp .env.example .env
./venv/bin/pip install -r requirements.txt
./venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Running the React + Tailwind UI (`ui/`)
```bash
cd ui
cp .env.example .env
npm install   # if node_modules is not already present
npm run dev
```
Then open the Vite URL (default `http://localhost:5173`).

## Evaluation Results
Running `python -m app.evaluate` executes **16 test cases** (11 covered questions spanning `§1`–`§6` plus proactive deadline detection, and 5 out-of-scope questions covering price, refunds, university credit, mentors' names, and lesson content):
- **Result:** `16/16 passed (100.0%)`
