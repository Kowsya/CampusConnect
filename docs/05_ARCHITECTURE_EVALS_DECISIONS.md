# 05 - Architecture, evaluation (Ch.3 & Ch.4) and decisions

## 1. Architecture
```
                      CAMPUSCONNECT
   React + Vite + Tailwind  (pages/: Auth, Dashboard, Carpool, Voice, Study, Admin;  api.js = the only place that calls the backend)
                          │  JSON over HTTPS + Bearer JWT
   FastAPI  routers/  (thin: auth, carpool, voice, study, admin)
                          │  ONE call each
   services/  (deep modules - business rules live here)
      matching.py  carpool.py  complaints.py  pdf.py  summarizer.py  sanitize.py
                          │
   SQLAlchemy 2.0  ──►  PostgreSQL (Neon)          summarizer ──► Groq → Gemini → extractive (fallback chain)
```
**Deep vs shallow (slides):** `matching.score_ride()` is a small door into a big room (normalisation, fuzzy match, windows, gates). `summarizer.summarize()` hides extractive scoring, LLM prompting, JSON validation, compression and fallback. Routers know one function each - that is the test for "are we hiding complexity, or just spreading it across files?"

## 2. Evaluation-driven development - mapping the book chapters to this project
| Book concept | Where in CampusConnect |
|---|---|
| **Ch.3 - Exact evaluation: functional correctness** | Matcher labelled trips → precision/recall/accuracy (`eval_matcher`); unit tests are "unit-test-style" functional checks |
| **Ch.3 - Exact evaluation: lexical/similarity measurement** | Keyword coverage vs a reference keyword list (`reference_keyword_coverage`); fuzzy place similarity inside matching |
| **Ch.3 - AI as a judge** | `eval_judge()`: a second LLM scores faithfulness/coverage/clarity 1-5 (`--judge`). Caveat from the book: judges are biased/inconsistent → temperature 0, fixed prompt, spot-check by hand |
| **Ch.3 - Language-modelling metrics (perplexity, cross-entropy)** | Not used: we don't train a model. Mention in the report why they don't apply to an application built on a hosted model |
| **Ch.4 - Domain-specific capability** | Does it find the right ride? Does it capture the lecture's key terms? |
| **Ch.4 - Generation capability** | Faithfulness of summaries (no hallucinated claims) - judge score |
| **Ch.4 - Instruction-following capability** | `check_instructions`: ≤120-word summary, 3-7 points, ≤10 keywords, no HTML |
| **Ch.4 - Cost & latency** | p50/p95 latency, approx tokens; extractive = $0, Groq/Gemini free tiers = $0 up to their quota, then provider pricing |
| **Ch.4 - Model selection** | Extractive vs Groq vs Gemini run through the same eval; the app tries them in that order automatically and falls back if one is down or rate-limited |
| **Ch.4 - Evaluation pipeline** | `python -m evals.run_evals` → `last_report.json`; add more labelled cases as you find bugs, then re-run (iterate) |

**Slicing (Ch.4/B29):** the summariser eval now runs across three different lecture subjects (ML, History, Networking) in `evals/data/`, not just one - so a strong score on one subject can't hide a weak one. Run `python -m evals.run_evals` and check `summariser.aggregate.min_reference_keyword_coverage`, not just the mean.

**A real result from this build:** the first eval run gave matcher **precision 0.57** - rides 6 hours away, on the wrong date, or with zero seats still scored ≥ 50 because the other criteria added up. We turned route/date/time/seats into hard gates (weights only rank feasible rides). Precision → **1.00**, recall stayed **1.00**. That is exactly the "evaluate, then improve the system" loop.

**Thresholds to state in your report (suggested):** matcher precision ≥ 0.9 and recall ≥ 0.9; summariser instruction pass-rate = 100 %; keyword coverage ≥ 0.8; p95 latency < 3 s (extractive) / < 15 s (LLM).
Extend `CASES` with your own campus places (e.g. "Miramar", "Dona Paula", "Porvorim") - domain data is what makes the eval meaningful.

## 3. Tech choices in one line each
FastAPI (typed, auto-docs, strong AI-model support) · SQLAlchemy 2 (parameterised queries) · PostgreSQL (constraints, JSON) · React+Vite+Tailwind (fast, AI assistants know it well) · pypdf (pure Python, no system deps) · HashRouter (works on static hosting) · bcrypt + JWT · in-memory limiter (free single instance).

## 4. Scaling notes (what breaks first with 5,000 users)
1. Render free instance cold starts → paid instance or keep-alive. 2. In-memory rate limiter → Redis. 3. Synchronous LLM calls block a worker → background jobs (Celery/RQ) + polling. 4. Matching loads all rides ±1 day → add spatial/geo index or precomputed places. 5. Neon free limits → paid tier or self-host.
