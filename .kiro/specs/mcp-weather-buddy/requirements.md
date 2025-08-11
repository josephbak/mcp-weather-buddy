# Requirements Document

## Introduction

The MCP Weather Buddy is a minimal Model Context Protocol (MCP) server that provides weather information through a standardized interface. The system will expose tools for fetching current weather data, resources for configuration discovery, and prompts for consistent response formatting. This project serves as a learning platform for MCP server-side primitives including tools, resources, prompts, authentication, caching, and error handling in a compact, realistic implementation.

## Requirements

### Requirement 1

**User Story:** As a developer using an MCP client, I want to fetch current weather data for a single city, so that I can integrate real-time weather information into my applications.

#### Acceptance Criteria

1. WHEN I call the `get_weather` tool with a valid city name THEN the system SHALL return current weather data including temperature, condition, and timestamp
2. WHEN I specify units parameter (metric, imperial, standard) THEN the system SHALL return temperature in the requested unit system
3. WHEN I set dryRun to true THEN the system SHALL return a preview payload without making external API calls
4. WHEN I request weather for the same city within 10 minutes THEN the system SHALL return cached data with cached flag set to true
5. IF I provide an invalid city name THEN the system SHALL return an INVALID_ARGUMENT error
6. IF the external weather API is unavailable THEN the system SHALL return an UNAVAILABLE error

### Requirement 2

**User Story:** As a developer, I want to fetch weather data for multiple cities in a single request, so that I can efficiently retrieve weather information for multiple locations.

#### Acceptance Criteria

1. WHEN I call the `get_weather_batch` tool with multiple city requests THEN the system SHALL return weather data for all valid cities
2. WHEN some cities in the batch are invalid THEN the system SHALL return partial results with errors mapped by request index
3. WHEN I specify default_units parameter THEN the system SHALL apply these units to requests that don't specify their own units
4. WHEN individual requests have dryRun set THEN the system SHALL honor the dryRun flag for those specific requests

### Requirement 3

**User Story:** As an MCP client, I want to discover available configuration options and supported locations, so that I can understand the server's capabilities and constraints.

#### Acceptance Criteria

1. WHEN I request the `config://unit-options` resource THEN the system SHALL return available unit systems with descriptions
2. WHEN I request the `config://supported-locations` resource THEN the system SHALL return a list of supported cities with aliases
3. WHEN I access these resources THEN the system SHALL return well-structured JSON data that follows the defined schema

### Requirement 4

**User Story:** As a user of weather data, I want consistent, friendly formatting of weather information, so that the data is presented in a human-readable way.

#### Acceptance Criteria

1. WHEN I use the `friendly_weather_summary` prompt THEN the system SHALL generate a concise paragraph with temperature, condition, and helpful suggestions
2. WHEN the prompt is invoked THEN the system SHALL include proper units in the output
3. WHEN weather conditions warrant it THEN the system SHALL provide relevant suggestions like bringing an umbrella or sunscreen

### Requirement 5

**User Story:** As a system administrator, I want the weather server to handle authentication and rate limiting securely, so that the service remains available and secure.

#### Acceptance Criteria

1. WHEN the server starts THEN the system SHALL require OPENWEATHER_API_KEY environment variable to be set
2. IF the API key is missing THEN the system SHALL return FAILED_PRECONDITION error for weather requests
3. WHEN logging API interactions THEN the system SHALL never log the API key
4. WHEN processing city names THEN the system SHALL enforce maximum length and safe character set validation

### Requirement 6

**User Story:** As a developer monitoring the system, I want comprehensive error handling and logging, so that I can troubleshoot issues and monitor system performance.

#### Acceptance Criteria

1. WHEN any tool is invoked THEN the system SHALL log the interaction with timestamp, tool name, duration, and status
2. WHEN errors occur THEN the system SHALL return structured error responses with appropriate MCP error codes
3. WHEN network timeouts occur THEN the system SHALL return UNAVAILABLE error with helpful message
4. WHEN external API returns unexpected data THEN the system SHALL return INTERNAL error

### Requirement 7

**User Story:** As a developer, I want efficient caching of weather data, so that I can reduce API calls and improve response times.

#### Acceptance Criteria

1. WHEN weather data is fetched THEN the system SHALL cache the result for 10 minutes using city and units as cache key
2. WHEN cached data is returned THEN the system SHALL set the cached flag to true in the response
3. WHEN cache expires THEN the system SHALL fetch fresh data from the external API
4. WHEN the system restarts THEN the cache SHALL be cleared (in-memory cache)

### Requirement 8

**User Story:** As a developer integrating with the MCP server, I want the server to run over stdio transport, so that I can use it with standard MCP client implementations.

#### Acceptance Criteria

1. WHEN the server starts THEN the system SHALL be discoverable by MCP clients over stdio transport
2. WHEN tools are called THEN the system SHALL validate input against defined JSON schemas
3. WHEN responses are returned THEN the system SHALL conform to the defined output schemas
4. WHEN the server is queried for capabilities THEN the system SHALL expose all registered tools, resources, and prompts