#API per info statistiche
import logging
from fastapi import APIRouter

from ..schemas import CacheStatsResponse
from ..services.cache_service import cache_service as _cache

router = APIRouter(prefix="/api/v1/cache", tags=["cache"])
logger = logging.getLogger("chatbotmvp.cache")

@router.get("/stats", response_model=CacheStatsResponse)
async def cache_stats():
    """Restituisce info statistiche della cache."""
    logger.debug(f"Info stats")
    stats = await _cache.get_stats()
    return CacheStatsResponse(**stats)
