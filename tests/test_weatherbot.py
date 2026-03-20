"""
Tests for WeatherBot.
"""
import pytest
from weatherbot.intent_parser import IntentParser, ParsedQuery


class TestIntentParser:
    """Test intent parsing functionality."""
    
    def setup_method(self):
        self.parser = IntentParser()
    
    def test_simple_current_weather(self):
        """Parse simple current weather query."""
        result = self.parser.parse("weather in Paris")
        
        assert result.location == "Paris"
        assert result.query_type == "current"
        assert result.days == 0
    
    def test_tomorrow_forecast(self):
        """Parse tomorrow forecast query."""
        result = self.parser.parse("weather tomorrow in Tokyo")
        
        assert result.location == "Tokyo"
        assert result.query_type == "forecast"
        assert result.days == 1
    
    def test_explicit_forecast_days(self):
        """Parse explicit forecast days."""
        result = self.parser.parse("5 day forecast for London")
        
        assert result.location == "London"
        assert result.query_type == "forecast"
        assert result.days == 5
    
    def test_unit_hint_fahrenheit(self):
        """Detect Fahrenheit unit hint."""
        result = self.parser.parse("weather in NYC in fahrenheit")
        
        assert result.location == "NYC"
        assert result.unit_hint == "imperial"
    
    def test_unit_hint_celsius(self):
        """Detect Celsius unit hint."""
        result = self.parser.parse("temperature in Tokyo in celsius")
        
        assert result.location == "Tokyo"
        assert result.unit_hint == "metric"
    
    def test_will_it_rain(self):
        """Parse 'will it rain' forecast query."""
        result = self.parser.parse("will it rain tomorrow in Seattle")
        
        assert result.location == "Seattle"
        assert result.query_type == "forecast"


class TestCacheKey:
    """Test cache key generation."""
    
    def test_current_weather_key(self):
        from weatherbot.cache import build_cache_key
        
        key = build_cache_key("openmeteo", "Paris", "current", "metric")
        
        # Key should be deterministic (same inputs = same output)
        key2 = build_cache_key("openmeteo", "Paris", "current", "metric")
        assert key == key2
        
        # Different inputs = different output
        key3 = build_cache_key("wttrin", "Paris", "current", "metric")
        assert key != key3
    
    def test_forecast_key_includes_days(self):
        from weatherbot.cache import build_cache_key
        
        key1 = build_cache_key("openmeteo", "London", "forecast", "metric", 3)
        key2 = build_cache_key("openmeteo", "London", "forecast", "metric", 5)
        
        assert key1 != key2


class TestMemoryCache:
    """Test in-memory cache implementation."""
    
    def test_basic_set_get(self):
        from weatherbot.cache import MemoryCache
        
        cache = MemoryCache()
        cache.set("key1", "value1", 60)
        
        assert cache.get("key1") == "value1"
    
    def test_expired_entry_returns_none(self):
        from weatherbot.cache import MemoryCache
        
        cache = MemoryCache()
        cache.set("key1", "value1", 0)  # Already expired
        
        assert cache.get("key1") is None
    
    def test_delete(self):
        from weatherbot.cache import MemoryCache
        
        cache = MemoryCache()
        cache.set("key1", "value1", 60)
        cache.delete("key1")
        
        assert cache.get("key1") is None
    
    def test_eviction_when_full(self):
        from weatherbot.cache import MemoryCache
        
        cache = MemoryCache(max_entries=10)
        
        # Fill cache beyond capacity
        for i in range(15):
            cache.set(f"key{i}", f"value{i}", 3600)
        
        # Should have evicted some entries
        assert cache.size() <= 10
