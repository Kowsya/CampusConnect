# Decisions log (ADR-style) - add one entry per significant decision

| # | Decision | Why | Alternatives rejected |
|---|---|---|---|
| 1 | One monorepo, one login, three modules | Rubric wants one integrated platform | Three separate apps |
| 2 | Complaints/feedback have **no user column**; tracking code stored as SHA-256 | Strongest privacy story we can honestly make; DB dump can't link to a person | Store user_id and "hide" it in the UI (not anonymous to admins) |
| 3 | Login required to submit complaints (but not stored) | Stops bot spam; identity still not linked | Fully public form (spam) |
| 4 | Matching weights 50/30/10/10 **plus hard gates** | Evals showed weights alone accept unusable rides (precision 0.57 → 1.0) | Weights only |
| 5 | Extractive summariser by default; Groq → Gemini → extractive fallback chain | Free, offline, deterministic by default; two free-tier LLM options improve quality when a key exists, and neither being down ever breaks an upload | LLM-only (cost, outages, single point of failure), RAG/vector DB (over-engineering for MVP) |
| 6 | PDFs never written to disk | Removes a whole class of file-upload attacks and storage cost | Save to S3/disk |
| 7 | Frontend on HF **Static** Space, backend on Render, DB on Neon | HF Docker Spaces need a paid plan and only allow outbound ports 80/443/8080 (blocks Postgres 5432) | All-in-one Docker Space |
| 8 | HashRouter | Static hosting has no server-side route fallback | BrowserRouter |
| 9 | k-anonymity threshold (3) before showing feedback comments | A single response's text can identify a student | Always show |
| 10 | 404 instead of 403 for others' objects | Doesn't confirm that an id exists | 403 |
| 11 | JWT in sessionStorage | Simple on a cross-site static host | httpOnly cookie + CSRF (documented as future work) |

## Understanding-debt notes (2 paragraphs for future maintainers)
*(Ask your AI assistant to draft these with prompt P11.1, then edit them so they're truly yours.)*
