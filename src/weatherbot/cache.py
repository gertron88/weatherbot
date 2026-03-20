"""
Caching layer for WeatherBot.
"""
import time
import hashlib
import json
from abc import ABC, abstractmethod
from typing import Optional, Any, Dict
from dataclasses import asdict

from .models import WeatherResult, ForecastResult


class ICache(ABC):
    """Cache interface."""
    
    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in cache with TTL (seconds)."""
        pass
    
    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        pass
    
    @abstractmethod
    def clear(self) -> None:
        """Clear all cached values."""
        pass


class MemoryCache(ICache):
    """In-memory cache implementation with TTL."""
    
    def __init__(self, max_entries: int = 1000):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._max_entries = max_entries
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        return time.time() > entry['expires_at']
    
    def _cleanup_expired(self) -> None:
        """Remove expired entries."""
        expired_keys = [
            key for key, entry in self._cache.items()
            if self._is_expired(entry)
        ]
        for key in expired_keys:
            del self._cache[key]
    
    def _evict_if_needed(self) -> None:
        """Evict oldest entries if cache is full."""
        if len(self._cache) >= self._max_entries:
            # Remove oldest entries (by insertion time)
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: x[1]['created_at']
            )
            # Remove 10% of entries
            to_remove = int(self._max_entries * 0.1)
            for key, _ in sorted_items[:to_remove]:
                del self._cache[key]
    
    def get(self, key: str) -> Optional[Any]:
        entry = self._cache.get(key)
        if entry is None:
            return None
        
        if self._is_expired(entry):
            del self._cache[key]
            return None
        
        return entry['value']
    
    def set(self, key: str, value: Any, ttl: int) -> None:
        self._cleanup_expired()
        self._evict_if_needed()
        
        now = time.time()
        self._cache[key] = {
            'value': value,
            'created_at': now,
            'expires_at': now + ttl
        }
    
    def delete(self, key: str) -> None:
        if key in self._cache:
            del self._cache[key]
    
    def clear(self) -> None:
        self._cache.clear()
    
    def size(self) -> int:
        """Return current cache size."""
        self._cleanup_expired()
        return len(self._cache)


def build_cache_key(
    provider: str,
    location: str,
    query_type: str,  # "current" or "forecast"
    unit_system: str,
    days: Optional[int] = None
) -> str:
    """Build a standardized cache key."""
    key_parts = f"{provider}|{location.lower().strip()}|{query_type}|{unit_system}"
    if days is not None:
        key_parts += f"|{days}"
    # Hash to ensure consistent key length
    return hashlib.md5(key_parts.encode()).hexdigest()
