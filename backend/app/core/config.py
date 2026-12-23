import os


class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./researchai.db")
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "hashing")  # hashing | sbert
    sbert_model: str = os.getenv("SBERT_MODEL", "all-MiniLM-L6-v2")
    http_timeout: float = float(os.getenv("HTTP_TIMEOUT", "20"))
    contact_email: str = os.getenv("CONTACT_EMAIL", "")  # OpenAlex polite pool (optional)
    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "*").split(",")


settings = Settings()
