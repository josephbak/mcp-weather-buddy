# MCP Weather Buddy

A minimal Model Context Protocol (MCP) server that provides weather information through standardized interfaces.

## Features

- **Tools**: `get_weather` and `get_weather_batch` for fetching current weather data
- **Resources**: Configuration discovery for units and supported locations
- **Prompts**: Consistent weather summary formatting
- **Caching**: In-memory caching with TTL for improved performance
- **Error Handling**: Comprehensive error handling with proper MCP error codes

## Setup

1. Clone this repository
2. Copy `.env.example` to `.env` and add your OpenWeatherMap API key
3. Install dependencies: `uv sync`
4. Run the server: `uv run weather-buddy`

## Requirements

- Python 3.10+
- OpenWeatherMap API key (free at https://openweathermap.org/api)

## Usage

The server runs over stdio transport and can be used with any MCP client.

## Development

Run tests: `uv run pytest`
Format code: `uv run black .`
Lint code: `uv run ruff check .`