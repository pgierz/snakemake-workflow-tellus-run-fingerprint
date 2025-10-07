# Tellus Error Handling Architecture - Executive Summary

**Agent 2 Deliverable - Iteration 1**
**Date:** 2025-10-07

---

## Overview

This document summarizes the error handling architecture designed for the Tellus API client integration. The full specification is in `TELLUS_ERROR_HANDLING_ARCHITECTURE.md`.

---

## Key Design Decisions

### 1. Exception Hierarchy (12 Exception Classes)

**Base Class:**
- `TellusClientError` - Base with rich attributes (error_code, context, timestamp, retryable flag)

**Network Errors (Retryable):**
- `TellusConnectionError` - Connection failures
- `TellusTimeoutError` - Request timeouts

**Authentication Errors (Non-Retryable):**
- `TellusAuthenticationError` - Invalid credentials
- `TellusAuthorizationError` - Insufficient permissions

**Data Errors (Non-Retryable):**
- `TellusValidationError` - Schema/validation failures
- `TellusResourceNotFoundError` - 404 errors
- `TellusConflictError` - Duplicate/state conflicts

**Upload Errors (Conditionally Retryable):**
- `TellusUploadError` - File upload failures

**Server Errors (Retryable):**
- `TellusServerError` - 5xx errors
- `TellusRateLimitError` - 429 rate limiting

**Configuration Errors (Non-Retryable):**
- `TellusConfigurationError` - Client misconfiguration

### 2. Retry Strategy

**Algorithm:** Exponential backoff with jitter
- Initial delay: 1 second
- Multiplier: 2.0 (doubles each attempt)
- Max delay: 30 seconds
- Jitter: 10% randomness
- Max attempts: 3 (configurable)
- Total timeout: 30 seconds (configurable)

**Example delays:**
- Attempt 1: Immediate
- Attempt 2: ~1s delay
- Attempt 3: ~2s delay
- Total: ~3s backoff

**Retryable Exceptions:**
- `TellusConnectionError` - Yes
- `TellusTimeoutError` - Yes
- `TellusServerError` - Yes
- `TellusRateLimitError` - Yes (respects Retry-After header)
- `TellusUploadError` - Configurable
- All authentication/validation errors - No

### 3. Circuit Breaker Pattern

**Purpose:** Prevent cascading failures

**States:**
- CLOSED: Normal operation
- OPEN: Too many failures, fail fast
- HALF_OPEN: Testing recovery

**Configuration:**
- Failure threshold: 5 consecutive failures
- Recovery timeout: 60 seconds
- Half-open success threshold: 2 successful requests

### 4. Graceful Degradation

**Three Configuration States:**

```yaml
# State 1: Disabled (no errors)
tellus:
  enabled: false

# State 2: Enabled but optional (log warnings, continue)
tellus:
  enabled: true
  required: false  # Default

# State 3: Enabled and required (fail workflow)
tellus:
  enabled: true
  required: true
```

**Behavior:**
- If `enabled: false` → Skip silently (DEBUG log)
- If `enabled: true, required: false` → Log WARNING, continue workflow
- If `enabled: true, required: true` → Log ERROR, raise exception

### 5. Error Message Templates

All error messages follow this structure:

```
[ERROR_CODE] Brief description

Details:
  - Key: value
  - Key: value

Troubleshooting:
  1. First diagnostic step
  2. Fix suggestion
  3. Where to get help

See also: <link to docs>
```

**Example:**
```
Cannot connect to Tellus API at http://localhost:8000.

Troubleshooting:
  1. Check if Tellus server is running: curl http://localhost:8000/health
  2. Verify TELLUS_API_URL environment variable
  3. Check network connectivity

See also: docs/guides/tellus_integration.md#troubleshooting
```

### 6. Logging Strategy

**Log Levels by Operation:**

| Operation | Success | Retry Attempt | Failure (Optional) | Failure (Required) |
|-----------|---------|---------------|-------------------|-------------------|
| Connection | DEBUG | DEBUG | WARNING | ERROR |
| API Call | INFO | DEBUG | WARNING | ERROR |
| Upload | INFO | DEBUG | WARNING | ERROR |
| Validation | N/A | N/A | WARNING | ERROR |

**Key Principle:** DEBUG for retries (avoid log spam), WARNING for optional failures, ERROR for required failures.

---

## HTTP Status Code Mapping

| Status | Exception | Retryable |
|--------|-----------|-----------|
| 400 | `TellusValidationError` | No |
| 401 | `TellusAuthenticationError` | No |
| 403 | `TellusAuthorizationError` | No |
| 404 | `TellusResourceNotFoundError` | No |
| 409 | `TellusConflictError` | No |
| 422 | `TellusValidationError` | No |
| 429 | `TellusRateLimitError` | Yes |
| 500 | `TellusServerError` | Yes |
| 502 | `TellusServerError` | Yes |
| 503 | `TellusServerError` | Yes |
| 504 | `TellusTimeoutError` | Yes |

---

## Integration with Agent 1 (API Client)

### Required Integration Points

**1. Client Initialization:**
```python
class TellusClient:
    def __init__(self, config: TellusConfig):
        self.logger = setup_tellus_logging(...)
        self.backoff = ExponentialBackoff(...)
        self.circuit_breaker = CircuitBreaker(...)
```

**2. HTTP Request Method:**
```python
def _make_request(self, method, endpoint, **kwargs):
    try:
        response = requests.request(...)
        if not response.ok:
            raise parse_http_error(response, url)
        return response
    except TellusClientError:
        raise
    except Exception as e:
        raise parse_network_error(e, url)
```

**3. Retry Decorator:**
```python
@with_retries(max_attempts=3, timeout=30.0)
def create_simulation(self, data: dict) -> dict:
    response = self._make_request("POST", "/api/simulations", json=data)
    return response.json()
```

**4. Optional Operation Wrapper:**
```python
def register_simulation(self, data: dict) -> Optional[str]:
    if not self.config.enabled:
        return None

    try:
        result = self.create_simulation(data)
        return result["id"]
    except TellusClientError as e:
        if self.config.required:
            raise
        else:
            self.logger.warning(f"Registration failed (optional): {e}")
            return None
```

### Agent 1 Method Signatures

All these methods should have error handling:

```python
# Core operations
def create_simulation(self, data: dict) -> dict
def get_simulation(self, sim_id: str) -> dict
def update_simulation(self, sim_id: str, data: dict) -> dict
def delete_simulation(self, sim_id: str) -> None

# Location management
def create_location(self, sim_id: str, location_data: dict) -> dict
def list_locations(self, sim_id: str) -> List[dict]

# File operations
def upload_fingerprint(self, sim_id: str, file_path: Path) -> dict
def upload_file(self, sim_id: str, file_path: Path, metadata: dict) -> dict
def list_files(self, sim_id: str) -> List[dict]

# Health check
def health_check(self) -> bool
```

---

## Configuration Schema

Agent 3 (Configuration Design) should provide these parameters:

```yaml
tellus:
  # Core settings
  enabled: true
  required: false
  api_url: "http://localhost:8000"
  api_key: null  # Optional, or from TELLUS_API_KEY env var

  # Retry settings
  timeout: 30.0
  max_retries: 3
  retry_backoff:
    base_delay: 1.0
    multiplier: 2.0
    max_delay: 30.0
    jitter_factor: 0.1

  # Circuit breaker
  circuit_breaker:
    enabled: true
    failure_threshold: 5
    recovery_timeout: 60.0
    half_open_success_threshold: 2

  # Logging
  logging:
    level: "INFO"
    file: "logs/tellus_client.log"
    console: true

  # Upload limits
  upload:
    max_file_size_mb: 100
    chunk_size_kb: 1024
```

---

## Error Handling Flows

### Flow 1: Successful Request After Retry

```
User calls create_simulation()
  ↓
@with_retries decorator
  ↓
Circuit breaker check (CLOSED)
  ↓
HTTP request (timeout)
  ↓
Parse → TellusTimeoutError (retryable=True)
  ↓
Check: attempt 1/3, should retry? Yes
  ↓
Log DEBUG: "Retrying in 1s"
  ↓
Sleep 1s with jitter
  ↓
HTTP request (success)
  ↓
Log INFO: "Operation succeeded"
  ↓
Return result to user
```

### Flow 2: Authentication Error (Non-Retryable)

```
User calls create_simulation()
  ↓
HTTP request (401 Unauthorized)
  ↓
Parse → TellusAuthenticationError (retryable=False)
  ↓
Check: should retry? No
  ↓
Log ERROR: "Authentication failed"
  ↓
Check config.required? Yes
  ↓
Raise exception to user
```

### Flow 3: Graceful Degradation (Optional Tellus)

```
Workflow creates simulation
  ↓
Try to register with Tellus
  ↓
Connection to Tellus fails
  ↓
Raise TellusConnectionError
  ↓
Caught in register_simulation()
  ↓
Check config.required? No
  ↓
Log WARNING: "Tellus failed (optional)"
  ↓
Return None (no simulation ID)
  ↓
Workflow continues normally
  ↓
User sees: "✓ Simulation created ⚠ Tellus registration failed"
```

---

## Alignment with Agent 0 Requirements

✓ **Required exception classes implemented:**
- `TellusClientError` (base)
- `TellusConnectionError`
- `TellusAuthenticationError`
- `TellusUploadError`

✓ **Retry logic matches specification:**
- 3 attempts (configurable)
- Exponential backoff
- 30 second timeout (configurable)

✓ **Tellus is optional:**
- Graceful degradation strategy
- `enabled` and `required` flags
- Appropriate logging levels

✓ **Actionable error messages:**
- All errors include troubleshooting steps
- Links to documentation
- Specific diagnostic commands

✓ **Error messages reference documentation:**
- All templates link to `docs/guides/tellus_integration.md`
- Troubleshooting steps reference existing docs

✓ **Aligned with Tellus API errors:**
- HTTP status code mapping
- FastAPI error response parsing
- Field-level validation error extraction

---

## Implementation Checklist (Iteration 2)

When implementing this design:

- [ ] Create `workflow/scripts/tellus_client/exceptions.py`
  - [ ] Implement all 12 exception classes
  - [ ] Add `to_dict()` serialization
  - [ ] Add rich `__str__()` representations

- [ ] Create `workflow/scripts/tellus_client/retry.py`
  - [ ] Implement `ExponentialBackoff` class
  - [ ] Implement `should_retry()` decision function
  - [ ] Implement `@with_retries` decorator

- [ ] Create `workflow/scripts/tellus_client/circuit_breaker.py`
  - [ ] Implement `CircuitBreaker` class
  - [ ] Add state transitions (CLOSED → OPEN → HALF_OPEN)

- [ ] Create `workflow/scripts/tellus_client/error_parser.py`
  - [ ] Implement `parse_http_error()`
  - [ ] Implement `parse_network_error()`
  - [ ] Add HTTP status → exception mapping

- [ ] Create `workflow/scripts/tellus_client/logging.py`
  - [ ] Implement `setup_tellus_logging()`
  - [ ] Implement `log_operation()` structured logging

- [ ] Create `workflow/scripts/tellus_client/config.py`
  - [ ] Implement Pydantic models for configuration
  - [ ] Add validation logic
  - [ ] Add environment variable support

- [ ] Update Agent 1's `TellusClient` class
  - [ ] Add error handling to `_make_request()`
  - [ ] Apply `@with_retries` to public methods
  - [ ] Add circuit breaker integration
  - [ ] Add graceful degradation logic

- [ ] Write comprehensive tests
  - [ ] Test all exception types
  - [ ] Test retry logic with mocked delays
  - [ ] Test circuit breaker state transitions
  - [ ] Test graceful degradation scenarios
  - [ ] Test HTTP error parsing
  - [ ] Test configuration validation

- [ ] Update documentation
  - [ ] Add error reference to `docs/guides/tellus_integration.md`
  - [ ] Update troubleshooting guide with error codes
  - [ ] Add configuration examples
  - [ ] Add integration examples

---

## Key Benefits

1. **Resilient**: Automatic retries with exponential backoff
2. **Safe**: Circuit breaker prevents cascading failures
3. **Optional**: Graceful degradation when Tellus unavailable
4. **Observable**: Clear logging without noise
5. **Debuggable**: Rich error context and actionable messages
6. **Production-Ready**: Follows industry best practices
7. **Configurable**: All parameters tunable via config
8. **Maintainable**: Clean exception hierarchy and separation of concerns

---

## Questions for Other Agents

### For Agent 1 (API Interface):
- Do you need any additional exception types?
- Should we add bulk operation error handling (e.g., partial batch upload)?
- Do you need streaming upload support with progress tracking?

### For Agent 3 (Configuration):
- Should circuit breaker be opt-in or opt-out?
- Should we support per-endpoint timeout configuration?
- Do you need configuration profiles (dev, staging, prod)?

### For Agent 4 (Implementation):
- Should we create a custom logging formatter for structured logs?
- Do you need error metrics/monitoring integration (Prometheus, etc.)?
- Should we add error event hooks for custom handlers?

---

**End of Summary**

For complete details, see `TELLUS_ERROR_HANDLING_ARCHITECTURE.md`.
