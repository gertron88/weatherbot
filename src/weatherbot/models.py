"""
Data models for WeatherBot.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class WeatherResult:
    """Standardized current weather result."""
    location: str
    temperature: float
    condition: str
    unit_system: str  # "metric" or "imperial"
    timestamp: datetime = field(default_factory=datetime.utcnow)
    feels_like: Optional[float] = None
    humidity: Optional[int] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[str] = None
    pressure: Optional[float] = None
    visibility: Optional[float] = None
    uv_index: Optional[int] = None
    provider: str = "unknown"


@dataclass
class ForecastItem:
    """Single day forecast item."""
    date: str  # ISO format: YYYY-MM-DD
    condition: str
    high_temp: float
    low_temp: float
    precipitation_chance: Optional[int] = None
    wind_speed: Optional[float] = None
    humidity: Optional[int] = None
    sunrise: Optional[str] = None
    sunset: Optional[str] = None


@dataclass
class ForecastResult:
    """Standardized forecast result."""
    location: str
    forecast_items: List[ForecastItem]
    unit_system: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    provider: str = "unknown"


@dataclass
class WeatherError:
    """Standardized error result."""
    error_type: str  # "invalid_location", "api_error", "timeout", "rate_limit", "unknown"
    message: str
    provider: Optional[str] = None
    retryable: bool = False
