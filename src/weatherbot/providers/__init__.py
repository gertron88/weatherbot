"""
Base provider interface for WeatherBot.
"""
from abc import ABC, abstractmethod
from typing import Optional
from .models import WeatherResult, ForecastResult


class IWeatherProvider(ABC):
    """Interface for weather data providers."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass
    
    @abstractmethod
    async def fetch_current_weather(
        self,
        location: str,
        unit_system: str = "metric"
    ) -> WeatherResult:
        """
        Fetch current weather for a location.
        
        Args:
            location: Location string (city name, lat,lon, etc.)
            unit_system: "metric" or "imperial"
            
        Returns:
            WeatherResult with current conditions
            
        Raises:
            LocationNotFoundError: If location cannot be resolved
            ProviderError: For API errors, timeouts, etc.
        """
        pass
    
    @abstractmethod
    async def fetch_forecast(
        self,
        location: str,
        days: int = 3,
        unit_system: str = "metric"
    ) -> ForecastResult:
        """
        Fetch weather forecast for a location.
        
        Args:
            location: Location string (city name, lat,lon, etc.)
            days: Number of days to forecast
            unit_system: "metric" or "imperial"
            
        Returns:
            ForecastResult with forecast items
            
        Raises:
            LocationNotFoundError: If location cannot be resolved
            ProviderError: For API errors, timeouts, etc.
        """
        pass
    
    def is_available(self) -> bool:
        """Check if provider is available (for health checks)."""
        return True
