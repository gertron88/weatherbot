"""
WeatherBot setup configuration.
"""
from setuptools import setup, find_packages
from pathlib import Path

this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name="weatherbot",
    version="0.1.0",
    author="gertron88",
    description="Multi-provider weather bot with automatic fallback",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gertron88/weatherbot",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    install_requires=[
        "aiohttp>=3.8.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "weatherbot=weatherbot.cli:cli",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.9",
)
