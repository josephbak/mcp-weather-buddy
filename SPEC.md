# MCP Weather Buddy — SPEC

## Overview
A minimal **Model Context Protocol (MCP)** server that exposes:
- **Tools** for fetching current weather (single + batch)
- **Resources** that document supported inputs
- **Prompts** for consistent answer formatting

Primary goal: learn MCP’s **server-side primitives** (tools, resources, prompts), auth, caching, and error surfaces in a realistic but compact project.

---

## Goals / Non-Goals
**Goals**
- End-to-end tool invocation over MCP (stdio transport).
- Clean schemas with validation.
- Secrets via env vars.
- Caching + explicit freshness signal.
- Clear, structured errors.
- Small, readable codebase.

**Non-Goals**
- Full forecast models, alerts, historical data.
- Complex geocoding/disambiguation.
- Multi-tenant auth or persistence beyond in-memory cache.

---

## Runtime & Environment
- **Language:** Python 3.10+
- **Package manager:** uv (venv + runs)
- **Transport:** MCP stdio (HTTP optional)
- **Dependencies (suggested):**  `mcp`, `httpx`, `pydantic`, `python-dotenv`
- **Env vars:** `OPENWEATHER_API_KEY` (required for live calls)

---

## High-Level Architecture
- **MCP Server** registers:
  - Tools: `get_weather`, `get_weather_batch`
  - Resources: `config://unit-options`, `config://supported-locations`
  - Prompt: `friendly_weather_summary`
- **HTTP client** (OpenWeatherMap) with timeout & basic retry (optional).
- **In-memory cache** keyed by `(city, units)` with TTL=10m.
- **Logger** emits JSON lines (one per tool invocation).

---

## Tools (APIs)

### 1) `get_weather`
**Purpose:** Fetch current weather for a single city.

**Input schema (JSON Schema):**
```json
{
  "type": "object",
  "required": ["city"],
  "properties": {
    "city": { "type": "string", "minLength": 1 },
    "units": { "type": "string", "enum": ["metric", "imperial", "standard"], "default": "metric" },
    "dryRun": { "type": "boolean", "default": false }
  },
  "additionalProperties": false
}
```

**Output schema:**
```json
{
  "type": "object",
  "required": ["location", "temp", "units", "condition", "fetchedAt"],
  "properties": {
    "location": { "type": "string" },
    "temp": { "type": "number" },
    "units": { "type": "string", "enum": ["metric", "imperial", "standard"] },
    "condition": { "type": "string" },
    "fetchedAt": { "type": "string", "description": "UTC ISO8601 timestamp" },
    "cached": { "type": "boolean", "default": false },
    "source": { "type": "string", "default": "openweathermap" }
  },
  "additionalProperties": false
}
```

**Behavior:**
- If `dryRun=true`: **no network call**. Return a preview payload (`temp=0`, `condition="(dry run)"`, `fetchedAt="(not fetched)"`, `source="plan: …"`).
- If cache hit: return cached result with `"cached": true`.
- Else: call OpenWeatherMap `GET /data/2.5/weather?q={city}&units={units}&appid={key}`.
- Normalize fields; map weather description to lowercase string.

**Errors (map to MCP tool errors):**
- `INVALID_ARGUMENT`: empty/invalid `city`, bad `units`.
- `FAILED_PRECONDITION`: missing `OPENWEATHER_API_KEY`.
- `UNAVAILABLE`: network issues/timeout.
- `NOT_FOUND`: API 404 (unknown city).
- `INTERNAL`: unexpected response shape.

---

### 2) `get_weather_batch`
**Purpose:** Efficient multi-city fetch with partial success.

**Input schema:**
```json
{
  "type": "object",
  "required": ["requests"],
  "properties": {
    "requests": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["city"],
        "properties": {
          "city": { "type": "string", "minLength": 1 },
          "units": { "type": "string", "enum": ["metric", "imperial", "standard"] },
          "dryRun": { "type": "boolean" }
        },
        "additionalProperties": false
      },
      "minItems": 1
    },
    "default_units": { "type": "string", "enum": ["metric", "imperial", "standard"], "default": "metric" }
  },
  "additionalProperties": false
}
```

**Output schema:**
```json
{
  "type": "object",
  "required": ["results", "errors"],
  "properties": {
    "results": {
      "type": "array",
      "items": { "$ref": "#/definitions/WeatherResult" }
    },
    "errors": {
      "type": "object",
      "additionalProperties": { "type": "string" },
      "description": "Map of request index -> error message"
    }
  },
  "definitions": {
    "WeatherResult": {
      "type": "object",
      "required": ["location", "temp", "units", "condition", "fetchedAt"],
      "properties": {
        "location": { "type": "string" },
        "temp": { "type": "number" },
        "units": { "type": "string", "enum": ["metric", "imperial", "standard"] },
        "condition": { "type": "string" },
        "fetchedAt": { "type": "string" },
        "cached": { "type": "boolean" },
        "source": { "type": "string" }
      },
      "additionalProperties": false
    }
  }
}
```

**Behavior:**
- Iterate requests; apply `units=request.units || default_units`.
- Each element calls `get_weather` internally (honors cache & dryRun).
- Aggregate successes in `results`; collect per-index failures in `errors`.

---

## Resources

### `config://unit-options`
**Shape:**
```json
{
  "units": ["standard", "metric", "imperial"],
  "default": "metric",
  "notes": {
    "standard": "Kelvin",
    "metric": "Celsius",
    "imperial": "Fahrenheit"
  }
}
```
**Purpose:** Lets clients discover allowed units and defaults.

### `config://supported-locations`
**Shape (example):**
```json
{
  "default_units": "metric",
  "cities": [
    { "name": "New York", "country": "US", "aliases": ["NYC", "New York City"] },
    { "name": "San Francisco", "country": "US", "aliases": ["SF"] },
    { "name": "London", "country": "GB", "aliases": [] },
    { "name": "Paris", "country": "FR", "aliases": [] },
    { "name": "Tokyo", "country": "JP", "aliases": [] }
  ]
}
```
**Purpose:** Demonstrates read-only knowledge. (Optional: tool may normalize aliases using this list.)

---

## Prompts

### `friendly_weather_summary`
**Inputs:** `{ location, when, temp, units, condition, fetchedAt }`  
**Output:** A single short paragraph, friendly tone, mentions units, offers a tiny suggestion (umbrella/sunscreen) if relevant.  
**Template (example):**
```
You are a friendly weather assistant.

Given:
- location: {location}
- when: {when}
- temp: {temp}
- units: {units}
- condition: {condition}
- fetchedAt: {fetchedAt}

Write one concise paragraph that states the temperature with units, names the condition, and adds a brief suggestion if useful.
```

---

## Caching
- **Type:** in-memory
- **Key:** `lower(city) + "::" + units`
- **TTL:** 600 seconds
- **Signal:** Responses include `"cached": true` on cache hits.

---

## External API Contract
- **Provider:** OpenWeatherMap (Current Weather endpoint)
- **URL:** `https://api.openweathermap.org/data/2.5/weather`
- **Query params:** `q`, `units`, `appid`
- **Timeout:** 10s total
- **Basic retry:** optional, 1–2 retries on transient 5xx.

---

## Error Model (server → client)
Return meaningful, recoverable errors:
- `INVALID_ARGUMENT` — bad/missing input.
- `FAILED_PRECONDITION` — missing API key.
- `NOT_FOUND` — city not found.
- `UNAVAILABLE` — timeout/network.
- `INTERNAL` — unexpected API response shape.

**Error payload shape (suggested):**
```json
{
  "code": "INVALID_ARGUMENT",
  "message": "city is required",
  "details": { "field": "city" }
}
```

---

## Logging (observability)
- **Format:** JSON line per tool invocation.
- **Fields:** `ts`, `tool`, `argsHash`, `city`, `units`, `durationMs`, `fromCache`, `status` (`ok|error`), `errorCode?`.
- **Sink:** stdout (dev) or file (prod-like).

---

## Security & Guardrails
- Read API key from env; never log it.
- Enforce `city` max length (e.g., 100 chars) and safe charset.
- Implement `dryRun` to preview without side effects.
- Optional: simple per-minute rate limit (e.g., 60 calls).

---

## Acceptance Scenarios
1. **Resource discovery** — “List supported locations.” → Returns `config://supported-locations`.
2. **Happy path (single)** — “Weather in Tokyo now in metric.” → Real temp/condition, `"cached": false`.
3. **Cache hit** — Repeat within 10m → `"cached": true`.
4. **Dry run** — “Preview Madrid request.” → No network; returns plan payload.
5. **Batch with partials** — NYC, SF, InvalidCity → results for 2; `errors:{ "2":"NOT_FOUND …" }`.
6. **Missing key** — No `OPENWEATHER_API_KEY` → `FAILED_PRECONDITION`.
7. **Timeout** — Simulate network issue → `UNAVAILABLE` with helpful message.

---

## Suggested Repo Layout
```
mcp-weather-buddy/
  README.md
  pyproject.toml
  .env.example
  src/weather_buddy/
    __init__.py
    server.py               # registers tools/resources/prompts; runs stdio
    tools/weather.py        # get_weather, get_weather_batch
    resources/*.json        # unit-options, supported-locations
    prompts/friendly-summary.txt
  tests/
    test_tools.py
```

---

## Definition of Done
- Server runs over stdio and is discoverable by an MCP client.
- Both tools pass schema validation and handle errors cleanly.
- Resources are readable and used by the LLM for self-orientation.
- Prompt produces consistent one-paragraph summaries.
- Cache works and signals freshness.
- Basic tests for cache + at least one error path.
