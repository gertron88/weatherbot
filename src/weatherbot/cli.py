"""
CLI entry point for WeatherBot.
"""
import asyncio
import argparse
import sys
import logging
from pathlib import Path

from weatherbot import __version__
from weatherbot.config import Config
from weatherbot.weather_service import WeatherService


def setup_logging(debug: bool = False):
    """Configure logging."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


async def main():
    parser = argparse.ArgumentParser(
        description="WeatherBot - Multi-provider weather CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "weather in Paris"
  %(prog)s "forecast for Tokyo" --days 5
  %(prog)s "temperature in NYC" --units imperial
        """
    )
    
    parser.add_argument(
        "query",
        nargs="+",
        help="Weather query (e.g., 'weather in Paris')"
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="Path to configuration file (YAML)"
    )
    
    parser.add_argument(
        "--units", "-u",
        choices=["metric", "imperial"],
        help="Unit system (overrides config)"
    )
    
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=3,
        help="Number of days for forecast (default: 3)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"%(prog)s {__version__}"
    )
    
    args = parser.parse_args()
    setup_logging(args.debug)
    
    # Load configuration
    if args.config:
        config = Config.from_yaml(args.config)
    else:
        config = Config.default()
    
    # Override units if specified
    if args.units:
        config.units.temperature = "F" if args.units == "imperial" else "C"
    
    # Create service and process query
    service = WeatherService(config)
    
    try:
        query = " ".join(args.query)
        response = await service.query(query)
        print(response)
    finally:
        await service.close()


def cli():
    """Entry point for console scripts."""
    asyncio.run(main())


if __name__ == "__main__":
    cli()
