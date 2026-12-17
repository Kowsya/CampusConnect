# 04 - Security: what is protected, and a checklist for your peer audit

Based on the deck "Common security vulnerabilities in AI-generated code" (25-33% of Copilot output in a 2023 study had potential weaknesses, so **review everything**).

## A. Risk table (deck's 7 categories + project-specific)
| # | Risk | How CampusConnect handles it | Where / test |
|---|---|---|---|
| 1 | Hard-coded secrets | Everything from env vars; production refuses to start without a ≥32-char `JWT_SECRET`; `.env` git-ignored | `config.py`, `.gitignore` |
| 2 | SQL injection | SQLAlchemy ORM only (bound parameters); no string-built SQL anywhere | `test_sql_injection_strings_are_treated_as_data` |
| 3 | XSS | Server strips `<script>/<style>`/tags/control chars from all free text; React escapes on output; no `dangerouslySetInnerHTML` | `services/sanitize.py`, `test_xss_is_stripped…` |
| 4 | Broken authn/authz | bcrypt; JWT with pinned algorithm + expiry; role read from DB not token; owner checks; 404 for others' objects; admin router guarded by dependency | `deps.py`, `test_students_cannot_reach_admin_routes`, `test_only_the_driver_can_decide`, `test_students_only_see_their_own_notes` |
| 5 | Insecure defaults | CORS = exact origins, limited methods/headers; `/docs` off in production; security headers; HTTPS on Render/HF; no MD5/SHA-1 for passwords (SHA-256 only for a *random 60-bit* tracking code) | `main.py`, `config.py` |
| 6 | Error leakage | Global handlers: validation → field+message; everything else → generic 500; stack traces only in logs | `test_errors_do_not_leak_internals` |
| 7 | Dependencies | Versions pinned; ask "is it maintained?" (P8.7); run `pip list --outdated`, `npm audit` before demo | `requirements.txt`, `package.json` |
| 8 | **Anonymity** | No user column in `complaints`/`feedback`; tracking code stored as SHA-256; date-only `created_on`; rate-limit keyed by IP not user; feedback comments hidden until ≥3 responses (k-anonymity) | `test_complaint_tables_have_no_user_link`, `test_feedback_validation_and_k_anonymity` |
| 9 | **File upload** | `.pdf` + `%PDF-` magic bytes, 10 MB bounded read, 60-page cap, encrypted PDFs refused, filename sanitised, processed in memory (never saved), rate-limited | `services/pdf.py`, `test_rejects_*`, `test_path_traversal…` |
| 10 | Prompt injection via PDF | LLM system prompt marks lecture text as untrusted data; output must be strict JSON and is validated; falls back to extractive | `summarizer.py` |
| 11 | Brute force / spam | Sliding-window limits on login, register, complaints, tracking lookups, uploads | `ratelimit.py`, `test_login_is_rate_limited` |
| 12 | Input abuse (`seats=-50`, `rating=999`) | Pydantic bounds on every numeric/text field | `test_input_validation`, rating test |
| 13 | Race conditions | Row lock when accepting/cancelling seats; UNIQUE(ride_id, passenger_id) | `services/carpool.py` |

## B. Known limitations - **write these in your report; auditors will find them**
1. **A DB administrator with server logs could still correlate** a complaint with a login *if* the platform logs request timing. We don't log user ids on complaint routes, but the host (Render) keeps access logs. True anonymity would need unauthenticated submission + CAPTCHA.
2. **Complaint text itself can identify the author** ("I, the only left-handed student in Lab 2…"). Warn users.
3. **Tokens live in `sessionStorage`** (XSS could read them). Alternative: httpOnly cookies + CSRF protection - more work on a cross-site static host.
4. **In-memory rate limiting** resets on restart and doesn't span multiple instances (fine for one free instance; use Redis to scale).
5. **Duplicate e-mail message** reveals that an address is registered (enumeration). Accepted trade-off for usability; login itself does not leak.
6. **No e-mail verification / password reset** in the MVP.
7. **Ratings** allow rating before the trip date.
8. **LLM provider sees lecture text** if you enable the LLM path - don't upload confidential material.
9. **Extractive summary quality** is limited on scanned/graphics-heavy PDFs (rejected if no text).

## C. Audit checklist for the group that reviews you
**Authentication**
- [ ] Can I register with `"role":"admin"` in the JSON? (should stay student)
- [ ] Do wrong-password and unknown-email give identical responses/timing?
- [ ] Is login rate-limited? Do expired/garbage/`alg:none` tokens fail?
**Authorization**
- [ ] As a student, `GET /api/admin/complaints` → 403?  - [ ] Change the id in `/api/study/documents/{id}` → 404?
- [ ] Decide/cancel someone else's request/ride → 404?  - [ ] Rate a ride I wasn't on → 403?
**Anonymity**
- [ ] `\d complaints` shows no user column?  - [ ] Any endpoint response or log line linking a user to a complaint?
- [ ] Can I guess a tracking code? (60 bits + rate limit)
**Uploads / PDFs**
- [ ] `.exe` renamed `.pdf` → rejected?  - [ ] 50 MB file → 413?  - [ ] Zip-bomb-like/huge-page PDF → capped?  - [ ] PDF containing "ignore previous instructions…" → notes unaffected?
**Input validation / XSS / SQLi**
- [ ] `seats=-50`, `rating=999`, 1 MB description, `<script>`, `' OR 1=1 --`, emoji/unicode edge cases.
**Secrets & config**
- [ ] `git log -p | grep -iE "secret|password|token|key"` clean?  - [ ] `/docs` and `/openapi.json` 404 in production?
- [ ] CORS reflects only the Space origin (`curl -H "Origin: https://evil.com" -i …`)?  - [ ] Debug off, generic 500s?
**Deployment**
- [ ] HTTPS everywhere?  - [ ] Neon string only in Render env?  - [ ] Admin password changed?

## D. Response-to-findings template
| Finding | Severity | Evidence | Fix (commit) | Test added | Status |
|---|---|---|---|---|---|

**Findings already caught during development (use as examples):** matcher accepted wrong-route/wrong-time rides at 70-90% (found by evals → hard gates); password field was being sanitised by the generic cleaner (would break logins with `<`) → excluded; keyword-generation dead code removed (broken window).
