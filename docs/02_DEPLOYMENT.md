# 02 - Free deployment (Hugging Face + Neon + Render)

## What I found when checking the current Hugging Face docs (important)
* **Static Spaces are free for everyone.** Docker and Gradio Spaces "run on compute and require a paid plan to create" (PRO for personal accounts).
* A Space can only make outbound connections on ports **80, 443 and 8080**. PostgreSQL uses **5432**, so a backend *inside* a Hugging Face Space cannot reach a normal Postgres server.
* Free Space disk is not persistent, and free Spaces go to sleep when unused.

So the all-in-one "Docker Space" plan needs a paid account **and** an HTTP-based database. The genuinely free design is:

```
Browser ──► Hugging Face STATIC Space (React build, free)
                │  HTTPS (fetch)
                ▼
          Render free Web Service (FastAPI, Docker)  ──► Neon free PostgreSQL
                                                    └──► optional LLM API
```

| Piece | Service | Cost | Caveat |
|---|---|---|---|
| Frontend | Hugging Face **Static Space** | Free | HashRouter is used so page refreshes work on static hosting |
| Backend | **Render** free web service | Free | Spins down after ~15 min idle; first request takes ~1 min (app shows a "waking up" banner). Filesystem is ephemeral - fine, we store no files |
| Database | **Neon** free Postgres | Free | Check Neon's current free-tier limits; keep the connection string secret |
| AI | built-in extractive summariser | Free | Optional LLM via any OpenAI-compatible API (its free quota may change) |

Other free/cheap options if Render doesn't work for you: Koyeb, Railway (trial credit), Google Cloud Run (free monthly quota, needs a card), PythonAnywhere (Flask/WSGI-oriented; more work for FastAPI). If your institution has a Hugging Face PRO/Team plan you can also run the API as a Docker Space - but you would then need a database reachable over port 443/8080.

## Step-by-step

### A. Database (Neon) - see `01_STEPS.md` Step 3B. You need the `DATABASE_URL`.

### B. Backend on Render
1. Push the project to GitHub (Step 10 in `01_STEPS.md`).
2. render.com → **New → Blueprint** → select your repo. It reads `render.yaml` (Docker, free plan, health check `/api/health`).
   *(Or: New → Web Service → Docker, root dir `backend`.)*
3. Fill in the prompted environment variables:
   * `DATABASE_URL` = Neon string
   * `ADMIN_EMAIL`, `ADMIN_PASSWORD` = your admin login
   * `CORS_ORIGINS` = `https://<your-hf-username>-campusconnect.hf.space` (**exact origin, no trailing slash**; put a placeholder now and fix it after step C)
   * `JWT_SECRET` is generated for you; `ENV=production` is preset (turns off `/docs`, enforces a strong secret)
   * optional: `GROQ_API_KEY`/`GROQ_MODEL` and/or `GEMINI_API_KEY`/`GEMINI_MODEL` (leave all blank to use the free extractive summariser)
4. Deploy. When it's live open `https://<service>.onrender.com/api/health` → `{"status":"ok"}`.

### C. Frontend on a Hugging Face Static Space
1. huggingface.co → **New Space** → name `campusconnect` → SDK **Static** → Public → Create.
2. Create a write token (Settings → Access Tokens) and log git in (`git config --global credential.helper store`; use the token as the password when prompted).
3. From the project root:
   ```bash
   ./deploy/deploy_frontend_to_hf.sh <hf-username> campusconnect https://<service>.onrender.com
   ```
   (It builds with `VITE_API_URL`, copies `dist/` into the Space repo and pushes. On Windows run the same commands by hand in Git Bash, or: `cd frontend; $env:VITE_API_URL="https://…"; npm run build`, then copy `dist/*` and `deploy/hf-space/README.md` into a clone of your Space and `git push`.)
4. Open `https://<hf-username>-campusconnect.hf.space`.
5. Go back to Render → set `CORS_ORIGINS` to that exact URL → redeploy.

### D. Smoke test the live site
Register → offer ride → complaint → upload PDF. If the login says "Cannot reach the server", wait ~1 min for Render to wake up. If the browser console shows a CORS error, `CORS_ORIGINS` doesn't match the Space URL exactly.

### E. Keep-alive (optional)
Free Render services sleep; before a demo open `/api/health` a minute early. (External uptime pingers exist but are a workaround, not a supported fix.)

## Production checklist
- [ ] `ENV=production` on Render  - [ ] `JWT_SECRET` ≥ 32 chars  - [ ] `CORS_ORIGINS` is one exact origin
- [ ] `/docs` returns 404 in production  - [ ] no secrets in git history (`git log -p | grep -i secret`)
- [ ] admin password changed from the example  - [ ] Neon connection string only lives in Render env vars
