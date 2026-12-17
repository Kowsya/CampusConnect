# CampusConnect — Smart Student Community Platform

**Developed by Kowsya Mutkundu**  
MSc Artificial Intelligence | Goa University

CampusConnect is a student-focused web platform that brings essential campus services into one place. It combines a React frontend with a FastAPI backend and supports a local SQLite setup, with PostgreSQL available for deployment.

## Features

- **Travel and carpooling:** students can offer rides, find suitable rides, and manage requests.
- **Student Voice:** anonymous complaints and lecture feedback with tracking and administrative review.
- **Study support:** upload lecture PDFs and generate summaries, key points, and keywords.
- **Mentoring:** route student support requests to available staff and manage responses.
- **Exams:** publish answer keys and marks so students can review their results.
- **Question Papers:** upload and access past papers organised by academic programme.
- **Administration:** manage users, roles, complaints, feedback, mentoring, and system reviews.

## Technology Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: Python, FastAPI
- Database: SQLite for local use; PostgreSQL supported
- Optional AI summarisation: Groq and Google Gemini, with a built-in extractive summariser fallback

## Project Structure

```text
CampusConnect/
├── backend/       # FastAPI application, services, routers and tests
├── frontend/      # React + Vite application
├── deploy/        # Deployment configuration
├── docs/          # Project documentation and report
├── .env.example   # Safe environment-variable template
└── README.md
```

## Run Locally

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

API documentation: `http://localhost:8000/docs`

### 2. Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Use the local URL printed by Vite in the terminal.

## Configuration and Security

Copy `.env.example` to the environment file location described in the project setup documentation. Generate a new random `JWT_SECRET` and set a strong administrator password before running the application. Keep real `.env` files, API keys, passwords, database files, virtual environments, and `node_modules` out of Git.

AI provider keys are optional; the built-in extractive summariser can be used without them.

## Testing

From the `backend` directory, install the development requirements and run:

```bash
pytest -q
```

## Documentation

See the `docs/` directory for feature details, setup instructions, architecture, deployment notes, security guidance, and the project report.

## Author

**Kowsya Mutkundu**  
MSc Artificial Intelligence, Goa University
