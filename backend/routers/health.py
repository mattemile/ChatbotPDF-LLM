#API per check 
import logging
from fastapi import APIRouter

from ..schemas import HealthResponse
from ..services.cache_service import cache_service as _cache
from ..services.pdf_processor import get_chroma_client

router = APIRouter(prefix="/api/v1", tags=["health"])
logger = logging.getLogger("chatbotmvp.health")


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check se rispondono Redis and ChromaDB."""
    redis_ok = await _cache.is_healthy()

    chroma_ok = False
    try:
        client = get_chroma_client()
        client.heartbeat()
        chroma_ok = True
    except Exception: logger.warning(f"Stato non attivo")

    status = "OK" if (redis_ok and chroma_ok) else "KO"

    return HealthResponse(status=status, redis=redis_ok, chromadb=chroma_ok)
