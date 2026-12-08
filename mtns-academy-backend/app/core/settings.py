from pathlib import Path

from pydantic import EmailStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # PROJECT
    PROJECT_NAME: str = "MTNS Academy Backend"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False
    ENVIRONMENT: str = "local"

    # DATABASE
    POSTGRES_HOST: str = ""
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = ""
    POSTGRES_PORT: int = 5432

    # SYNCRONOUS DATABASE URL
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ASYNCRONOUS DATABASE URL
    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # REDIS
    REDIS_URL: str = "redis://redis:6379/0"

    # SECURITY
    JWT_SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    TRUST_PROXY_HEADERS: bool = True

    MAX_ACTIVE_SESSIONS: int | None = None
    SESSION_CACHE_TTL_SECONDS: int = 60
    REFRESH_REPLAY_GRACE_SECONDS: int = 30

    SMS_PROVIDER: str = "log"
    SMS_API_KEY: str = ""
    SMS_SENDER_ID: str = "MTNS"
    SMS_BASE_URL: str = ""

    # WHATSAPP BUSINESS CLOUD API
    WHATSAPP_ENABLED: bool = False
    WHATSAPP_OTP_ENABLED: bool = False
    WHATSAPP_OTP_TEMPLATE_NAME: str = ""
    WHATSAPP_OTP_TEMPLATE_LANGUAGE: str = "en"
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = ""
    WHATSAPP_API_VERSION: str = "v23.0"
    WHATSAPP_VERIFY_TOKEN: str = ""
    META_APP_SECRET: str = ""
    NOTIFICATION_MAX_ATTEMPTS: int = 3
    NOTIFICATION_RETRY_AFTER_MINUTES: int = 2

    # PAYMENT_DEFAULT_PROVIDER: str = "fake"
    # SSLCZ_STORE_ID: str = ""
    # SSLCZ_STORE_PASSWORD: str = ""
    # SSLCZ_SANDBOX: bool = True
    # PAYMENT_SUCCESS_URL: str = "http://localhost:5173/payments/success"
    # PAYMENT_FAIL_URL: str = "http://localhost:5173/payments/failed"
    # PAYMENT_CANCEL_URL: str = "http://localhost:5173/payments/cancelled"
    # PAYMENT_IPN_URL: str = "http://localhost:8000/api/v1/public/payments/webhook/sslcommerz"
    # PAYMENT_STUCK_AFTER_MINUTES: int = 30

    REGISTER_RATE_LIMIT: int = 5
    REGISTER_RATE_WINDOW_SECONDS: int = 3600
    OTP_REQUEST_RATE_LIMIT: int = 5
    OTP_REQUEST_RATE_WINDOW_SECONDS: int = 900
    OTP_VERIFY_RATE_LIMIT: int = 10
    OTP_VERIFY_RATE_WINDOW_SECONDS: int = 900

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    @property
    def CORS_ORIGINS_LIST(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS]

    # FIRST SUPERUSER
    FIRST_SUPERUSER_EMAIL: EmailStr | None = None
    FIRST_SUPERUSER_PASSWORD: str | None = None
    FIRST_SUPERUSER_USERNAME: str = "admin"
    FIRST_SUPERUSER_PHONE_NUMBER: str = "+1234567890"

    # EMAIL (SMTP)
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: EmailStr | None = None
    SMTP_FROM_NAME: str = "MTNS Academy"
    EMAIL_ENCRYPTION_KEY: str = ""

    # FILE UPLOADS
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: list[str] = ["jpg", "jpeg", "png", "pdf", "doc", "docx"]

    # PAGINATION
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100


    # PAYMENT
    PAYMENT_DEFAULT_PROVIDER: str = "fake"

    SSLCZ_STORE_ID: str = ""
    SSLCZ_STORE_PASSWORD: str = ""
    SSLCZ_SANDBOX: bool = True

    PAYMENT_SUCCESS_URL: str = (
        "http://localhost:8000/api/v1/public/payments/callback/sslcommerz/success"
    )
    PAYMENT_FAIL_URL: str = (
        "http://localhost:8000/api/v1/public/payments/callback/sslcommerz/failed"
    )
    PAYMENT_CANCEL_URL: str = (
        "http://localhost:8000/api/v1/public/payments/callback/sslcommerz/cancelled"
    )
    PAYMENT_IPN_URL: str = (
        "http://localhost:8000/api/v1/public/payments/webhook/sslcommerz"
    )
    PAYMENT_FRONTEND_URL: str = "http://localhost:5173"
    PUBLIC_WEB_URL: str = "http://localhost:3000"

    PAYMENT_STUCK_AFTER_MINUTES: int = 30
    
settings = Settings()


