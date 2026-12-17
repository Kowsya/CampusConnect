# 01 - Every step, in order

## Step 0 - Install once
Python 3.11+, Node 20+, Git, VS Code, PostgreSQL 15+ (or skip local Postgres and use Neon from the start - see Step 3B).
VS Code extensions (it will suggest them): Python, Pylance, Tailwind CSS IntelliSense, PostgreSQL, REST Client.

## Step 1 - Open the project
Unzip → `File > Open Folder…` → `campusconnect/`. Read `CLAUDE.md` (the rules you give your AI assistant).

## Step 2 - Backend environment
```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```
VS Code: `Ctrl+Shift+P → Python: Select Interpreter → backend/.venv`.

## Step 3A - PostgreSQL on your own machine
Open a terminal and start `psql` as the superuser (`sudo -u postgres psql` on Linux, "SQL Shell (psql)" on Windows, `psql postgres` on macOS):
```sql
CREATE USER campus_user WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE campusconnect OWNER campus_user;
\c campusconnect
GRANT ALL ON SCHEMA public TO campus_user;      -- needed on PostgreSQL 15+
\q
```
Create the tables (optional - the app also creates them on start-up):
```bash
psql "postgresql://campus_user:choose-a-strong-password@localhost:5432/campusconnect" -f sql/schema.sql
```
Verify:
```sql
\dt                                              -- 9 tables: users, rides, ride_requests, ratings, complaints, feedback, documents, summaries
\d complaints                                    -- PROOF OF ANONYMITY: there is no user column
```
Copy `.env.example` (project root) to `backend/.env` and fill in:
```
DATABASE_URL=postgresql://campus_user:choose-a-strong-password@localhost:5432/campusconnect
JWT_SECRET=<python -c "import secrets;print(secrets.token_urlsafe(48))">
ADMIN_EMAIL=you@yourcampus.edu
ADMIN_PASSWORD=<a strong password, 8+ chars with digits>
CORS_ORIGINS=http://localhost:5173
```
The admin account is created automatically on the first start.

## Step 3B - PostgreSQL in the cloud (Neon, free) - use this for deployment
1. Sign up at neon.com → **Create project** (name `campusconnect`, pick the region closest to you).
2. Dashboard → **Connect** → copy the connection string (looks like `postgresql://user:pass@ep-xxxx.region.aws.neon.tech/neondb?sslmode=require`).
3. Neon **SQL Editor** → paste the contents of `backend/sql/schema.sql` → **Run**. Check with `SELECT table_name FROM information_schema.tables WHERE table_schema='public';`
4. Put the string in `DATABASE_URL`. (If you get an error about `channel_binding`, delete `&channel_binding=require` from the string.)
Keep the string secret - it is a password. Never commit it.

## Step 3C - Where is my data actually stored? (login info, complaints, everything)

**If you're using SQLite (default, no `DATABASE_URL` set, or `DATABASE_URL=sqlite:///./campusconnect.db`):**
Everything lives in ONE file: `backend/campusconnect.db`. To look inside it:
- Easiest: install the **SQLite Viewer** extension in VS Code (search "SQLite Viewer" in Extensions), then click `backend/campusconnect.db` in the file explorer - it opens as browsable tables.
- Or from the terminal: `python -m sqlite3 backend/campusconnect.db` then `.tables` (list tables), `SELECT * FROM users;` (see registered accounts - passwords are bcrypt hashes, not plain text), `.quit` to exit.

**If you're using local PostgreSQL:**
```powershell
psql "postgresql://campus_user:choose-a-strong-password@localhost:5432/campusconnect"
```
Then inside `psql`: `\dt` (list all 12 tables), `SELECT * FROM users;` (logins), `SELECT * FROM complaints;` (proof there's no user column), `SELECT * FROM mentor_requests;` (new Mentoring table), `\q` to quit.
Or visually: install the **PostgreSQL** VS Code extension (already in the recommended list), click the elephant icon in the sidebar, add a connection with `localhost` / port `5432` / your `campus_user` credentials, and browse tables by clicking through the tree.

**If you're using Neon (cloud Postgres):**
Go to https://console.neon.tech → your project → **Tables** (or the **SQL Editor**) in the left sidebar - you can browse every table and run `SELECT * FROM users;` directly in the browser, no terminal needed.

**Important for your viva:** open the `users` table and show that `password_hash` is a long bcrypt string, never the real password. Then open `complaints` and show it has NO column linking back to a user - that's your anonymity proof (question bank A9/B23 area, and the whole "Student Voice" privacy story).

## Step 4 - Run the tests (TDD safety net)
```bash
pytest -q          # expect: 70 passed
```
Each test maps to a **risk**, not a function: seat overbooking, non-owner access, anonymity (no user column), XSS stripping, upload validation, rate limits.

## Step 5 - Run the evaluations (AI Engineering Ch.3 & 4)
```bash
python -m evals.run_evals
```
Prints matcher precision/recall, summariser instruction-following, keyword coverage and latency. Put this JSON in your report. Details in `05_ARCHITECTURE_EVALS_DECISIONS.md`.

## Step 6 - Start the API
```bash
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000/docs (interactive API explorer - disabled automatically when `ENV=production`).
VS Code alternative: Run and Debug → **Backend: FastAPI (uvicorn)**.

## Step 7 - Start the frontend
```bash
cd ../frontend
npm install
npm run dev              # http://localhost:5173  (Vite proxies /api → localhost:8000)
```

## Step 8 - Walk through the app (your demo script)
1. Register two students (two browser windows / one normal + one private).
2. Student A: **Travel → Offer a ride** (Panaji → Goa University, tomorrow, 08:15, 2 seats).
3. Student B: **Find a ride** (panjim → goa university, 08:00). See the % compatibility + breakdown → **Request seat**.
4. Student A: **My rides & requests → Accept**. Seats drop to 1. Both can rate each other.
5. Student B: **Voice → Submit complaint** → save the `ANON-XXXX-XXXX-XXXX` code → **Track a complaint**.
6. Log in as the admin (`ADMIN_EMAIL`) → **Admin** → change the status → student re-checks the tracking code.
7. **Voice → Lecture feedback** ×3 → Admin → Lecture feedback (comments appear only after 3 responses).
8. **Study → Upload PDF** → summary, points, keywords. **My notes** shows history.
9. Log in as admin → **Admin → Users & roles** → promote Student A to `staff` (this makes them a mentor/teacher).
10. Student B: **Mentoring** → describe a difficulty ("Cannot Code") → it auto-assigns to Student A (now staff).
11. Log out, log in as Student A → **Mentoring** → see the request, reply, mark Resolved → Student B sees the reply.
12. Student A (staff) → **Exams** → create an exam, paste an answer key (or upload a PDF instead) → enter a mark for Student B by email.
13. Student B → **Exams** → see the mark and the answer key.
14. Any logged-in user → **Papers** → pick a folder (e.g. "MSc AI") → upload a PDF → open/download it.
15. Admin → **System Review** → run it and show the pass/warn checklist - this is the "AI Review" feature, explained in `docs/FEATURES.md`.

## Step 9 - (Optional) turn on an LLM for better summaries
The app works completely without this step - no key at all = the free built-in extractive
summariser (offline, $0, always available). This step only makes notes richer if you want it.

The app tries providers **in this order**: **Groq → Gemini → extractive**. If Groq fails or has no
key, it automatically tries Gemini next. If both fail (or neither is set), it falls back to
extractive - the upload never errors out, whatever happens.

**Get a free Groq key** (fast, generous free tier):
1. Go to https://console.groq.com → sign in → **API Keys** → **Create API Key**.
2. Copy the key (starts with `gsk_...`).

**Get a free Gemini key** (Google AI Studio):
1. Go to https://aistudio.google.com/apikey → sign in with a Google account → **Create API key**.
2. Copy the key.

Add whichever you have (both is fine) to `backend/.env`:
```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=xxxxxxxxxxxxxxxxxxxx
GEMINI_MODEL=gemini-2.5-flash
```
Restart the backend (`Ctrl+C` then `uvicorn app.main:app --reload --port 8000` again) so it picks up the new `.env` values.
Upload a PDF and check the `provider` field in the response: `extractive`, `llm:groq:llama-3.3-70b-versatile`, or `llm:gemini:gemini-2.5-flash` tells you which one actually ran.

Re-run `python -m evals.run_evals --judge` to compare extractive vs LLM quality (Ch.4 "model selection").
To check how well the AI judge agrees with a real human (question bank B23), run:
```powershell
python -m evals.validate_judge
```
It shows you each lecture and its generated notes, asks you to score them 1-5, then compares your score to the AI judge's score and saves the result to `evals/judge_validation_report.json`.

## Step 10 - Git
```bash
git init && git add . && git commit -m "CampusConnect v1"
git remote add origin https://github.com/<you>/campusconnect.git && git push -u origin main
```
`.gitignore` already excludes `.env`, databases and `node_modules`. Before every push run `git diff --cached | grep -iE "password|secret|token|api_key"`.

## Step 11 - Deploy → follow `02_DEPLOYMENT.md`
## Step 12 - Peer security audit → `04_SECURITY_AUDIT.md`;  write fixes into `docs/DECISIONS` (rubric: "Response to findings")
