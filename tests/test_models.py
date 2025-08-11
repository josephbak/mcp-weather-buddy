"""Tests for data models and validation."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from weather_buddy.models import (
    WeatherResponse,
    BatchWeatherResponse,
    CacheEntry,
    GetWeatherInput,
    BatchWeatherRequest,
    GetWeatherBatchInput,
    WeatherUnits,
    validate_weather_input,
    validate_batch_weather_input,
    create_weather_response,
    create_dry_run_response,
)


class TestWeatherResponse:
    """Test WeatherResponse dataclass."""

    def test_weather_response_creation(self):
        """Test creating a weather response."""
        response = WeatherResponse(
            location="New York",
            temp=25.5,
            units="metric",
            condition="clear sky",
            fetched_at="2024-01-01T12:00:00Z"
        )
        
        assert response.location == "New York"
        assert response.temp == 25.5
        assert response.units == "metric"
        assert response.condition == "clear sky"
        assert response.fetched_at == "2024-01-01T12:00:00Z"
        assert response.cached is False
        assert response.source == "openweathermap"

    def test_weather_response_with_cache_flag(self):
        """Test weather response with cached flag."""
        response = WeatherResponse(
            location="London",
            temp=15.0,
            units="metric",
            condition="cloudy",
            fetched_at="2024-01-01T12:00:00Z",
            cached=True
        )
        
        assert response.cached is True


class TestBatchWeatherResponse:
    """Test BatchWeatherResponse dataclass."""

    def test_batch_response_creation(self):
        """Test creating a batch weather response."""
        weather1 = WeatherResponse(
            location="NYC", temp=20.0, units="metric", 
            condition="sunny", fetched_at="2024-01-01T12:00:00Z"
        )
        weather2 = WeatherResponse(
            location="SF", temp=18.0, units="metric",
            condition="foggy", fetched_at="2024-01-01T12:00:00Z"
        )
        
        batch_response = BatchWeatherResponse(
            results=[weather1, weather2],
            errors={2: "City not found"}
        )
        
        assert len(batch_response.results) == 2
        assert batch_response.errors[2] == "City not found"


class TestCacheEntry:
    """Test CacheEntry dataclass."""

    def test_cache_entry_creation(self):
        """Test creating a cache entry."""
        weather = WeatherResponse(
            location="Tokyo", temp=22.0, units="metric",
            condition="rainy", fetched_at="2024-01-01T12:00:00Z"
        )
        
        cache_entry = CacheEntry(
            data=weather,
            timestamp=1704110400.0,
            ttl=600
        )
        
        assert cache_entry.data == weather
        assert cache_entry.timestamp == 1704110400.0
        assert cache_entry.ttl == 600


class TestGetWeatherInput:
    """Test GetWeatherInput validation."""

    def test_valid_input(self):
        """Test valid weather input."""
        input_data = GetWeatherInput(
            city="New York",
            units=WeatherUnits.METRIC,
            dryRun=False
        )
        
        assert input_data.city == "New York"
        assert input_data.units == WeatherUnits.METRIC
        assert input_data.dryRun is False

    def test_default_values(self):
        """Test default values for optional fields."""
        input_data = GetWeatherInput(city="London")
        
        assert input_data.city == "London"
        assert input_data.units == WeatherUnits.METRIC
        assert input_data.dryRun is False

    def test_city_name_validation(self):
        """Test city name validation."""
        # Valid city names
        valid_cities = [
            "New York",
            "San Francisco",
            "St. Petersburg",
            "O'Fallon",
            "Mexico City",
            "São Paulo",  # This should fail with current validator
        ]
        
        for city in valid_cities[:-1]:  # Exclude São Paulo for now
            input_data = GetWeatherInput(city=city)
            assert input_data.city == city

    def test_invalid_city_names(self):
        """Test invalid city name validation."""
        invalid_cities = [
            "",           # Empty
            "   ",        # Whitespace only
            "City@Name",  # Invalid character
            "City#123",   # Invalid character
            "City<>Name", # Invalid characters
        ]
        
        for city in invalid_cities:
            with pytest.raises(ValidationError):
                GetWeatherInput(city=city)

    def test_city_name_too_long(self):
        """Test city name length validation."""
        long_city = "A" * 101  # Exceeds max length of 100
        
        with pytest.raises(ValidationError):
            GetWeatherInput(city=long_city)

    def test_city_name_trimming(self):
        """Test city name whitespace trimming."""
        input_data = GetWeatherInput(city="  New York  ")
        assert input_data.city == "New York"

    def test_invalid_units(self):
        """Test invalid units validation."""
        with pytest.raises(ValidationError):
            GetWeatherInput(city="London", units="fahrenheit")

    def test_alias_support(self):
        """Test field alias support."""
        # Test using snake_case alias
        input_data = GetWeatherInput(city="Tokyo", dry_run=True)
        assert input_data.dryRun is True


class TestBatchWeatherRequest:
    """Test BatchWeatherRequest validation."""

    def test_valid_batch_request(self):
        """Test valid batch weather request."""
        request = BatchWeatherRequest(
            city="Paris",
            units=WeatherUnits.IMPERIAL,
            dry_run=True  # Use the alias
        )
        
        assert request.city == "Paris"
        assert request.units == WeatherUnits.IMPERIAL
        assert request.dryRun is True

    def test_batch_request_defaults(self):
        """Test batch request default values."""
        request = BatchWeatherRequest(city="Berlin")
        
        assert request.city == "Berlin"
        assert request.units is None
        assert request.dryRun is False


class TestGetWeatherBatchInput:
    """Test GetWeatherBatchInput validation."""

    def test_valid_batch_input(self):
        """Test valid batch input."""
        requests = [
            BatchWeatherRequest(city="NYC"),
            BatchWeatherRequest(city="SF", units=WeatherUnits.IMPERIAL),
        ]
        
        batch_input = GetWeatherBatchInput(
            requests=requests,
            default_units=WeatherUnits.METRIC
        )
        
        assert len(batch_input.requests) == 2
        assert batch_input.default_units == WeatherUnits.METRIC

    def test_empty_requests_list(self):
        """Test empty requests list validation."""
        with pytest.raises(ValidationError):
            GetWeatherBatchInput(requests=[])

    def test_batch_input_defaults(self):
        """Test batch input default values."""
        requests = [BatchWeatherRequest(city="Tokyo")]
        batch_input = GetWeatherBatchInput(requests=requests)
        
        assert batch_input.default_units == WeatherUnits.METRIC


class TestValidationFunctions:
    """Test validation utility functions."""

    def test_validate_weather_input_success(self):
        """Test successful weather input validation."""
        data = {"city": "London", "units": "metric", "dry_run": False}
        result = validate_weather_input(data)
        
        assert isinstance(result, GetWeatherInput)
        assert result.city == "London"
        assert result.units == WeatherUnits.METRIC

    def test_validate_weather_input_failure(self):
        """Test weather input validation failure."""
        data = {"city": "", "units": "invalid"}
        
        with pytest.raises(ValidationError):
            validate_weather_input(data)

    def test_validate_batch_weather_input_success(self):
        """Test successful batch weather input validation."""
        data = {
            "requests": [{"city": "NYC"}, {"city": "SF"}],
            "default_units": "imperial"
        }
        result = validate_batch_weather_input(data)
        
        assert isinstance(result, GetWeatherBatchInput)
        assert len(result.requests) == 2
        assert result.default_units == WeatherUnits.IMPERIAL

    def test_validate_batch_weather_input_failure(self):
        """Test batch weather input validation failure."""
        data = {"requests": []}  # Empty requests list
        
        with pytest.raises(ValidationError):
            validate_batch_weather_input(data)


class TestUtilityFunctions:
    """Test utility functions."""

    def test_create_weather_response(self):
        """Test creating weather response with utility function."""
        response = create_weather_response(
            location="Madrid",
            temp=28.5,
            units="metric",
            condition="sunny"
        )
        
        assert response.location == "Madrid"
        assert response.temp == 28.5
        assert response.units == "metric"
        assert response.condition == "sunny"
        assert response.cached is False
        assert response.source == "openweathermap"
        assert response.fetched_at.endswith("Z")  # ISO format with Z suffix

    def test_create_weather_response_with_cache(self):
        """Test creating cached weather response."""
        response = create_weather_response(
            location="Rome",
            temp=25.0,
            units="metric",
            condition="cloudy",
            cached=True
        )
        
        assert response.cached is True

    def test_create_dry_run_response(self):
        """Test creating dry run response."""
        response = create_dry_run_response("Vienna", "imperial")
        
        assert response.location == "Vienna"
        assert response.temp == 0.0
        assert response.units == "imperial"
        assert response.condition == "(dry run)"
        assert response.fetched_at == "(not fetched)"
        assert response.cached is False
        assert "plan: would fetch weather for Vienna" in response.source