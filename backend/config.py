import os


class Settings:
    """Settaggio variabili d'ambiente"""

    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./data/vectors")
    PDF_STORAGE_DIR: str = os.getenv("PDF_STORAGE_DIR", "./data/pdfs")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/chatbotmvp.db")
    MODEL_VERSION: str = "mock-v1"
    CACHE_TTL: int = 3600  # 1 hour
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


settings = Settings()

#Directories per archiviazione
os.makedirs(settings.PDF_STORAGE_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
os.makedirs(os.path.dirname(settings.DATABASE_URL.replace("sqlite:///", "")), exist_ok=True)
