import hashlib
import json
import re
import time
import logging

import redis.asyncio as aioredis

from ..config import settings

#Variabili metriche
_cache_hits = 0
_cache_misses = 0
_start_time = time.time()
logger = logging.getLogger("chatbotmvp.cache_service")

class CacheService:
    """Cache basata su Redis-backed"""

    def __init__(self) -> None:
        self.redis = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalizza testo per non avere problemi"""
        text = text.lower().strip()
        text = re.sub(r"[^\w\s]", "", text)
        return text

    @staticmethod
    def _build_key(question: str, pdf_ids: list[str] | None) -> str:
        """Hash SHA-256 della domanda normalizzata + pdf_ids ordinati + versione del modello"""
        normalized = CacheService._normalize(question)
        sorted_ids = sorted(pdf_ids) if pdf_ids else []
        payload = f"{normalized}|{'|'.join(sorted_ids)}|{settings.MODEL_VERSION}"
        return hashlib.sha256(payload.encode()).hexdigest()

    async def get(self, question: str, pdf_ids: list[str] | None) -> dict | None:
        """Controlla la cache per una risposta corrispondente. Restituisce dati memorizzati nella cache o vuoto"""
        global _cache_hits, _cache_misses

        key = self._build_key(question, pdf_ids)
        try:
            data = await self.redis.get(key)
        except Exception:
            _cache_misses += 1
            logger.warning("Errore _cache_misses ")
            return None

        if data:
            _cache_hits += 1
            return json.loads(data)

        _cache_misses += 1
        return None

    async def set(
        self,
        question: str,
        pdf_ids: list[str] | None,
        answer: str,
        sources: list[dict],
    ) -> None:
        """Memorizza una risposta nella cache con reverse index per pdf_id"""
        key = self._build_key(question, pdf_ids)
        payload = json.dumps({
            "answer": answer,
            "sources": sources,
            "timestamp": time.time(),
        })
        try:
            pipe = self.redis.pipeline()
            pipe.set(key, payload, ex=settings.CACHE_TTL)
            #Reverse index: per ogni pdf_id salvo la key associata cosi posso invalidare solo quelle
            if pdf_ids:
                for pid in pdf_ids:
                    index_key = f"pdf_index:{pid}"
                    pipe.sadd(index_key, key)
                    pipe.expire(index_key, settings.CACHE_TTL)
            await pipe.execute()
        except Exception:
            logger.warning("Errore scrittura cache")

    async def invalidate_for_pdf(self, pdf_id: str) -> None:
        """Invalida solo le entry di cache che referenziano questo pdf_id"""
        index_key = f"pdf_index:{pdf_id}"
        try:
            cache_keys = await self.redis.smembers(index_key)
            if cache_keys:
                pipe = self.redis.pipeline()
                for ck in cache_keys:
                    pipe.delete(ck)
                pipe.delete(index_key)
                await pipe.execute()
                logger.info(f"Invalidate {len(cache_keys)} cache entries per pdf_id={pdf_id}")
            else:
                await self.redis.delete(index_key)
        except Exception:
            logger.warning(f"Errore invalidazione cache per pdf_id={pdf_id}")

    async def invalidate_all(self) -> None:
        """Svuota tutta la cache"""
        try:
            await self.redis.flushdb()
        except Exception:
            logger.warning("Errore flush cache")

    async def get_stats(self) -> dict:
        """Restituisce le statistiche della cache"""
        total_entries = 0
        try:
            total_entries = await self.redis.dbsize()
        except Exception:
            pass  #Error

        return {
            "hits": _cache_hits,
            "misses": _cache_misses,
            "total_entries": total_entries,
            "uptime_seconds": int(time.time() - _start_time),
        }

    async def is_healthy(self) -> bool:
        """Check se Redis è attivo"""
        try:
            return await self.redis.ping()
        except Exception:
            return False

#Singleton (stesso pattern di _chroma_client in pdf_processor)
cache_service = CacheService()
