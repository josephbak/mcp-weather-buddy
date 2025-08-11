# Implementation Plan

- [x] 1. Set up project structure and core dependencies
  - Create Python project structure with src/weather_buddy directory
  - Set up pyproject.toml with MCP, httpx, pydantic, and python-dotenv dependencies
  - Create __init__.py files for proper package structure
  - Set up .env.example file with required environment variables
  - _Requirements: 8.1, 5.1_

- [x] 2. Implement data models and validation
  - Create models.py with WeatherResponse, BatchWeatherResponse, and CacheEntry dataclasses
  - Implement Pydantic models for input validation with proper JSON schemas
  - Add validation functions for city names, units, and other input parameters
  - Write unit tests for all data model validation scenarios
  - _Requirements: 1.1, 1.5, 2.2, 8.3_

- [ ] 3. Create cache management system
  - Implement CacheManager class with get, set, and key generation methods
  - Add TTL-based expiration logic with lazy cleanup on access
  - Implement cache key generation using city and units format
  - Write comprehensive unit tests for cache hit, miss, and expiration scenarios
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [ ] 4. Build HTTP client for external API integration
  - Create WeatherAPIClient class with OpenWeatherMap API integration
  - Implement request timeout, retry logic, and error handling
  - Add response mapping from OpenWeatherMap format to internal WeatherResponse model
  - Write unit tests with mocked HTTP responses for all API scenarios
  - _Requirements: 1.1, 1.6, 6.3, 6.4_

- [ ] 5. Implement core weather tools
- [ ] 5.1 Create get_weather tool implementation
  - Implement single city weather fetching with cache integration
  - Add dry run mode that returns preview data without API calls
  - Implement proper error handling with MCP error code mapping
  - Write unit tests covering all input validation and error scenarios
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_

- [ ] 5.2 Create get_weather_batch tool implementation
  - Implement batch processing that calls get_weather internally for each request
  - Add partial success handling with results and errors separation
  - Implement default_units parameter application logic
  - Write unit tests for batch scenarios including partial failures
  - _Requirements: 2.1, 2.2, 2.3, 2.4_

- [ ] 6. Create configuration resources
  - Create resources/unit-options.json with available units and descriptions
  - Create resources/supported-locations.json with sample cities and aliases
  - Implement resource loading and serving functionality
  - Write tests to verify resource content and accessibility
  - _Requirements: 3.1, 3.2, 3.3_

- [ ] 7. Implement weather summary prompt
  - Create prompts/friendly-summary.txt template file
  - Implement prompt registration and template variable substitution
  - Add logic to generate friendly weather summaries with suggestions
  - Write tests for prompt rendering with various weather conditions
  - _Requirements: 4.1, 4.2, 4.3_

- [ ] 8. Build MCP server integration
  - Create server.py with MCP server setup and stdio transport
  - Implement tool registration for get_weather and get_weather_batch
  - Add resource registration for configuration endpoints
  - Implement prompt registration for weather summary template
  - _Requirements: 8.1, 8.2, 8.4_

- [ ] 9. Add comprehensive logging system
  - Implement JSON logger with structured log entries for tool invocations
  - Add logging for cache hits/misses, API calls, and error scenarios
  - Ensure API keys are never logged in any context
  - Write tests to verify log output format and content
  - _Requirements: 6.1, 6.2, 5.3_

- [ ] 10. Implement security and validation measures
  - Add environment variable validation for API key at startup
  - Implement input sanitization for city names with length and character limits
  - Add optional rate limiting functionality for API calls
  - Write security-focused tests for input validation and API key handling
  - _Requirements: 5.1, 5.2, 5.4_

- [ ] 11. Create comprehensive test suite
  - Write integration tests for full MCP protocol communication
  - Add end-to-end tests covering complete request/response cycles
  - Implement mock API server for testing external API integration
  - Create test scenarios for all acceptance criteria from requirements
  - _Requirements: 1.1-1.6, 2.1-2.4, 3.1-3.3, 4.1-4.3, 5.1-5.4, 6.1-6.4, 7.1-7.4, 8.1-8.4_

- [ ] 12. Wire everything together and create main entry point
  - Integrate all components in server.py main function
  - Add proper error handling and graceful shutdown
  - Create command-line interface for running the MCP server
  - Write final integration tests to verify complete system functionality
  - _Requirements: 8.1, 8.2, 8.3, 8.4_