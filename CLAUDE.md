# CampusConnect - project rules for the AI coding assistant
(Copy this file to `.cursorrules` for Cursor, or `.clinerules` for Cline.)
Course idea: "The model does not carry the explanation with it. The system prompt, claude.md and git history are the only memory."

## What we are building
One web app, one login, three modules: Travel (carpool matcher), Student Voice (anonymous complaints + lecture feedback),
Study (PDF -> notes). Stack: React+Vite+Tailwind -> FastAPI -> PostgreSQL. AI: extractive summariser (default) or an optional
OpenAI-compatible LLM.

## Human decisions (do NOT change without asking me)
- Complaints/feedback tables never get a user column. The tracking code is stored only as a SHA-256 hash.
- Users register as `student` only; the admin comes from ADMIN_EMAIL/ADMIN_PASSWORD env vars. A single
  "staff" role (promoted by an admin, never self-selected) covers BOTH mentors and teachers - one role,
  kept deliberately simple rather than adding a 4th/5th role.
- Matching weights: route 50 / time 30 / date 10 / seats 10, plus hard gates (see services/matching.py).
- Study-module PDFs are processed in memory and never written to disk. Question-paper-repository PDFs are
  the opposite on purpose: they ARE meant to be kept and re-downloaded, stored as a BLOB in the same
  database (no separate file storage service).
- Mentoring auto-assignment is deterministic (least-loaded staff member) - no AI/randomness involved.
- The "AI Review" feature is a rule-based system-health checker (app/services/review.py), explicitly NOT
  an LLM - a fixed battery of deterministic checks over the live database. Do not quietly turn this into
  an LLM call; if asked for an LLM-based review, treat that as a new, separate feature to discuss first.

## Engineering principles (guardrails so decisions become automatic)
1. Deep modules: routers stay thin and call ONE service function; complexity is hidden inside services/.
2. TDD by risk: write the failing test for the business rule first (permissions, anonymity, seat counts).
3. Refactor only when tests are green. Never mix refactoring with behaviour changes.
4. Broken windows: no TODOs left behind, no dead code, no duplicated rules, no print() debugging.
5. Security defaults: parameterised queries via SQLAlchemy only; validate every input with pydantic; no secrets in code;
   CORS = explicit origins; generic error messages; owner checks on every resource; no dangerouslySetInnerHTML.
6. Before adding a dependency ask: is it maintained and secure? Pin the version.
7. After each change run `pytest`, then write 2-3 sentences on the design decision into docs/DECISIONS.md.
