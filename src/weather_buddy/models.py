"""Data models for MCP Weather Buddy."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from enum import Enum

from pydantic import BaseModel, Field, field_validator, ConfigDict


class WeatherUnits(str, Enum):
    """Supported weather unit systems."""
    STANDARD = "standard"  # Kelvin
    METRIC = "metric"      # Celsius
    IMPERIAL = "imperial"  # Fahrenheit


@dataclass
class WeatherResponse:
    """Weather data response model."""
    location: str
    temp: float
    units: str
    condition: str
    fetched_at: str  # ISO8601 UTC timestamp
    cached: bool = False
    source: str = "openweathermap"


@dataclass
class BatchWeatherResponse:
    """Batch weather request response model."""
    results: List[WeatherResponse]
    errors: Dict[int, str]  # request_index -> error_message


@dataclass
class CacheEntry:
    """Cache entry model with TTL support."""
    data: WeatherResponse
    timestamp: float
    ttl: int = 600


# Pydantic models for input validation

class GetWeatherInput(BaseModel):
    """Input validation for get_weather tool."""
    model_config = ConfigDict(populate_by_name=True)
    
    city: str = Field(..., min_length=1, max_length=100, description="City name")
    units: WeatherUnits = Field(default=WeatherUnits.METRIC, description="Temperature units")
    dryRun: bool = Field(default=False, alias="dry_run", description="Preview mode without API calls")

    @field_validator('city')
    @classmethod
    def validate_city_name(cls, v):
        """Validate city name contains only safe characters."""
        if not v.strip():
            raise ValueError("City name cannot be empty")
        
        # Allow letters, numbers, spaces, hyphens, apostrophes, and periods
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -'.")
        if not all(c in allowed_chars for c in v):
            raise ValueError("City name contains invalid characters")
        
        return v.strip()


class BatchWeatherRequest(BaseModel):
    """Single request within a batch weather request."""
    model_config = ConfigDict(populate_by_name=True)
    
    city: str = Field(..., min_length=1, max_length=100, description="City name")
    units: Optional[WeatherUnits] = Field(default=None, description="Temperature units for this request")
    dryRun: bool = Field(default=False, alias="dry_run", description="Preview mode for this request")

    @field_validator('city')
    @classmethod
    def validate_city_name(cls, v):
        """Validate city name contains only safe characters."""
        if not v.strip():
            raise ValueError("City name cannot be empty")
        
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -'.")
        if not all(c in allowed_chars for c in v):
            raise ValueError("City name contains invalid characters")
        
        return v.strip()


class GetWeatherBatchInput(BaseModel):
    """Input validation for get_weather_batch tool."""
    model_config = ConfigDict(populate_by_name=True)
    
    requests: List[BatchWeatherRequest] = Field(..., min_length=1, description="List of weather requests")
    default_units: WeatherUnits = Field(default=WeatherUnits.METRIC, description="Default units for requests without units specified")


# Utility functions for validation

def validate_weather_input(data: Dict[str, Any]) -> GetWeatherInput:
    """Validate and parse get_weather input data."""
    return GetWeatherInput(**data)


def validate_batch_weather_input(data: Dict[str, Any]) -> GetWeatherBatchInput:
    """Validate and parse get_weather_batch input data."""
    return GetWeatherBatchInput(**data)


def create_weather_response(
    location: str,
    temp: float,
    units: str,
    condition: str,
    cached: bool = False,
    source: str = "openweathermap"
) -> WeatherResponse:
    """Create a weather response with current timestamp."""
    return WeatherResponse(
        location=location,
        temp=temp,
        units=units,
        condition=condition,
        fetched_at=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        cached=cached,
        source=source
    )


def create_dry_run_response(city: str, units: str) -> WeatherResponse:
    """Create a dry run response for preview purposes."""
    return WeatherResponse(
        location=city,
        temp=0.0,
        units=units,
        condition="(dry run)",
        fetched_at="(not fetched)",
        cached=False,
        source=f"plan: would fetch weather for {city} in {units} units"
    )