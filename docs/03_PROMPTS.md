# 03 - Prompts: from your PPTs → CampusConnect

Use these in Claude Code / Cursor / Cline **in this order**. Start every session by pasting `CLAUDE.md` (the "only memory" the model has).
Each block shows the **original prompt from the slides** (📑) and the **CampusConnect version** (🎓).
The code in this zip follows these phases. Two prompts (P6.5 - fade-out and conditional textarea) are **practice exercises**: they are NOT in the shipped code, so you can run them yourself and log the result.
Rule from the decks: *AI writes the tactical code; you make the strategic decisions. After every prompt: run the app/tests, read the diff.*

## Do I need to actually run these in VS Code chat?
**No, not to get a working app** - the code in this zip already reflects what these prompts produce; you don't have to re-run them for the app to work. **Yes, run them if your viva/report needs to show real AI-assisted development** - your sir's question bank (A7, A26, A28, A30) explicitly asks for real prompts, real AI responses, and real git commits, not a zip file someone else built for you. So: for the demo, the app already runs. For the report and viva, go back and run a handful of these prompts yourself, in your own VS Code, so you have your own screenshots/commits/transcripts to show.

## How to run a prompt in VS Code chat
1. Open the AI chat panel in VS Code (GitHub Copilot Chat, Claude Code, Cursor, or Cline - whichever your sir approved). Open it with `Ctrl+Alt+I` (Copilot) or the extension's own icon in the sidebar.
2. **Attach context first, then paste the prompt.** In most chat panels you attach files by typing `#` followed by the filename (Copilot: `#matching.py`), or by dragging the file from the Explorer into the chat box, or clicking the 📎/"Add Context" button.
3. **Which files to select, per phase** (attach only what's relevant - don't dump the whole repo every time, that wastes context and gives worse answers):
   - **Phase 0 (Grill me):** no files - this is a conversation about requirements, before code exists.
   - **Phase 1-2 (scaffolding, database):** attach `CLAUDE.md` only, so the AI knows the project rules.
   - **Phase 3 (endpoints):** attach `CLAUDE.md` + the relevant router file (e.g. `app/routers/carpool.py`) + its matching service file (e.g. `app/services/carpool.py`).
   - **Phase 4 (validation/business logic):** attach the service file you're changing (e.g. `app/services/matching.py`) + its test file (`tests/test_matching.py`).
   - **Phase 5 (PDF/LLM pipeline):** attach `app/services/pdf.py` + `app/services/summarizer.py`.
   - **Phase 6-7 (frontend):** attach the specific `.jsx` page (e.g. `src/pages/Carpool.jsx`) + `src/api.js` + `src/ui.jsx` (shared components).
   - **Phase 8 (security):** attach `CLAUDE.md` + `docs/04_SECURITY_AUDIT.md` + whichever file you're auditing.
   - **Phase 9 (TDD/refactor):** attach the service file + its test file together, always both.
   - **Phase 10 (evals):** attach `evals/run_evals.py` + the service file being evaluated (e.g. `app/services/matching.py`).
4. Paste the 🎓 prompt text (not the 📑 original - that one is just there to show where the idea came from).
5. **After every response:** run the tests (`pytest -q` in the integrated terminal) before accepting the change. If tests fail, tell the AI what failed and let it fix it - don't hand-fix silently, that breaks the "AI wrote it" trail you need for A4/A8.
6. **Commit after each meaningful prompt** (`git add -A && git commit -m "short message"`) - this is what turns Phase 0-10 into the real git history your sir asks for in A7/A22/A30. Small commits, one prompt's worth of change each, not one giant commit at the end.

## When to run which phase
Run them roughly in this order over a few sessions, not all in one sitting - each phase builds on the previous one, and running tests between phases is what makes this "AI-assisted development" rather than "AI wrote it all in one shot":
1. **Before you touch this zip at all:** Phase 0 (Grill me) - do this fresh, in your own words, even though the app already exists. It's for your understanding and your report, not for the code.
2. **While exploring the existing code:** Phase 4 (validation), Phase 9 (TDD/refactor) - pick ONE service file, deliberately break something small, ask the AI to fix it with a test first. This gives you a real "AI wrote a test before the fix" story for A7.
3. **Before your report is due:** Phase 8 (security) prompts - run these against the actual code and see if the AI finds anything new; write down what it found vs what was already handled.
4. **Last, for the eval story:** Phase 10 prompts - re-run `evals/run_evals.py`, then ask the AI to explain any number that looks off, exactly like the real matching-gate story in this project.

---
## Phase 0 - Grill me (shared understanding before code)  · deck: "Broken Windows / Grill Me"
📑 *AI keeps questioning the developer, uncovering missing requirements, assumptions and ambiguities.*

🎓 **P0.1**
> I'm building CampusConnect: one student web platform with three modules - (1) a carpool matcher, (2) anonymous complaints + lecture feedback, (3) a lecture-PDF → short-notes assistant. Do NOT write code yet. Grill me: ask me ONE question at a time about missing requirements, assumptions, privacy edge-cases and scope until we have a shared understanding. Stop when you can write a one-page spec. Keep the MVP small.

🎓 **P0.2 (decisions only I make)**
> Summarise what we decided as: (a) what we WILL build, (b) what we will NOT build, (c) the 5 riskiest requirements (anonymity, permissions, seat counting, file upload, secrets). I will approve before any code.

---
## Phase 1 - Scaffolding · "Programming by intent"
📑 *"Set up new project with React Front (using Vite) and an Express back end. The back end should serve a REST API for to-do list and use an in-memory array to start. Configure the front-end to proxy API requests to the back end in development."*

🎓 **P1.1**
> Set up a monorepo with `frontend/` (React + Vite + Tailwind CSS, react-router HashRouter) and `backend/` (FastAPI). The backend should expose `GET /api/health` and use an in-memory list to start. Configure the Vite dev server to proxy `/api` to `http://localhost:8000`. Pin dependency versions. Use `pydantic` settings from environment variables - no secrets in code.

📑 *Tip: "provide additional context in your prompts to compensate for gaps in training"; test the model on your stack first.*
🎓 **P1.2**
> Before we continue: which FastAPI/SQLAlchemy 2.0/Pydantic v2 idioms will you use? Show me a 10-line example of a dependency-injected DB session and a Pydantic v2 validator so I can check you're not generating outdated patterns.

---
## Phase 2 - Database integration
📑 *"Integrate MongoDB into the express app using Mongoose. Create a to-do model with fields: title (string), completed (Boolean). Modify the GET/POST route to use the database instead of the in-memory array."*

🎓 **P2.1**
> Replace the in-memory list with PostgreSQL using SQLAlchemy 2.0 (`DATABASE_URL` from env, `pool_pre_ping`). Create models: `users(id,name,email unique,password_hash,role)`, `rides(driver_id,source,destination,ride_date,ride_time,available_seats,status)`, `ride_requests(ride_id,passenger_id,seats,status, UNIQUE(ride_id,passenger_id))`, `ratings`, `documents`, `summaries(summary, important_points JSON, keywords JSON)`.
> **IMPORTANT:** `complaints(category, description, status, tracking_hash, created_on DATE)` and `feedback(...)` must have NO user column - not user_id, email or IP. Also write `sql/schema.sql` with CHECK constraints.

---
## Phase 3 - Back-end endpoints, one at a time
📑 *"In the express app, add a GET /api/to-dos route that returns the list…", "Add a POST /api/to-dos route that accepts JSON body…"*

🎓 **P3.1 Auth**
> Add `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`. bcrypt hashes, JWT (HS256, 60-minute expiry, algorithm pinned on decode). Role is ALWAYS `student` on register. Login returns the same error for wrong password and unknown email.

🎓 **P3.2 Carpool endpoints**
> Add `POST /api/carpool/rides`, `GET /api/carpool/search`, `POST /api/carpool/rides/{id}/request`, `POST /api/carpool/requests/{id}/decision`, `POST /api/carpool/requests/{id}/cancel`, `POST /api/carpool/rides/{id}/cancel`, `GET /api/carpool/rides/mine`, `GET /api/carpool/requests/mine`, `POST /api/carpool/ratings`. Keep routers thin: each calls ONE function in `services/carpool.py`.

🎓 **P3.3 Voice endpoints**
> Add `POST /api/voice/complaints` (returns a random tracking code once; store only its SHA-256), `GET /api/voice/complaints/track/{code}`, `POST /api/voice/feedback`. The complaint service must never receive the user object.

📑 *"As your back end grows, ask AI to refactor: Refactor the Express routes into a separate router module."*
🎓 **P3.4**
> Refactor the routes into `routers/` (auth, carpool, voice, study, admin) and business rules into `services/`. Behaviour must not change - run the tests before and after.

---
## Phase 4 - Business logic & validation
📑 *"Add validation to the POST /api/to-dos route: reject if the title is empty or longer than 100 chars and return 400."*
📑 *"Add logic: when a to-do is marked complete, if all to-dos are complete, log 'All done'."*

🎓 **P4.1 Validation**
> Add Pydantic validation: seats 1-8, ratings 1-5, ride date not in the past, source ≠ destination, complaint 10-2000 chars, category from a fixed list, password 8-72 chars with letters and digits. Errors return 422 with field + message only (never echo raw input).

🎓 **P4.2 Business rule (the "all done" analogue)**
> When the driver accepts a request and `available_seats` reaches 0 set the ride status to `full`; when an accepted passenger cancels, give the seat back and reopen the ride. Overbooking must return 409. Use a row lock (`SELECT … FOR UPDATE`).

🎓 **P4.3 Matching (deep module)**
> Create `services/matching.py` with ONE public function `score_ride(query, ride) -> MatchResult`. Score = route 50% + time 30% + date 10% + seats 10%. Route similarity uses normalised text + fuzzy match for both ends of the trip. Hide all helpers inside the module.

---
## Phase 5 - Multi-step orchestration
📑 *"Some endpoints involve multiple steps like creating an entry in one table and then another or calling an external API - outline the sequence and let the AI draft it."*

🎓 **P5.1 PDF pipeline**
> `POST /api/study/upload` must: (1) rate-limit per user, (2) read at most 10 MB, (3) check `.pdf` extension AND `%PDF-` magic bytes, (4) extract text in memory with pypdf (max 60 pages, reject encrypted), (5) call `summarize(text)`, (6) save a `documents` row and a `summaries` row in one transaction, (7) return the notes. Never write the upload to disk. Implement `summarize()` with an extractive default and a provider chain (Groq, then Gemini, then any custom OpenAI-compatible endpoint) that falls back to extractive if every provider fails.

🎓 **P5.1b Provider fallback chain**
> Make the LLM path try multiple free providers in order (Groq first, then Gemini, then a custom OpenAI-compatible endpoint), all through the same request shape, and fall back to the extractive summariser only if every provider fails. One provider being down or rate-limited must never break an upload.

🎓 **P5.2 LLM prompt hygiene**
> Write the system prompt for the summariser so the lecture text is treated as untrusted data (prompt-injection safe), reply is strict JSON `{summary, important_points[3-7], keywords[≤10]}`, and it only uses facts from the text.

---
## Phase 6 - Front end from descriptions
📑 *"Create a React component called TO-DO list that takes a list of items and displays them. Each item should show its title and a checkbox…"*
📑 *"Create a Vue component for login form with inputs for username and password & emit an event with the form data on submit."*
📑 *"For the login form component, center it on the page and make the input fields larger with rounded borders."*

🎓 **P6.1**
> Create React components `Login` and `Register` (email, password, name) that call an `auth` context. Centre the card, rounded inputs, Tailwind classes. Validation hints under each field. Store the token in `sessionStorage`.

🎓 **P6.2 FindRide**
> Create a `FindRide` page with From / To / Date / Preferred time / Seats. On submit it calls `/api/carpool/search` and renders result cards showing "92% compatible", the breakdown (Route x/50, Time x/30 …) and a "Request seat" button.

📑 *"Style the to-do list component: use a flex column for the list, add some spacing, change text colour of completed items to gray and crossed out."*
🎓 **P6.3**
> Style ride cards with Tailwind: flex column list, spacing, green badge for ≥85% compatibility, amber otherwise; cancelled rides greyed out with line-through.

📑 *"Add code to fetch the to-do list from /api/to-dos when the component mounts and store it in state." / "when checkbox is toggled, send a POST to /api/to-do/[id]/complete and update the state."*
🎓 **P6.4**
> In `MyRides`, fetch `/api/carpool/rides/mine` and `/api/carpool/requests/mine` on mount. Accept/Reject buttons POST to `/api/carpool/requests/{id}/decision` and then refresh the state. Double-check that URLs and payloads exactly match the backend's schemas.

📑 *"When the user checks the 'complete' box… fade out that list item then remove it after 1 sec." / "Only show the notes text area if an 'add notes' checkbox is checked."*
🎓 **P6.5 (exercise - one UX behaviour per prompt; test after each)**
> When the driver accepts or rejects a pending request, fade the row out over 1 second (CSS transition) and then remove it from the pending list.
> In lecture feedback, show the "What can improve?" textarea only if the rating is 3 stars or lower.

---
## Phase 7 - Full-stack slice (ContactList/ContactForm → RideForm/RideList)
📑 *"In ContactList, fetch contacts from /api/contacts on mount. In ContactForm, on submit, send a POST to /api/contacts with form data, then update the list on success. The backend should return the new contact object and the frontend should append it without a full reload."*

🎓 **P7.1**
> In `OfferRide`, POST the form to `/api/carpool/rides`; the backend returns the new ride object (with `driver_name`) and the page confirms success. In `MyRides` append the new ride to the list without reloading.

---
## Phase 8 - Security hardening (deck: "Common security vulnerabilities in AI-generated code")
📑 *Hard-coded secrets: "If AI suggests API_key = 'ABC123…', treat it as a flag."*
🎓 **P8.1** > Scan the whole repo for hard-coded secrets, tokens, passwords, connection strings. Move each to environment variables, fail start-up in production if `JWT_SECRET` is missing or < 32 chars, and update `.env.example` and `.gitignore`.

📑 *SQL injection: "Modify this query to use parameters to prevent SQL injection."*
🎓 **P8.2** > List every place user input reaches the database. Confirm all use SQLAlchemy bound parameters / ORM filters; flag any f-string SQL. Add a test that sends `' OR 1=1 --` as a login e-mail and as a ride source.

📑 *XSS: "Add sanitization for user inputs to prevent XSS."*
🎓 **P8.3** > Add server-side sanitisation to every free-text field (complaint, feedback, ride places, names): strip `<script>`/`<style>` blocks and HTML tags and control characters. In React never use `dangerouslySetInnerHTML`. Add a test posting `<script>alert(1)</script>` in a complaint.

📑 *Authorization: "Ensure that only the owner of the resource can delete. Add checks for user ID." - then test.*
🎓 **P8.4** > For each endpoint list who may call it. Enforce: only the driver decides requests or cancels a ride; only the passenger cancels a request; only the owner reads a document; only `admin` reads `/api/admin/*`. Return 404 (not 403) for other people's objects. Write a test per rule.

📑 *Insecure defaults: HTTP, no SSL validation, CORS open to all.*
🎓 **P8.5** > Restrict CORS to the exact origins in `CORS_ORIGINS` (no `*`), allow only needed methods/headers, add `X-Content-Type-Options`, `Referrer-Policy`, `Cache-Control: no-store`, disable `/docs` when `ENV=production`, and use bcrypt (no MD5/SHA-1) for passwords.

📑 *Error handling revealing info.*
🎓 **P8.6** > Add global exception handlers: validation → field+message only; unexpected errors → `{"detail":"Internal server error"}` with the stack trace only in server logs.

📑 *Dependency management: "Is this library still maintained and secure?"*
🎓 **P8.7** > For each package in `requirements.txt` and `package.json`: is it maintained, is the pinned version current, any known CVEs? Suggest upgrades but do not change major versions without asking.

🎓 **P8.8 Anonymity attack (specific to our project)**
> Act as an attacker who is a database administrator. Given a full DB dump and the server logs, can you link a complaint to a student? List every correlation vector (timestamps, IDs, log lines, IP) and propose mitigations. (We already: no user column, hashed tracking code, date-only `created_on`, IP-based rate limit.)

---
## Phase 9 - TDD, refactoring, broken windows (decks: AI-Coding Ideas / Broken Windows)
📑 *The five test-priority questions: What business rule? What if it's wrong? Many edge cases? Do others depend on it? Does it touch external systems?*
🎓 **P9.1**
> For each service function answer the five questions and rank tests by risk. Write tests ONLY for the top-risk behaviours first: seat accounting, permissions, anonymity, upload validation, matching gates. Don't write a test per method.

📑 *TDD contract: "successful transfer" + "insufficient funds - neither account changes."*
🎓 **P9.2**
> Write these tests BEFORE the implementation: (1) accept when 1 seat left → seats 0 and ride `full`; (2) second accept on a full ride → 409 and nothing changes; (3) passenger cancels accepted request → seat returns; (4) `complaints` table has no user column.

📑 *"Are these modules actually hiding complexity, or have we merely distributed complexity across many files?"*
🎓 **P9.3 Deep-module review**
> Review `services/carpool.py`. Are the interfaces small, and is the complexity hidden? Show any place where a router must know about more than one service call. Propose (don't apply) a refactor.

📑 *Broken windows: TODOs, `return False` instead of meaningful errors, print debugging, duplicated business rules, no rollback.*
🎓 **P9.4 Broken-window sweep**
> Scan the repo for: TODO/FIXME, `print(`, dead code, unused imports, the same rule implemented in two places, functions that return `False` instead of raising a domain error, and DB writes without a transaction. Report first; fix one class at a time with tests green.

📑 *"Refactoring is not bug fixing - change structure, keep behaviour."*
🎓 **P9.5** > Refactor `matching.py` so each criterion (route, time, date, seats) is its own tiny pure function. All existing tests must pass unchanged. (Already done in this repo - run it to check the AI produces the same shape, or apply it to your own module.)

---
## Phase 10 - Evaluation-driven development (Philosophy deck + AI Engineering Ch.3 & 4)
📑 *"An AI application should start with a list of evaluation criteria: domain-specific capability, generation capability, instruction-following capability, cost and latency."*

🎓 **P10.1**
> Write `evals/run_evals.py` for CampusConnect using these criteria:
> • domain-specific: matcher precision/recall on 10 labelled trips; summariser keyword coverage against reference keywords;
> • generation: LLM-as-judge score (faithfulness, coverage, clarity 1-5) for the summary;
> • instruction following: summary ≤ 120 words, 3-7 points, ≤ 10 keywords, no HTML;
> • cost & latency: p50/p95 latency and approximate tokens.
> Print JSON.

🎓 **P10.2 Read the eval, fix the system** (this found a real bug in our matcher - precision 0.57 → 1.0)
> Here is the eval output: `<paste>`. Explain each false positive. Propose the smallest change to the scoring rules; add a failing unit test first, then fix.

🎓 **P10.3 Model selection (Ch.4)**
> Compare the extractive summariser and `<LLM model id>` on the eval set. Report quality, latency, and cost per 100 PDFs, and recommend which to deploy for a free-tier campus service.

---
## Phase 11 - Understanding debt (deck: "Building web applications with AI")
📑 *"Ask the model to explain its own design decisions - two paragraphs of architecture notes that future-you will need."*

🎓 **P11.1**
> Explain the design decisions in this repo as two paragraphs of architecture notes for someone joining next semester: why anonymous complaints store a hashed code, why matching has hard gates, why PDFs are never stored, and what would break first if 5,000 students used it. Add them to `docs/DECISIONS.md`.

🎓 **P11.2 Decision-fatigue guardrail**
> From now on, if a change touches auth, anonymity, seat accounting or file upload, STOP and ask me. Everything else you may decide, but list what you decided at the end of each reply.

---
## Prompt log template (rubric: "Documentation - AI prompts")
| # | Date | Tool | Prompt (paste) | What the AI produced | What I checked / changed | Tests run |
|---|---|---|---|---|---|---|
