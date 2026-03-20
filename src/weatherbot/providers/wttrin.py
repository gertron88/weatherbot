"""
wttr.in weather provider implementation.
Simple command-line weather service with JSON API.
https://github.com/chubin/wttr.in
"""
import asyncio
from typing import Optional, Dict, Any
import aiohttp

from . import IWeatherProvider
from ..models import WeatherResult, ForecastResult, ForecastItem
from ..config import ProviderConfig


class WttrInProvider(IWeatherProvider):
    """wttr.in weather provider."""
    
    def __init__(self, config: ProviderConfig):
        self._config = config
        self._session: Optional[aiohttp.ClientSession] = None
    
    @property
    def name(self) -> str:
        return "wttrin"
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._config.timeout_seconds)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    def _condition_from_desc(self, desc: str) -> str:
        """Normalize condition description."""
        if not desc:
            return "Unknown"
        desc = desc.lower()
        
        # Map common wttr.in descriptions to standard conditions
        condition_map = {
            "clear": "Clear sky",
            "sunny": "Sunny",
            "partly cloudy": "Partly cloudy",
            "cloudy": "Overcast",
            "overcast": "Overcast",
            "mist": "Mist",
            "fog": "Fog",
            "patchy rain possible": "Patchy rain possible",
            "patchy snow possible": "Patchy snow possible",
            "patchy sleet possible": "Patchy sleet possible",
            "patchy freezing drizzle possible": "Patchy freezing drizzle possible",
            "thundery outbreaks possible": "Thunderstorm",
            "blowing snow": "Blowing snow",
            "blizzard": "Blizzard",
            "fog": "Fog",
            "freezing fog": "Freezing fog",
            "patchy light drizzle": "Light drizzle",
            "light drizzle": "Light drizzle",
            "freezing drizzle": "Freezing drizzle",
            "heavy freezing drizzle": "Heavy freezing drizzle",
            "patchy light rain": "Light rain",
            "light rain": "Light rain",
            "moderate rain at times": "Moderate rain",
            "moderate rain": "Moderate rain",
            "heavy rain at times": "Heavy rain",
            "heavy rain": "Heavy rain",
            "light freezing rain": "Light freezing rain",
            "moderate or heavy freezing rain": "Heavy freezing rain",
            "light sleet": "Light sleet",
            "moderate or heavy sleet": "Heavy sleet",
            "patchy light snow": "Light snow",
            "light snow": "Light snow",
            "patchy moderate snow": "Moderate snow",
            "moderate snow": "Moderate snow",
            "patchy heavy snow": "Heavy snow",
            "heavy snow": "Heavy snow",
            "ice pellets": "Ice pellets",
            "light rain shower": "Light rain shower",
            "moderate or heavy rain shower": "Heavy rain shower",
            "torrential rain shower": "Torrential rain shower",
            "light sleet showers": "Light sleet showers",
            "moderate or heavy sleet showers": "Heavy sleet showers",
            "light snow showers": "Light snow showers",
            "moderate or heavy snow showers": "Heavy snow showers",
            "light showers of ice pellets": "Light showers of ice pellets",
            "moderate or heavy showers of ice pellets": "Heavy showers of ice pellets",
            "patchy light rain with thunder": "Thunderstorm",
            "moderate or heavy rain with thunder": "Thunderstorm",
            "patchy light snow with thunder": "Thunderstorm with snow",
            "moderate or heavy snow with thunder": "Thunderstorm with heavy snow"
        }
        
        return condition_map.get(desc, desc.title())
    
    def _convert_temp(self, temp: float, from_unit: str, to_unit: str) -> float:
        """Convert temperature between Celsius and Fahrenheit."""
        if from_unit == to_unit:
            return temp
        if from_unit == "celsius" and to_unit == "fahrenheit":
            return (temp * 9/5) + 32
        if from_unit == "fahrenheit" and to_unit == "celsius":
            return (temp - 32) * 5/9
        return temp
    
    async def fetch_current_weather(
        self,
        location: str,
        unit_system: str = "metric"
    ) -> WeatherResult:
        """Fetch current weather from wttr.in."""
        session = await self._get_session()
        
        # wttr.in uses format=j1 for JSON output
        url = f"{self._config.base_url}/{location}"
        params = {"format": "j1"}
        
        try:
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    from .openmeteo import LocationNotFoundError
                    raise LocationNotFoundError(f"Location not found: {location}")
                
                if response.status != 200:
                    from .openmeteo import ProviderError
                    raise ProviderError(f"wttr.in returned {response.status}")
                
                data = await response.json()
                current = data.get("current_condition", [{}])[0]
                
                # wttr.in returns temps in both C and F
                temp_key = "temp_F" if unit_system == "imperial" else "temp_C"
                feels_key = "FeelsLikeF" if unit_system == "imperial" else "FeelsLikeC"
                wind_key = "windspeedMiles" if unit_system == "imperial" else "windspeedKmph"
                
                return WeatherResult(
                    location=location,
                    temperature=float(current.get(temp_key, 0)),
                    condition=self._condition_from_desc(
                        current.get("weatherDesc", [{}])[0].get("value", "")
                    ),
                    unit_system=unit_system,
                    feels_like=float(current.get(feels_key, 0)) if feels_key in current else None,
                    humidity=int(current.get("humidity", 0)) if "humidity" in current else None,
                    wind_speed=float(current.get(wind_key, 0)) if wind_key in current else None,
                    wind_direction=current.get("winddir16Point"),
                    pressure=float(current.get("pressure", 0)) if "pressure" in current else None,
                    visibility=float(current.get("visibility", 0)) if "visibility" in current else None,
                    uv_index=int(current.get("uvIndex", 0)) if "uvIndex" in current else None,
                    provider=self.name
                )
        
        except asyncio.TimeoutError:
            from .openmeteo import ProviderError
            raise ProviderError("wttr.in request timed out", retryable=True)
        except aiohttp.ClientError as e:
            from .openmeteo import ProviderError
            raise ProviderError(f"wttr.in request failed: {e}", retryable=True)
    
    async def fetch_forecast(
        self,
        location: str,
        days: int = 3,
        unit_system: str = "metric"
    ) -> ForecastResult:
        """Fetch weather forecast from wttr.in."""
        session = await self._get_session()
        
        url = f"{self._config.base_url}/{location}"
        params = {"format": "j1"}
        
        try:
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    from .openmeteo import LocationNotFoundError
                    raise LocationNotFoundError(f"Location not found: {location}")
                
                if response.status != 200:
                    from .openmeteo import ProviderError
                    raise ProviderError(f"wttr.in returned {response.status}")
                
                data = await response.json()
                weather = data.get("weather", [])
                
                forecast_items = []
                for i, day in enumerate(weather[:days]):
                    temp_key = "maxtempF" if unit_system == "imperial" else "maxtempC"
                    min_temp_key = "mintempF" if unit_system == "imperial" else "mintempC"
                    
                    forecast_items.append(ForecastItem(
                        date=day.get("date", ""),
                        condition=self._condition_from_desc(
                            day.get("weatherDesc", [{}])[0].get("value", "")
                        ),
                        high_temp=float(day.get(temp_key, 0)),
                        low_temp=float(day.get(min_temp_key, 0)),
                        precipitation_chance=None,  # wttr.in doesn't provide this directly
                        wind_speed=None,  # Would need hourly aggregation
                        humidity=None
                    ))
                
                return ForecastResult(
                    location=location,
                    forecast_items=forecast_items,
                    unit_system=unit_system,
                    provider=self.name
                )
        
        except asyncio.TimeoutError:
            from .openmeteo import ProviderError
            raise ProviderError("wttr.in request timed out", retryable=True)
        except aiohttp.ClientError as e:
            from .openmeteo import ProviderError
            raise ProviderError(f"wttr.in request failed: {e}", retryable=True)
    
    async def close(self):
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()
