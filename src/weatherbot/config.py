"""
Configuration management for WeatherBot.
"""
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any
import yaml


@dataclass
class ProviderConfig:
    """Configuration for a single weather provider."""
    base_url: str
    timeout_seconds: int = 5
    default_params: Dict[str, Any] = field(default_factory=dict)
    api_key: Optional[str] = None
    rate_limit_per_minute: int = 60


@dataclass
class CacheConfig:
    """Cache configuration."""
    type: str = "memory"  # "memory" or "redis"
    current_weather_ttl: int = 600  # 10 minutes
    forecast_ttl: int = 1800  # 30 minutes
    redis_url: Optional[str] = None
    max_entries: int = 1000


@dataclass
class UnitsConfig:
    """Default units configuration."""
    temperature: str = "C"  # "C" or "F"
    distance: str = "km"  # "km" or "mi"
    speed: str = "kmh"  # "kmh" or "mph"


@dataclass
class Config:
    """Main configuration class."""
    providers: Dict[str, ProviderConfig] = field(default_factory=dict)
    cache: CacheConfig = field(default_factory=CacheConfig)
    units: UnitsConfig = field(default_factory=UnitsConfig)
    fallback_sequence: List[str] = field(default_factory=lambda: ["openmeteo", "wttrin"])
    debug: bool = False
    
    @classmethod
    def from_yaml(cls, path: str) -> "Config":
        """Load configuration from YAML file."""
        with open(path, 'r') as f:
            data = yaml.safe_load(f)
        
        return cls.from_dict(data)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """Load configuration from dictionary."""
        providers = {}
        for name, pdata in data.get('providers', {}).items():
            providers[name] = ProviderConfig(
                base_url=pdata['baseUrl'],
                timeout_seconds=pdata.get('timeoutSeconds', 5),
                default_params=pdata.get('defaultParams', {}),
                api_key=pdata.get('apiKey'),
                rate_limit_per_minute=pdata.get('rateLimitPerMinute', 60)
            )
        
        cache_data = data.get('cache', {})
        cache = CacheConfig(
            type=cache_data.get('type', 'memory'),
            current_weather_ttl=cache_data.get('currentWeatherTTL', 600),
            forecast_ttl=cache_data.get('forecastTTL', 1800),
            redis_url=cache_data.get('redisUrl'),
            max_entries=cache_data.get('maxEntries', 1000)
        )
        
        units_data = data.get('units', {})
        units = UnitsConfig(
            temperature=units_data.get('temperature', 'C'),
            distance=units_data.get('distance', 'km'),
            speed=units_data.get('speed', 'kmh')
        )
        
        return cls(
            providers=providers,
            cache=cache,
            units=units,
            fallback_sequence=data.get('fallbackSequence', ['openmeteo', 'wttrin']),
            debug=data.get('debug', False)
        )
    
    @classmethod
    def default(cls) -> "Config":
        """Create default configuration."""
        return cls(
            providers={
                "openmeteo": ProviderConfig(
                    base_url="https://api.open-meteo.com/v1",
                    timeout_seconds=5,
                    default_params={
                        "current": ["temperature_2m", "relative_humidity_2m", "apparent_temperature", 
                                   "weather_code", "wind_speed_10m", "wind_direction_10m", "pressure_msl"],
                        "daily": ["weather_code", "temperature_2m_max", "temperature_2m_min", 
                                 "precipitation_probability_max", "wind_speed_10m_max"]
                    }
                ),
                "wttrin": ProviderConfig(
                    base_url="https://wttr.in",
                    timeout_seconds=4
                )
            },
            cache=CacheConfig(),
            units=UnitsConfig(),
            fallback_sequence=["openmeteo", "wttrin"]
        )


# For type hints
from typing import Optional
