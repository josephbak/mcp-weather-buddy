# Design Document

## Overview

The MCP Weather Buddy is a Python-based Model Context Protocol server that provides weather information through standardized MCP interfaces. The system follows a modular architecture with clear separation between MCP protocol handling, weather data fetching, caching, and external API integration.

## Architecture

### High-Level Components

```mermaid
graph TB
    Client[MCP Client] --> Server[MCP Server]
    Server --> Tools[Weather Tools]
    Server --> Resources[Config Resources]
    Server --> Prompts[Weather Prompts]
    
    Tools --> Cache[In-Memory Cache]
    Tools --> API[OpenWeatherMap API]
    Tools --> Logger[JSON Logger]
    
    Cache --> Storage[(Memory Store)]
    API --> External[api.openweathermap.org]
```

### Component Responsibilities

- **MCP Server**: Handles protocol communication, registers tools/resources/prompts
- **Weather Tools**: Implements `get_weather` and `get_weather_batch` functionality
- **Cache Manager**: Manages in-memory caching with TTL expiration
- **HTTP Client**: Handles external API communication with timeout and retry logic
- **Config Resources**: Provides static configuration data for client discovery
- **Logger**: Structured logging for observability and debugging

## Components and Interfaces

### 1. MCP Server (`server.py`)

**Purpose**: Main entry point that registers MCP capabilities and handles stdio transport

**Key Methods**:
- `register_tools()`: Registers weather tools with MCP server
- `register_resources()`: Registers configuration resources
- `register_prompts()`: Registers weather summary prompt
- `main()`: Starts stdio server loop

**Dependencies**: MCP SDK, weather tools, resources, prompts

### 2. Weather Tools (`tools/weather.py`)

**Purpose**: Core business logic for weather data retrieval

**Classes**:
- `WeatherTool`: Base class with common functionality
- `GetWeatherTool`: Single city weather fetching
- `GetWeatherBatchTool`: Multi-city weather fetching

**Key Methods**:
- `get_weather(city, units, dry_run)`: Fetches weather for single city
- `get_weather_batch(requests, default_units)`: Handles batch requests
- `_fetch_from_api(city, units)`: External API integration
- `_validate_input(data)`: Input schema validation

### 3. Cache Manager (`cache.py`)

**Purpose**: In-memory caching with TTL support

**Interface**:
```python
class CacheManager:
    def get(self, key: str) -> Optional[dict]
    def set(self, key: str, value: dict, ttl: int = 600) -> None
    def _generate_key(self, city: str, units: str) -> str
    def _is_expired(self, entry: dict) -> bool
```

**Cache Key Format**: `{city.lower()}::{units}`

### 4. HTTP Client (`http_client.py`)

**Purpose**: Handles external API communication with proper error handling

**Interface**:
```python
class WeatherAPIClient:
    def __init__(self, api_key: str, timeout: int = 10)
    def fetch_weather(self, city: str, units: str) -> dict
    def _handle_api_errors(self, response) -> None
    def _retry_request(self, url: str, params: dict) -> dict
```

### 5. Resources (`resources/`)

**Static JSON files**:
- `unit-options.json`: Available unit systems and descriptions
- `supported-locations.json`: Sample cities with aliases

**Access Pattern**: Resources loaded at startup and served via MCP resource protocol

### 6. Prompts (`prompts/`)

**Template file**: `friendly-summary.txt`
**Purpose**: Consistent weather summary formatting
**Input Variables**: location, temp, units, condition, fetchedAt

## Data Models

### Weather Response Model

```python
@dataclass
class WeatherResponse:
    location: str
    temp: float
    units: str  # "metric" | "imperial" | "standard"
    condition: str
    fetched_at: str  # ISO8601 UTC timestamp
    cached: bool = False
    source: str = "openweathermap"
```

### Batch Response Model

```python
@dataclass
class BatchWeatherResponse:
    results: List[WeatherResponse]
    errors: Dict[int, str]  # request_index -> error_message
```

### Cache Entry Model

```python
@dataclass
class CacheEntry:
    data: WeatherResponse
    timestamp: float
    ttl: int = 600
```

## Error Handling

### Error Code Mapping

| Scenario | MCP Error Code | HTTP Status | Description |
|----------|---------------|-------------|-------------|
| Missing city parameter | INVALID_ARGUMENT | 400 | Required field validation |
| Invalid units value | INVALID_ARGUMENT | 400 | Enum validation failure |
| Missing API key | FAILED_PRECONDITION | 412 | Environment setup issue |
| City not found | NOT_FOUND | 404 | OpenWeatherMap 404 response |
| API timeout | UNAVAILABLE | 503 | Network connectivity issue |
| Malformed API response | INTERNAL | 500 | Unexpected data structure |

### Error Response Structure

```python
@dataclass
class MCPError:
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
```

## External API Integration

### OpenWeatherMap API

**Endpoint**: `https://api.openweathermap.org/data/2.5/weather`

**Request Parameters**:
- `q`: City name
- `units`: Temperature unit system
- `appid`: API key from environment

**Response Mapping**:
```python
def map_api_response(api_data: dict) -> WeatherResponse:
    return WeatherResponse(
        location=api_data["name"],
        temp=api_data["main"]["temp"],
        units=units,
        condition=api_data["weather"][0]["description"].lower(),
        fetched_at=datetime.utcnow().isoformat(),
        source="openweathermap"
    )
```

### Retry Strategy

- **Max retries**: 2
- **Retry conditions**: 5xx status codes, connection timeouts
- **Backoff**: Linear (1s, 2s)
- **Timeout**: 10 seconds total

## Caching Strategy

### Cache Implementation

- **Storage**: In-memory dictionary
- **Key format**: `{city.lower()}::{units}`
- **TTL**: 600 seconds (10 minutes)
- **Eviction**: Lazy expiration on access

### Cache Behavior

1. **Cache Hit**: Return cached data with `cached: true`
2. **Cache Miss**: Fetch from API, store in cache, return with `cached: false`
3. **Cache Expired**: Remove entry, fetch fresh data, update cache

## Testing Strategy

### Unit Tests

**Test Categories**:
- **Schema Validation**: Input/output schema compliance
- **Cache Functionality**: TTL expiration, key generation, hit/miss scenarios
- **Error Handling**: All error code paths and edge cases
- **API Integration**: Mock external API responses
- **Batch Processing**: Partial success scenarios

**Key Test Cases**:
```python
def test_get_weather_valid_input()
def test_get_weather_invalid_city()
def test_get_weather_cache_hit()
def test_get_weather_cache_expired()
def test_get_weather_api_timeout()
def test_batch_partial_success()
def test_dry_run_mode()
```

### Integration Tests

- **MCP Protocol**: Tool registration and invocation
- **End-to-End**: Full request/response cycle
- **Resource Access**: Configuration resource retrieval
- **Prompt Execution**: Template rendering with sample data

### Test Environment

- **Mock API**: Use `httpx_mock` for external API simulation
- **Test Data**: Predefined weather responses for consistent testing
- **Environment**: Isolated test environment with mock API keys

## Security Considerations

### API Key Management

- **Storage**: Environment variable only
- **Logging**: Never log API key in any context
- **Validation**: Check presence at startup, fail fast if missing

### Input Validation

- **City names**: Max length 100 characters, alphanumeric + spaces/hyphens
- **Units**: Strict enum validation
- **Rate limiting**: Optional per-minute request limit (60 requests/minute)

### Error Information

- **External errors**: Sanitize API error messages before returning
- **Internal errors**: Log full details internally, return generic message to client

## Deployment and Configuration

### Environment Variables

```bash
OPENWEATHER_API_KEY=your_api_key_here  # Required
LOG_LEVEL=INFO                         # Optional, default INFO
CACHE_TTL=600                         # Optional, default 600 seconds
API_TIMEOUT=10                        # Optional, default 10 seconds
```

### Project Structure

```
mcp-weather-buddy/
├── src/weather_buddy/
│   ├── __init__.py
│   ├── server.py              # MCP server setup
│   ├── tools/
│   │   ├── __init__.py
│   │   └── weather.py         # Weather tools implementation
│   ├── cache.py               # Cache manager
│   ├── http_client.py         # API client
│   ├── models.py              # Data models
│   ├── resources/
│   │   ├── unit-options.json
│   │   └── supported-locations.json
│   └── prompts/
│       └── friendly-summary.txt
├── tests/
│   ├── test_tools.py
│   ├── test_cache.py
│   └── test_integration.py
├── pyproject.toml
├── .env.example
└── README.md
```