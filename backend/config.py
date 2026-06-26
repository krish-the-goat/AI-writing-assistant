import secrets
import logging
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


def _generate_secret_key() -> str:
    """Generate a cryptographically secure random key and warn the user."""
    key = secrets.token_urlsafe(64)
    logger.warning(
        "SECRET_KEY not set in environment — using an auto-generated key. "
        "Sessions will NOT survive server restarts. "
        "Set SECRET_KEY in your .env file for production."
    )
    return key


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_writer"
    SECRET_KEY: str = ""  # Will be auto-generated if not provided
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15  # 15 minutes
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # 7 days
    GEMINI_API_KEY: str = "your-gemini-api-key"

    # Environment
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    # SMTP Configuration
    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 465
    SMTP_USER: str = "your-email@gmail.com"
    SMTP_PASSWORD: str = "your-app-password"

    class Config:
        env_file = ".env"


settings = Settings()

# Auto-generate SECRET_KEY if not set
if not settings.SECRET_KEY:
    settings.SECRET_KEY = _generate_secret_key()

# Security Check: Prevent dangerous CORS origins in production
if settings.ENVIRONMENT == "production":
    dangerous_origins = ["localhost", "127.0.0.1", "*", "0.0.0.0"]
    if any(danger in settings.FRONTEND_URL for danger in dangerous_origins):
        raise ValueError(
            f"CRITICAL SECURITY ERROR: FRONTEND_URL ({settings.FRONTEND_URL}) "
            f"contains a dangerous or development origin while ENVIRONMENT is set to production."
        )
