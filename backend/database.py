import asyncio
from typing import Callable, TypeVar

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from .config import settings
import logging

T = TypeVar("T")
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
)
logger = logging.getLogger("chatbotmvp.database")
#Config 
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dipendenze FastAPI"""
    db = SessionLocal()
    try:
        logger.debug("db open")
        yield db ## dependency con teardown
    finally:
        logger.debug("db close")
        db.close()


async def run_sync(func: Callable[..., T], *args) -> T:
    """Esegue operazioni sync nel thread pool per non bloccare l'event loop"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: func(*args))
