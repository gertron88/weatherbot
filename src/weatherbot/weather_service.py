"""
Main Weather Service - orchestrates intent parsing and provider management.
"""
import logging
from typing import Optional

from .intent_parser import IntentParser, ParsedQuery
from .provider_manager import ProviderManager
from .cache import ICache, MemoryCache
from .config import Config
from .models import WeatherResult, ForecastResult, WeatherError


logger = logging.getLogger(__name__)


class WeatherService:
    """
    Main service for handling weather queries.
    
    Usage:
        service = WeatherService(Config.default())
        result = await service.query("weather in Paris")
    """
    
    def __init__(self, config: Config, cache: Optional[ICache] = None):
        self._config = config
        self._parser = IntentParser()
        self._cache = cache or MemoryCache(max_entries=config.cache.max_entries)
        self._manager = ProviderManager(config, self._cache)
    
    async def query(self, user_query: str) -> str:
        """
        Process a natural language weather query.
        
        Args:
            user_query: Natural language query (e.g., "weather in Paris tomorrow")
            
        Returns:
            Formatted response string suitable for chat
        """
        logger.info(f"Processing query: {user_query}")
        
        try:
            # Parse the query
            parsed = self._parser.parse(user_query)
            logger.debug(f"Parsed query: {parsed}")
            
            # Determine unit system
            unit_system = parsed.unit_hint
            if unit_system is None:
                unit_system = "imperial" if self._config.units.temperature == "F" else "metric"
            
            # Fetch appropriate data
            if parsed.query_type == "current":
                weather = await self._manager.get_current_weather(
                    parsed.location,
                    unit_system
                )
                return self._parser.format_response(parsed, weather_result=weather)
            
            else:  # forecast
                forecast = await self._manager.get_forecast(
                    parsed.location,
                    parsed.days or 3,
                    unit_system
                )
                return self._parser.format_response(parsed, forecast_result=forecast)
                
        except WeatherError as e:
            logger.warning(f"Weather error: {e}")
            if e.error_type == "invalid_location":
                return f"❌ I couldn't find '{e.message}'. Please check the location name and try again."
            else:
                return f"❌ Sorry, I couldn't fetch the weather right now. {e.message}"
        
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return "❌ An unexpected error occurred. Please try again later."
    
    async def get_current(
        self,
        location: str,
        unit_system: Optional[str] = None
    ) -> WeatherResult:
        """
        Get current weather for a location (programmatic API).
        
        Args:
            location: Location string
            unit_system: "metric" or "imperial"
            
        Returns:
            WeatherResult
        """
        return await self._manager.get_current_weather(location, unit_system)
    
    async def get_forecast(
        self,
        location: str,
        days: int = 3,
        unit_system: Optional[str] = None
    ) -> ForecastResult:
        """
        Get weather forecast for a location (programmatic API).
        
        Args:
            location: Location string
            days: Number of days
            unit_system: "metric" or "imperial"
            
        Returns:
            ForecastResult
        """
        return await self._manager.get_forecast(location, days, unit_system)
    
    async def close(self):
        """Clean up resources."""
        await self._manager.close_all()
