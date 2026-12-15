# Business Note: Course Guide Assistant

## 1. Who is it for?
- **Learners:** Busy working managers in a self-paced course (*Data Literacy for Managers*, §1) studying across time zones, often on evenings or weekends when mentors are not replying (§6). It removes the wait for routine policy answers (quiz pass marks, certificate delivery, office hours) and prevents learners from missing the irreversible 12-week extension cutoff (§5).
- **Customers (Course Operators / Training Teams):** Removes repetitive Tier-1 policy tickets from learner support and mentors, freeing mentor capacity for high-value work like marking two-page data briefs (§3) and answering substantive data-literacy questions in the forum (§6).

## 2. Is it good enough?
Before releasing to real learners, an expanded evaluation (50–100 real paraphrased and adversarial questions) should demonstrate:
- **0% fabricated policy answers** on high-stakes facts (deadlines, extension cutoffs, pass marks, certificate rules).
- **≥95% accuracy on out-of-scope refusals** (price, refunds, university credit, mentor names, lesson explanations).
- **100% accurate section citations** (`§1`–`§6`) matching the claim made.

**Which mistake matters most:** A **false positive / hallucinated policy answer**—for example, telling a learner they can extend access after it expires (§5) or inventing a refund rule. A cautious refusal creates one support ticket; a wrong deadline answer can cost a learner their certificate.

## 3. What does it cost?
- **Deterministic grounded mode (default):** Negligible compute cost (~**\$0.0001** per answer; zero LLM token spend).
- **Optional Gemini synthesis mode** (assumption: `gemini-2.5-flash`-tier pricing at ~600 input tokens for guide + prompt and ~120 output tokens): roughly **\$0.0001–\$0.0004 per answer** (well under a penny per 10 questions).
- **Human comparison** (assumption: \$30/hour loaded support/mentor cost, 5 minutes per ticket to read, verify policy, and reply): **~\$2.50 per human answer**—roughly **5,000×–25,000×** higher cost, plus up to 2 working days of delay (§6).

## 4. What happens when it is wrong?
- **How we find out:** Every answer displays inline citations (`§3`) and verbatim guide text so learners can self-verify immediately. In production, we pair this with a one-click **"Flag answer / Contact support"** action (routing to the Help button workflow, §6) and weekly audits of flagged responses and out-of-scope queries.
- **What we do:** Update `course_guide.txt` if policy wording was ambiguous, add the failed question as a regression test in `evaluate.py` before fixing retrieval/refusal rules, and offer manual support review if a learner acted on an incorrect deadline answer.

## 5. What next? (Two-week roadmap)
1. **Week 1 — Real-query stress testing & escalation loop:** Collect 50–100 real learner questions to catch messy phrasing and edge cases, and wire a feedback/escalation button directly into the Help workflow.
2. **Week 2 — LMS enrolment-date integration:** Pull each learner's actual enrolment date automatically (replacing manual date entry in the prototype) to trigger proactive extension reminders at Week 10–11 before the §5 cutoff, and log frequent out-of-scope topics so the course team knows what to add to the guide.
