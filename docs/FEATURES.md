# CampusConnect — Full Feature List

One login, six modules. Roles: **student** (default at registration), **staff** (mentor + teacher,
promoted by an admin), **admin** (full access everywhere, set via `.env`).

## 1. 🚗 Travel (Carpool)
- Offer a ride (source, destination, date, time, seats) / find a ride with a compatibility score
- Score = route 50% + time 30% + date 10% + seats 10%, with hard gates so a wrong-day ride never shows as "compatible" (see `backend/app/services/matching.py`)
- Request a seat → driver accepts/rejects → seat counts update automatically, can't overbook
- Cancel a ride or a request; rate the other person after a completed ride

## 2. 🔒 Student Voice
- Submit a complaint anonymously (login required only to stop spam — your identity is never stored with it, not even in the database)
- Get a one-time tracking code (`ANON-XXXX-XXXX-XXXX`) to check status later, with no login needed
- Admin changes status (Pending → Under Review → Resolved) and can leave a note
- Anonymous lecture feedback (1–5 stars across 4 aspects); free-text comments are hidden from admins until **3+ students** have responded for that course, to protect anonymity

## 3. 📚 Study
- Upload a lecture PDF → get a short summary, important points, and keywords
- Works with **zero setup**: a free, offline, rule-based summariser is the default
- Optional: set a Groq and/or Gemini API key for LLM-quality notes — tried in that order, and it silently falls back to the offline summariser if both fail or aren't set, so uploads never break

## 4. 🧑‍🏫 Mentoring (new)
- A student describes a difficulty (category: Cannot Code, Concept Not Clear, Project Help, Career Guidance, Personal, Other)
- **Auto-assigned**, no AI involved: whichever `staff` member currently has the fewest open requests gets it (simple, deterministic load-balancing)
- If no staff accounts exist yet, the request is marked "Unassigned" until an admin promotes someone or assigns it manually
- Staff see only the requests assigned to them, reply, and mark In Progress / Resolved
- Admin can see every request and manually (re)assign one (`POST /api/admin/mentoring/{id}/assign`)

## 5. 📘 Exams (new)
- A staff member creates an exam/assignment: subject, title, max marks, and an answer key
- Answer key can be **pasted as text**, or **extracted automatically from an uploaded PDF** (reuses the same safe PDF-text-extraction code as the Study module — no LLM involved, just text extraction)
- Staff enters marks per student by email; a student can only be graded once per exam (re-entering updates it)
- Students see their own marks for every exam they've been graded on, with the max marks, remarks, and the answer key to review against their own answers
- A staff member can only grade their own exams; this is enforced server-side (not just hidden in the UI)

## 6. 📄 Question Paper Repository (new)
- Any logged-in user (student, staff, or admin) can upload a past question paper as a PDF
- Organized into fixed "folders" by program: **MSc AI**, **MCA**, **MSc Data Science**, **MBA**, **Other**
- Files are validated (`.pdf` extension + real PDF magic bytes, 15 MB max) and stored directly in the database — no separate file storage service needed, works the same on SQLite or PostgreSQL
- Anyone logged in can browse a folder and open/download a paper
- Only the uploader (or an admin) can delete a paper they uploaded

## 7. 🛠 Admin (full access to everything)
- **Complaints**: view/filter by status, resolve, leave a note
- **Lecture feedback**: aggregated ratings per course, with the same k-anonymity rule
- **Users & roles** (new): promote/demote any user between student / staff / admin — the only place a role can change; nobody can self-select a role at registration
- **Mentoring** (new): see every mentoring request across the whole platform and who it's assigned to
- **System review** (new, see below): a one-click health check of the entire system

## 8. 🩺 "AI Review" — rule-based system health check (new)
Your sir asked for an "AI that checks if everything is working fine." Since this project
deliberately uses **no LLM** for this (per your instruction — only SQLite/Postgres, no AI model),
it's implemented as a classic **rule-based reviewer** (an "expert system"): a fixed battery of
deterministic checks run against the live database, each reporting pass / warn / fail with a
plain-English reason. Same input always gives the same output — no randomness, no API key, no
internet call, and it's easy to explain and defend in a viva ("here is exactly why it says what
it says", rather than "the AI said so").

Checks it runs (see `backend/app/services/review.py` — add a new rule by writing one function):
- **Anonymity schema** — confirms `complaints`/`feedback` tables still have no user-identifying column
- **Password hashing** — every stored password is a real bcrypt hash, never plain text
- **Carpool referential integrity** — no ride_request points at a deleted ride
- **Seat accounting** — no ride has gone negative on available seats (would mean a bug in the overbooking logic)
- **Question paper integrity** — every stored file still starts with a valid PDF header
- **Complaint response time** — warns if any complaint has sat Pending for 7+ days
- **Mentoring coverage** — warns if requests are unassigned because no staff exist yet
- **Mentoring response time** — warns if a request has been open 5+ days
- **Exams without marks** — flags an exam with an answer key but zero marks entered
- **Carpool rating uptake** — flags if rides are being completed but nobody is leaving ratings
- **Study module usage** — simple usage signal (how many PDFs have been summarised)

Run it from the Admin → System Review tab, or directly: `GET /api/admin/review` (admin only).

## Security notes carried over to every new module
- Every input is validated server-side (Pydantic), not just in the UI
- Ownership is checked on the server for every action (a staff member can't grade someone else's exam, a student can't delete someone else's paper) — enforced even if someone edits the frontend or calls the API directly
- "Not found" (404) is returned instead of "forbidden" (403) when hiding another person's data, so the API never confirms something exists that you're not allowed to see
- File uploads (exams-from-PDF, question papers) use the same magic-byte + size-limit validation as the Study module
- No role can ever be self-selected at registration or in any request body — only an admin can change a role, via one dedicated endpoint
