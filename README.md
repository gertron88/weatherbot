# WeatherBot

A multi-provider weather bot with automatic fallback from Open-Meteo to wttr.in.

## Features

- 🌍 **Multi-provider support**: Primary (Open-Meteo) + Fallback (wttr.in)
- 💬 **Natural language queries**: "weather in Paris tomorrow"
- 🔄 **Automatic caching**: Reduces API calls with TTL-based cache
- 🛡️ **Robust error handling**: Graceful fallbacks and clear error messages
- 🌡️ **Unit conversion**: Metric/Imperial support
- 📱 **Chat-friendly output**: Formatted for Discord, WhatsApp, Telegram

## Installation

```bash
pip install -e .
```

## Quick Start

```bash
# Current weather
weatherbot "weather in Paris"

# Forecast
weatherbot "5 day forecast for Tokyo"

# With units
weatherbot "temperature in NYC" --units imperial
```

## Configuration

Create a `config.yaml` file:

```yaml
providers:
  openmeteo:
    baseUrl: "https://api.open-meteo.com/v1"
    timeoutSeconds: 5
  wttrin:
    baseUrl: "https://wttr.in"
    timeoutSeconds: 4

cache:
  type: "memory"
  currentWeatherTTL: 600  # 10 minutes
  forecastTTL: 1800       # 30 minutes

units:
  temperature: "C"  # or "F"
  distance: "km"    # or "mi"

fallbackSequence:
  - "openmeteo"
  - "wttrin"
```

## Usage as Library

```python
import asyncio
from weatherbot.config import Config
from weatherbot.weather_service import WeatherService

async def main():
    config = Config.default()
    service = WeatherService(config)
    
    # Natural language query
    response = await service.query("weather in London")
    print(response)
    
    # Programmatic API
    weather = await service.get_current("Paris", unit_system="metric")
    print(f"Temperature: {weather.temperature}°C")
    
    await service.close()

asyncio.run(main())
```

## Architecture

```
User Query → Intent Parser → Weather Service → Provider Manager → Cache
                                                      ↓
                                              Provider (Open-Meteo)
                                                      ↓ (fallback)
                                              Provider (wttr.in)
```

## License

MIT
