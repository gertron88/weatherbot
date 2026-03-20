"""
Provider Manager - handles provider selection, fallback, and caching.
"""
import logging
from typing import List, Optional, Dict

from .providers import IWeatherProvider
from .providers.openmeteo import OpenMeteoProvider, LocationNotFoundError, ProviderError
from .providers.wttrin import WttrInProvider
from .models import WeatherResult, ForecastResult, WeatherError
from .cache import ICache, MemoryCache, build_cache_key
from .config import Config, ProviderConfig


logger = logging.getLogger(__name__)


class ProviderManager:
    """
    Manages multiple weather providers with automatic fallback.
    Handles caching and error classification.
    """
    
    def __init__(self, config: Config, cache: Optional[ICache] = None):
        self._config = config
        self._cache = cache or MemoryCache(max_entries=config.cache.max_entries)
        self._providers: Dict[str, IWeatherProvider] = {}
        
        # Initialize providers from config
        self._initialize_providers()
    
    def _initialize_providers(self) -> None:
        """Initialize provider instances from configuration."""
        provider_map = {
            "openmeteo": OpenMeteoProvider,
            "wttrin": WttrInProvider
        }
        
        for name in self._config.fallback_sequence:
            if name in self._config.providers:
                provider_class = provider_map.get(name)
                if provider_class:
                    self._providers[name] = provider_class(
                        self._config.providers[name]
                    )
                    logger.info(f"Initialized provider: {name}")
    
    async def get_current_weather(
        self,
        location: str,
        unit_system: Optional[str] = None
    ) -> WeatherResult:
        """
        Get current weather with fallback support.
        
        Args:
            location: Location string
            unit_system: "metric" or "imperial" (defaults to config)
            
        Returns:
            WeatherResult
            
        Raises:
            WeatherError: If all providers fail
        """
        unit = unit_system or (
            "imperial" if self._config.units.temperature == "F" else "metric"
        )
        
        for provider_name in self._config.fallback_sequence:
            provider = self._providers.get(provider_name)
            if not provider:
                continue
            
            # Check cache first
            cache_key = build_cache_key(provider_name, location, "current", unit)
            cached = self._cache.get(cache_key)
            if cached:
                logger.debug(f"Cache hit for {cache_key}")
                return cached
            
            # Try to fetch from provider
            try:
                logger.info(f"Fetching weather from {provider_name} for {location}")
                result = await provider.fetch_current_weather(location, unit)
                
                # Cache the result
                ttl = self._config.cache.current_weather_ttl
                self._cache.set(cache_key, result, ttl)
                
                return result
                
            except LocationNotFoundError as e:
                # Location not found - don't retry with other providers
                logger.warning(f"Location not found: {location}")
                raise WeatherError(
                    error_type="invalid_location",
                    message=str(e),
                    provider=provider_name,
                    retryable=False
                )
                
            except ProviderError as e:
                # Provider error - log and try next
                logger.warning(f"Provider {provider_name} failed: {e}")
                if not e.retryable:
                    # Non-retryable error, don't try other providers
                    raise WeatherError(
                        error_type="api_error",
                        message=str(e),
                        provider=provider_name,
                        retryable=False
                    )
                # Continue to next provider
                continue
                
            except Exception as e:
                # Unexpected error - log and try next
                logger.error(f"Unexpected error from {provider_name}: {e}")
                continue
        
        # All providers exhausted
        raise WeatherError(
            error_type="api_error",
            message="All weather providers failed",
            retryable=True
        )
    
    async def get_forecast(
        self,
        location: str,
        days: int = 3,
        unit_system: Optional[str] = None
    ) -> ForecastResult:
        """
        Get weather forecast with fallback support.
        
        Args:
            location: Location string
            days: Number of days to forecast
            unit_system: "metric" or "imperial"
            
        Returns:
            ForecastResult
            
        Raises:
            WeatherError: If all providers fail
        """
        unit = unit_system or (
            "imperial" if self._config.units.temperature == "F" else "metric"
        )
        
        for provider_name in self._config.fallback_sequence:
            provider = self._providers.get(provider_name)
            if not provider:
                continue
            
            # Check cache first
            cache_key = build_cache_key(provider_name, location, "forecast", unit, days)
            cached = self._cache.get(cache_key)
            if cached:
                logger.debug(f"Cache hit for {cache_key}")
                return cached
            
            # Try to fetch from provider
            try:
                logger.info(f"Fetching forecast from {provider_name} for {location}")
                result = await provider.fetch_forecast(location, days, unit)
                
                # Cache the result
                ttl = self._config.cache.forecast_ttl
                self._cache.set(cache_key, result, ttl)
                
                return result
                
            except LocationNotFoundError as e:
                logger.warning(f"Location not found: {location}")
                raise WeatherError(
                    error_type="invalid_location",
                    message=str(e),
                    provider=provider_name,
                    retryable=False
                )
                
            except ProviderError as e:
                logger.warning(f"Provider {provider_name} failed: {e}")
                if not e.retryable:
                    raise WeatherError(
                        error_type="api_error",
                        message=str(e),
                        provider=provider_name,
                        retryable=False
                    )
                continue
                
            except Exception as e:
                logger.error(f"Unexpected error from {provider_name}: {e}")
                continue
        
        # All providers exhausted
        raise WeatherError(
            error_type="api_error",
            message="All weather providers failed",
            retryable=True
        )
    
    async def close_all(self) -> None:
        """Close all provider connections."""
        for provider in self._providers.values():
            if hasattr(provider, 'close'):
                await provider.close()
