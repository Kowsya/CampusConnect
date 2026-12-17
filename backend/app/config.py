"""All configuration comes from environment variables. Nothing secret lives in source code."""
import logging
import os
import secrets
from pathlib import Path

log = logging.getLogger("campusconnect")


def _load_dotenv() -> None:
    """Local-dev convenience: read backend/.env (KEY=VALUE per line). Real environment variables always win."""
    path = Path(__file__).resolve().parent.parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_dotenv()


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


class Settings:
    def __init__(self) -> None:
        self.env = _env("ENV", "development")
        self.is_prod = self.env == "production"
        self.database_url = _env("DATABASE_URL", "sqlite:///./campusconnect.db")

        secret = _env("JWT_SECRET")
        if not secret:
            if self.is_prod:
                raise RuntimeError("JWT_SECRET must be set when ENV=production")
            secret = secrets.token_urlsafe(48)
            log.warning("JWT_SECRET not set - using a random one (tokens reset on restart)")
        if self.is_prod and len(secret) < 32:
            raise RuntimeError("JWT_SECRET must be at least 32 characters")
        self.jwt_secret = secret
        self.jwt_minutes = int(_env("JWT_MINUTES", "60"))

        # Exact origins only - never "*" (see security checklist #5, insecure defaults)
        self.cors_origins = [o.strip() for o in _env("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

        self.admin_email = _env("ADMIN_EMAIL").lower()
        self.admin_password = _env("ADMIN_PASSWORD")

        # Optional LLM providers, tried in this order, first one with a key configured wins:
        #   1) Groq   2) Gemini   3) any custom OpenAI-compatible endpoint (LLM_*)
        # If NONE are configured (no keys at all), the app uses the free built-in extractive
        # summariser - the app works with zero AI provider setup.
        self.groq_api_key = _env("GROQ_API_KEY")
        self.groq_model = _env("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.groq_base_url = "https://api.groq.com/openai/v1"

        self.gemini_api_key = _env("GEMINI_API_KEY")
        self.gemini_model = _env("GEMINI_MODEL", "gemini-2.5-flash")
        self.gemini_base_url = "https://generativelanguage.googleapis.com/v1beta/openai"

        # Escape hatch: any other OpenAI-compatible endpoint (Hugging Face router, local vLLM, etc.)
        self.llm_base_url = _env("LLM_BASE_URL").rstrip("/")
        self.llm_api_key = _env("LLM_API_KEY")
        self.llm_model = _env("LLM_MODEL")

        self.max_pdf_bytes = int(_env("MAX_PDF_MB", "10")) * 1024 * 1024
        self.max_pdf_pages = int(_env("MAX_PDF_PAGES", "60"))


settings = Settings()
