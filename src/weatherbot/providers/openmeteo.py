"""
Open-Meteo weather provider implementation.
Free weather API with no API key required.
https://open-meteo.com/
"""
import asyncio
from typing import Dict, Any, Optional, Tuple
import aiohttp

from . import IWeatherProvider
from ..models import WeatherResult, ForecastResult, ForecastItem
from ..config import ProviderConfig


WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Heavy freezing rain",
    71: "Slight snow fall", 73: "Moderate snow fall", 75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
}


class LocationNotFoundError(Exception):
    """Raised when location cannot be resolved."""
    pass


class ProviderError(Exception):
    """Raised when provider API fails."""
    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class OpenMeteoProvider(IWeatherProvider):
    """Open-Meteo weather provider."""
    
    def __init__(self, config: ProviderConfig):
        self._config = config
        self._session: Optional[aiohttp.ClientSession] = None
    
    @property
    def name(self) -> str:
        return "openmeteo"
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._config.timeout_seconds)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def _geocode_location(self, location: str) -> Tuple[float, float]:
        """Convert location name to latitude/longitude."""
        session = await self._get_session()
        
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {
            "name": location,
            "count": 1,
            "language": "en",
            "format": "json"
        }
        
        try:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise ProviderError(f"Geocoding API returned {response.status}")
                
                data = await response.json()
                results = data.get("results", [])
                
                if not results:
                    raise LocationNotFoundError(f"Location not found: {location}")
                
                return results[0]["latitude"], results[0]["longitude"]
        
        except asyncio.TimeoutError:
            raise ProviderError("Geocoding request timed out", retryable=True)
        except aiohttp.ClientError as e:
            raise ProviderError(f"Geocoding request failed: {e}", retryable=True)
    
    def _weather_code_to_condition(self, code: int) -> str:
        """Convert WMO weather code to human-readable condition."""
        return WMO_WEATHER_CODES.get(code, "Unknown")
    
    async def fetch_current_weather(
        self,
        location: str,
        unit_system: str = "metric"
    ) -> WeatherResult:
        """Fetch current weather from Open-Meteo."""
        lat, lon = await self._geocode_location(location)
        
        session = await self._get_session()
        
        url = f"{self._config.base_url}/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": ",".join(self._config.default_params.get("current", [
                "temperature_2m", "relative_humidity_2m", "apparent_temperature",
                "weather_code", "wind_speed_10m", "wind_direction_10m", "pressure_msl"
            ])),
            "temperature_unit": "fahrenheit" if unit_system == "imperial" else "celsius",
            "wind_speed_unit": "mph" if unit_system == "imperial" else "kmh",
            "timezone": "auto"
        }
        
        try:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise ProviderError(f"Weather API returned {response.status}")
                
                data = await response.json()
                current = data.get("current", {})
                
                return WeatherResult(
                    location=location,
                    temperature=current.get("temperature_2m", 0),
                    condition=self._weather_code_to_condition(
                        current.get("weather_code", -1)
                    ),
                    unit_system=unit_system,
                    feels_like=current.get("apparent_temperature"),
                    humidity=current.get("relative_humidity_2m"),
                    wind_speed=current.get("wind_speed_10m"),
                    pressure=current.get("pressure_msl"),
                    provider=self.name
                )
        
        except asyncio.TimeoutError:
            raise ProviderError("Weather request timed out", retryable=True)
        except aiohttp.ClientError as e:
            raise ProviderError(f"Weather request failed: {e}", retryable=True)
    
    async def fetch_forecast(
        self,
        location: str,
        days: int = 3,
        unit_system: str = "metric"
    ) -> ForecastResult:
        """Fetch weather forecast from Open-Meteo."""
        lat, lon = await self._geocode_location(location)
        
        session = await self._get_session()
        
        url = f"{self._config.base_url}/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "daily": ",".join(self._config.default_params.get("daily", [
                "weather_code", "temperature_2m_max", "temperature_2m_min",
                "precipitation_probability_max", "wind_speed_10m_max"
            ])),
            "forecast_days": days,
            "temperature_unit": "fahrenheit" if unit_system == "imperial" else "celsius",
            "wind_speed_unit": "mph" if unit_system == "imperial" else "kmh",
            "timezone": "auto"
        }
        
        try:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise ProviderError(f"Weather API returned {response.status}")
                
                data = await response.json()
                daily = data.get("daily", {})
                
                forecast_items = []
                dates = daily.get("time", [])
                codes = daily.get("weather_code", [])
                max_temps = daily.get("temperature_2m_max", [])
                min_temps = daily.get("temperature_2m_min", [])
                precip_probs = daily.get("precipitation_probability_max", [])
                wind_speeds = daily.get("wind_speed_10m_max", [])
                
                for i in range(len(dates)):
                    forecast_items.append(ForecastItem(
                        date=dates[i],
                        condition=self._weather_code_to_condition(codes[i] if i < len(codes) else -1),
                        high_temp=max_temps[i] if i < len(max_temps) else 0,
                        low_temp=min_temps[i] if i < len(min_temps) else 0,
                        precipitation_chance=precip_probs[i] if i < len(precip_probs) else None,
                        wind_speed=wind_speeds[i] if i < len(wind_speeds) else None
                    ))
                
                return ForecastResult(
                    location=location,
                    forecast_items=forecast_items,
                    unit_system=unit_system,
                    provider=self.name
                )
        
        except asyncio.TimeoutError:
            raise ProviderError("Forecast request timed out", retryable=True)
        except aiohttp.ClientError as e:
            raise ProviderError(f"Forecast request failed: {e}", retryable=True)
    
    async def close(self):
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()
