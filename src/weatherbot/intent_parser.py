"""
Intent Parser - extracts location and timeframe from natural language queries.
"""
import re
from dataclasses import dataclass
from typing import Optional, Tuple
from datetime import datetime, timedelta


@dataclass
class ParsedQuery:
    """Parsed weather query."""
    location: str
    query_type: str  # "current" or "forecast"
    days: int = 0
    unit_hint: Optional[str] = None  # "metric" or "imperial" if specified


class IntentParser:
    """
    Parse natural language weather queries.
    
    Examples:
    - "weather in Paris" -> current weather
    - "will it rain tomorrow in Tokyo" -> forecast
    - "5 day forecast for London" -> 5 day forecast
    - "temperature in NYC in fahrenheit" -> current, imperial units
    """
    
    # Time-related patterns
    TIME_PATTERNS = [
        (r'\btoday\b', 0),
        (r'\btomorrow\b', 1),
        (r'\bnext\s+week\b', 7),
        (r'\bthis\s+week\b', 7),
        (r'\bin\s+(\d+)\s+days?\b', 'capture'),
        (r'\b(\d+)\s+day\s+forecast\b', 'capture'),
        (r'\b(\d+)\s+days?\s+forecast\b', 'capture'),
        (r'\bforecast\s+for\s+(\d+)\s+days?\b', 'capture'),
        (r'\bwill\s+it\s+rain', 'forecast_hint'),
        (r'\bwill\s+it\s+be', 'forecast_hint'),
    ]
    
    # Location extraction patterns
    LOCATION_PATTERNS = [
        r'(?:weather|forecast|temperature)(?:\s+(?:in|at|for))\s+([^?]+?)(?:\s+(?:today|tomorrow|next|this|\d+\s+day|in\s+\w+\s+days?|will\s+it|$))',
        r'(?:in|at)\s+([^?]+?)(?:\s+(?:today|tomorrow|next|this|\d+\s+day|will\s+it|$))',
        r'([^?]+?)(?:\?)\s*$',  # Everything before question mark
    ]
    
    # Unit patterns
    UNIT_PATTERNS = {
        'imperial': [r'\bfahrenheit\b', r'\bf\b', r'\bmph\b', r'\bmiles?\b', r'\b imperial\b'],
        'metric': [r'\bcelsius\b', r'\bc\b', r'\bkmh\b', r'\bkm\b', r'\bmetric\b']
    }
    
    def parse(self, query: str) -> ParsedQuery:
        """
        Parse a natural language weather query.
        
        Args:
            query: User query string
            
        Returns:
            ParsedQuery with location, type, and days
        """
        query_lower = query.lower().strip()
        
        # Extract location
        location = self._extract_location(query_lower)
        
        # Determine query type and days
        query_type, days = self._extract_timeframe(query_lower)
        
        # Check for unit hints
        unit_hint = self._extract_unit_hint(query_lower)
        
        return ParsedQuery(
            location=location,
            query_type=query_type,
            days=days,
            unit_hint=unit_hint
        )
    
    def _extract_location(self, query: str) -> str:
        """Extract location from query."""
        # Try each pattern
        for pattern in self.LOCATION_PATTERNS:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                # Clean up common trailing words
                location = re.sub(r'\s+(?:today|tomorrow|now|currently)$', '', location, flags=re.IGNORECASE)
                return location
        
        # Fallback: try to find capitalized words or known city patterns
        words = query.split()
        location_parts = []
        for word in words:
            # Skip common stop words and weather-related terms
            if word.lower() in ['weather', 'forecast', 'temperature', 'in', 'at', 'for', 'the', 'a', 'an']:
                continue
            if word[0].isupper():
                location_parts.append(word)
        
        if location_parts:
            return ' '.join(location_parts)
        
        # Last resort: return cleaned query
        return query.replace('?', '').strip()
    
    def _extract_timeframe(self, query: str) -> Tuple[str, int]:
        """Extract timeframe information from query."""
        # Check for explicit forecast patterns
        for pattern, value in self.TIME_PATTERNS:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                if value == 'capture':
                    days = int(match.group(1))
                    return ("forecast", days)
                elif value == 'forecast_hint':
                    return ("forecast", 3)  # Default to 3 days
                else:
                    # Specific day offset
                    if value == 0:
                        return ("current", 0)
                    else:
                        return ("forecast", value)
        
        # Default to current weather if no timeframe specified
        return ("current", 0)
    
    def _extract_unit_hint(self, query: str) -> Optional[str]:
        """Extract unit preference from query."""
        for unit_type, patterns in self.UNIT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    return unit_type
        return None
    
    def format_response(
        self,
        parsed: ParsedQuery,
        weather_result = None,
        forecast_result = None,
        error_message: Optional[str] = None
    ) -> str:
        """
        Format a response based on parsed query and results.
        
        Suitable for Discord/WhatsApp/Telegram (no markdown tables).
        """
        if error_message:
            return f"❌ {error_message}"
        
        if weather_result:
            unit_symbol = "°F" if weather_result.unit_system == "imperial" else "°C"
            wind_unit = "mph" if weather_result.unit_system == "imperial" else "km/h"
            
            lines = [
                f"🌤️ Weather in {weather_result.location}",
                f"",
                f"Condition: {weather_result.condition}",
                f"Temperature: {weather_result.temperature}{unit_symbol}"
            ]
            
            if weather_result.feels_like is not None:
                lines.append(f"Feels like: {weather_result.feels_like}{unit_symbol}")
            
            if weather_result.humidity is not None:
                lines.append(f"Humidity: {weather_result.humidity}%")
            
            if weather_result.wind_speed is not None:
                lines.append(f"Wind: {weather_result.wind_speed} {wind_unit}")
            
            lines.append(f"\n📍 Data from {weather_result.provider}")
            
            return "\n".join(lines)
        
        if forecast_result:
            unit_symbol = "°F" if forecast_result.unit_system == "imperial" else "°C"
            
            lines = [
                f"🌤️ Forecast for {forecast_result.location}",
                f""
            ]
            
            for item in forecast_result.forecast_items:
                lines.append(f"📅 {item.date}: {item.high_temp}{unit_symbol} / {item.low_temp}{unit_symbol} - {item.condition}")
            
            lines.append(f"\n📍 Data from {forecast_result.provider}")
            
            return "\n".join(lines)
        
        return "No weather data available."
