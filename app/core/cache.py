"""
Simple in-memory cache manager for price data.
Can be replaced with Redis later for production use.
"""

import json
import logging
from datetime import datetime, timedelta
from threading import Lock
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class SimpleCacheManager:
    """Cache manager simple en memoria para precios"""

    def __init__(self, default_ttl: int = 3600):  # 1 hora por defecto
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
        self.lock = Lock()

    def _get_cache_key(self, asset_id: str) -> str:
        """Generar clave de cache"""
        return f"price:{asset_id}"

    def _is_expired(self, cache_entry: Dict[str, Any]) -> bool:
        """Verificar si una entrada de cache ha expirado"""
        if "expires_at" not in cache_entry:
            return True

        return bool(datetime.utcnow() > cache_entry["expires_at"])

    async def get_cached_price(self, asset_id: str) -> Optional[Dict]:
        """Obtener precio desde cache (para queries rápidas)"""
        cache_key = self._get_cache_key(asset_id)

        with self.lock:
            if cache_key not in self.cache:
                return None

            cache_entry = self.cache[cache_key]

            # Verificar expiración
            if self._is_expired(cache_entry):
                del self.cache[cache_key]
                return None

            # Retornar datos del cache
            return cache_entry.get("data")

    async def set_cached_price(self, asset_id: str, price_data: Dict, ttl: Optional[int] = None):
        """Guardar precio en cache"""
        cache_key = self._get_cache_key(asset_id)
        ttl_seconds = ttl or self.default_ttl

        cache_entry = {
            "data": price_data,
            "expires_at": datetime.utcnow() + timedelta(seconds=ttl_seconds),
            "created_at": datetime.utcnow(),
        }

        with self.lock:
            self.cache[cache_key] = cache_entry

        logger.debug(f"Precio cacheado para {asset_id} con TTL {ttl_seconds}s")

    async def invalidate_price_cache(self, asset_id: str):
        """Invalidar cache después de actualizar precio en DB"""
        cache_key = self._get_cache_key(asset_id)

        with self.lock:
            if cache_key in self.cache:
                del self.cache[cache_key]
                logger.debug(f"Cache invalidado para {asset_id}")

    async def clear_expired_entries(self):
        """Limpiar entradas expiradas del cache"""
        with self.lock:
            expired_keys = [key for key, entry in self.cache.items() if self._is_expired(entry)]

            for key in expired_keys:
                del self.cache[key]

            if expired_keys:
                logger.debug(f"Limpiadas {len(expired_keys)} entradas expiradas del cache")

    async def get_cache_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas del cache"""
        with self.lock:
            total_entries = len(self.cache)
            expired_entries = sum(1 for entry in self.cache.values() if self._is_expired(entry))
            valid_entries = total_entries - expired_entries

            return {
                "total_entries": total_entries,
                "valid_entries": valid_entries,
                "expired_entries": expired_entries,
                "cache_size_mb": self._estimate_memory_usage(),
            }

    def _estimate_memory_usage(self) -> float:
        """Estimar uso de memoria del cache en MB"""
        try:
            # Estimación aproximada
            total_size = 0
            for key, entry in self.cache.items():
                # Tamaño de clave + datos + metadatos
                total_size += len(key.encode("utf-8"))
                total_size += len(json.dumps(entry).encode("utf-8"))

            return round(total_size / (1024 * 1024), 2)
        except Exception:
            return 0.0

    async def clear_all(self):
        """Limpiar todo el cache"""
        with self.lock:
            self.cache.clear()
            logger.info("Cache completamente limpiado")


# Alias para compatibilidad futura con Redis
PriceCacheManager = SimpleCacheManager
