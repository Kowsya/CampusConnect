import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from .config import settings
from .database import Base, SessionLocal, engine
from .errors import DomainError
from .models import User
from .routers import admin, auth, carpool, exams, mentoring, papers, study, voice
from .security import hash_password

log = logging.getLogger("campusconnect")
logging.basicConfig(level=logging.INFO)


def bootstrap() -> None:
    Base.metadata.create_all(engine)  # no-op if you already ran sql/schema.sql
    if settings.admin_email and settings.admin_password:
        with SessionLocal() as db:
            if not db.scalar(select(User).where(User.email == settings.admin_email)):
                db.add(User(name="Administrator", email=settings.admin_email, role="admin",
                            password_hash=hash_password(settings.admin_password)))
                db.commit()
                log.info("Admin account created for %s", settings.admin_email)


app = FastAPI(
    title="CampusConnect API",
    docs_url=None if settings.is_prod else "/docs",   # no API explorer in production
    redoc_url=None, openapi_url=None if settings.is_prod else "/openapi.json",
)
bootstrap()

app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"], allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.exception_handler(DomainError)
async def domain_error(_: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    # Return field + message only (no echo of the raw input, no internals)
    errs = [{"field": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "Invalid input", "errors": errs})


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.exception("Unhandled error")  # stack trace goes to logs only
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/api/health")
def health():
    return {"status": "ok"}


for r in (auth.router, carpool.router, voice.router, study.router, admin.router,
         mentoring.router, exams.router, papers.router):
    app.include_router(r)
