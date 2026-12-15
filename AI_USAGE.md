# AI Usage Note

## 1. Tools and Agents Used
- **Antigravity coding assistant (Gemini 4 Hydrogen)** inside the workspace was used to scaffold and implement:
  - The grounded Q&A engine (`api/app/guide.py`, `api/app/assistant.py`), the Proactive Access & Deadline Advisor (`api/app/deadline.py`), the CLI (`api/app/cli.py`), the FastAPI server (`api/app/main.py`), and the 16-case evaluation suite (`api/app/evaluate.py`).
  - The Tailwind v4 configuration and React + TypeScript UI (`ui/vite.config.ts`, `ui/src/App.tsx`, `ui/src/api.ts`, `ui/src/types.ts`).
  - Drafts of `BUSINESS.md`, `README.md`, and this note.

## 2. Prompts That Mattered Most
1. **Strict grounding & workspace constraints:** Providing the exact §1–§6 course guide text, explicit out-of-scope examples (price, refunds, university credit, mentors' names), and technical constraints (`ui/` using React + Tailwind utility classes only without custom CSS; `api/` structured for FastAPI + Uvicorn with `.env.example` and `requirements.txt` while leaving the pre-created `venv` untouched for manual dependency installation).
2. **Proactive learner guardrail ("Make it yours"):** Framing the single focused extension—an enrolment-date access-window advisor—around §5's irreversible rule (*"Extensions cannot be granted after access has ended"*).
3. **Evaluation-first verification:** Requiring at least 10 test questions including 3+ decline cases and running them end-to-end exposed subtle retrieval bugs immediately.

## 3. What the AI Got Wrong (and How It Was Caught)
Running the evaluation (`python -m app.evaluate`) and ESLint caught four concrete defects in the initial generated code:
1. **Substring timezone bug (`"est"` inside `"yesterday"`):** In `api/app/assistant.py`, checking `any(tz in lowered for tz in ("utc", "gmt", "est", ...))` matched `"yesterday"` in Q09 (*"My access already ended yesterday"*), appending an irrelevant India-time office-hours note (`§6`). Fixed by switching to regex word boundaries (`\b...\b`).
2. **Generic keyword boost overriding exact intent (Q08):** Asking *"How long do I have access after enrolling and how do I ask for an extension?"* matched `"after"` in `access_after_end` ahead of `access_extension`, omitting the 4-week Help-button instructions. Fixed by tightening phrase boosts so `access_after_end` only triggers on post-expiry phrases.
3. **Conceptual lesson question leaking module titles (Q16):** Asking *"Can you explain the difference between correlation and causation in detail?"* matched Module 4 (`§2`) instead of declining, because the out-of-scope rule only checked `"correlation vs causation"` rather than `"difference between correlation and causation"`. Fixed by expanding lesson-content refusal patterns.
4. **React 19 ESLint rule (`react-hooks/set-state-in-effect`):** `npm run lint` failed on calling `setAccessStatus(null)` synchronously inside `useEffect` in `ui/src/App.tsx`. Fixed by deriving `displayedAccessStatus` from `enrolmentDate` instead of clearing state inside the effect.

## 4. Parts Set Up / Maintained Manually
- Repository scaffolding and environment setup: `ui/package.json` Tailwind setup, `api/venv` virtual environment, and `api/.env.example` / `ui/.env.example` placeholders.
- Manual dependency installation (`pip install -r requirements.txt`) and running the FastAPI + Vite dev servers locally, plus final review of all code, tests, and written answers.
