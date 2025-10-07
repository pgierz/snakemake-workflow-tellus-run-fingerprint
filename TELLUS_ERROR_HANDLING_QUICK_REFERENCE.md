# Tellus Error Handling - Quick Reference Guide

**For Developers Implementing Agent 2's Design**

---

## Exception Quick Reference

### When to Use Each Exception

```python
# Connection failures (network issues)
raise TellusConnectionError("Cannot connect to...", url=url)

# Request timeouts
raise TellusTimeoutError("Request timed out", url=url, timeout=30.0)

# Invalid/missing API key
raise TellusAuthenticationError("Invalid API key", provided=True)

# Insufficient permissions
raise TellusAuthorizationError("Not authorized", resource="/api/simulations", action="create")

# Invalid request data
raise TellusValidationError("Invalid data", field_errors={"name": ["required"]})

# Resource doesn't exist
raise TellusResourceNotFoundError("Simulation not found", resource_id="sim_123")

# Duplicate/conflict
raise TellusConflictError("Simulation already exists", conflict_type="duplicate")

# File upload failures
raise TellusUploadError("Upload failed", file_path=path, retryable=True)

# Server errors (5xx)
raise TellusServerError("Server error", status_code=500, retry_after=60)

# Rate limiting
raise TellusRateLimitError("Rate limit exceeded", retry_after=60)

# Misconfiguration
raise TellusConfigurationError("Missing api_url", config_key="tellus.api_url")
```

---

## Code Snippets

### 1. Basic HTTP Request with Error Handling

```python
def _make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
    """Make HTTP request with error handling."""
    url = f"{self.base_url}{endpoint}"

    try:
        response = requests.request(
            method=method,
            url=url,
            timeout=self.timeout,
            **kwargs
        )

        # Parse HTTP errors
        if not response.ok:
            raise parse_http_error(response, url, self.timeout)

        return response

    except TellusClientError:
        raise  # Already parsed

    except Exception as e:
        raise parse_network_error(e, url)
```

### 2. Adding Retry Logic to a Method

```python
from tellus_client.retry import with_retries

@with_retries(max_attempts=3, timeout=30.0)
def create_simulation(self, data: dict) -> dict:
    """Create simulation with automatic retries."""
    response = self._make_request("POST", "/api/simulations", json=data)
    return response.json()
```

### 3. Optional Operation (Graceful Degradation)

```python
def register_simulation(self, data: dict) -> Optional[str]:
    """Register simulation (optional operation)."""
    if not self.config.enabled:
        self.logger.debug("Tellus disabled, skipping registration")
        return None

    try:
        result = self.create_simulation(data)
        self.logger.info(f"Registered simulation: {result['id']}")
        return result["id"]

    except TellusClientError as e:
        if self.config.required:
            self.logger.error(f"Registration failed (required): {e}")
            raise
        else:
            self.logger.warning(f"Registration failed (optional): {e.message}")
            return None
```

### 4. Using Circuit Breaker

```python
def _make_request_with_circuit_breaker(self, method, endpoint, **kwargs):
    """Make request through circuit breaker."""
    if self.circuit_breaker:
        return self.circuit_breaker.call(
            self._make_request,
            method,
            endpoint,
            **kwargs
        )
    else:
        return self._make_request(method, endpoint, **kwargs)
```

### 5. Parsing HTTP Errors

```python
def parse_http_error(response, url, timeout=None):
    """Parse HTTP error response into appropriate exception."""
    status = response.status_code

    # Try to extract error details from FastAPI response
    try:
        error_data = response.json()
        message = error_data.get("detail", response.text)
        field_errors = error_data.get("errors", [])
    except:
        message = response.text
        field_errors = []

    # Map status code to exception
    if status == 401:
        return TellusAuthenticationError(
            message=f"Authentication failed: {message}",
            provided=True,
            context={"url": url}
        )

    elif status == 404:
        return TellusResourceNotFoundError(
            message=f"Not found: {message}",
            context={"url": url}
        )

    elif status == 429:
        retry_after = int(response.headers.get("Retry-After", 60))
        return TellusRateLimitError(
            message=f"Rate limit exceeded: {message}",
            retry_after=retry_after,
            context={"url": url}
        )

    elif 500 <= status < 600:
        return TellusServerError(
            message=f"Server error ({status}): {message}",
            status_code=status,
            context={"url": url}
        )

    # ... (other status codes)

    else:
        return TellusClientError(
            message=f"HTTP {status}: {message}",
            context={"url": url, "status_code": status}
        )
```

### 6. Logging Operations

```python
from tellus_client.logging import log_operation

def create_simulation(self, data: dict) -> dict:
    """Create simulation with structured logging."""
    try:
        response = self._make_request("POST", "/api/simulations", json=data)
        result = response.json()

        log_operation(
            self.logger,
            operation="create_simulation",
            status="success",
            simulation_id=result["id"],
            duration_ms=response.elapsed.total_seconds() * 1000
        )

        return result

    except TellusClientError as e:
        log_operation(
            self.logger,
            operation="create_simulation",
            status="failure",
            error=str(e),
            error_code=e.error_code
        )
        raise
```

### 7. Configuration Validation

```python
from pydantic import BaseModel, HttpUrl, Field

class TellusConfig(BaseModel):
    """Tellus configuration with validation."""
    enabled: bool = False
    required: bool = False
    api_url: HttpUrl
    api_key: Optional[str] = None
    timeout: float = Field(30.0, gt=0, le=300)
    max_retries: int = Field(3, ge=1, le=10)

    class Config:
        env_prefix = "TELLUS_"

# Usage
config = TellusConfig(**yaml_config["tellus"])
```

### 8. Custom Error Messages

```python
# Use error message templates
from tellus_client.errors import TEMPLATE_CONNECTION_ERROR

raise TellusConnectionError(
    message=TEMPLATE_CONNECTION_ERROR.format(
        url="http://localhost:8000",
        timeout=30.0,
        attempt=2,
        max_attempts=3,
        original_error="Connection refused",
        hostname="localhost"
    ),
    url="http://localhost:8000",
    timeout=30.0,
    attempt=2
)
```

### 9. Exponential Backoff

```python
from tellus_client.retry import ExponentialBackoff
import time

backoff = ExponentialBackoff(
    base_delay=1.0,
    multiplier=2.0,
    max_delay=30.0,
    jitter_factor=0.1
)

for attempt in range(3):
    try:
        return do_request()
    except RetryableError:
        if attempt < 2:  # Not last attempt
            delay = backoff.calculate_delay(attempt)
            time.sleep(delay)
        else:
            raise
```

### 10. Partial Success Handling

```python
from tellus_client.errors import PartialSuccessResult

def create_simulation_with_tellus(data, tellus_client):
    """Create simulation with optional Tellus registration."""
    result = PartialSuccessResult()

    # Step 1: Local creation (required)
    try:
        create_local_simulation(data)
        result.simulation_created = True
    except Exception as e:
        result.errors.append(e)
        return result

    # Step 2: Tellus registration (optional)
    try:
        sim_id = tellus_client.register_simulation(data)
        result.tellus_registered = bool(sim_id)
    except TellusClientError as e:
        result.errors.append(e)

    return result

# Usage
result = create_simulation_with_tellus(data, client)
print(result.summary())  # User-friendly message
```

---

## Common Patterns

### Pattern 1: Try-Catch with Graceful Degradation

```python
try:
    tellus_client.upload_file(path)
except TellusClientError as e:
    if config.tellus.required:
        raise  # Propagate if required
    else:
        logger.warning(f"Tellus upload failed (optional): {e}")
        # Continue without Tellus
```

### Pattern 2: Checking Retryability

```python
try:
    response = make_request()
except TellusClientError as e:
    if e.retryable and attempt < max_attempts:
        delay = calculate_backoff(attempt)
        time.sleep(delay)
        # retry
    else:
        raise
```

### Pattern 3: Health Check Before Operations

```python
def ensure_healthy(client):
    """Check Tellus health before critical operation."""
    try:
        return client.health_check()
    except TellusConnectionError:
        if client.config.required:
            raise
        return False

if ensure_healthy(client):
    client.create_simulation(data)
else:
    logger.warning("Tellus unavailable, skipping")
```

---

## Testing Checklist

### Unit Tests

- [ ] Test each exception type instantiation
- [ ] Test exception serialization (`to_dict()`)
- [ ] Test exception retryable flag
- [ ] Test HTTP status code mapping
- [ ] Test network error parsing
- [ ] Test exponential backoff calculation
- [ ] Test retry decision logic
- [ ] Test circuit breaker state transitions
- [ ] Test configuration validation

### Integration Tests

- [ ] Test successful request
- [ ] Test request with retries (success after retry)
- [ ] Test max retries exhausted
- [ ] Test non-retryable error (fail fast)
- [ ] Test rate limiting with Retry-After
- [ ] Test circuit breaker opening/closing
- [ ] Test graceful degradation (optional Tellus)
- [ ] Test configuration from environment variables

### Mock Error Scenarios

```python
import pytest
from unittest.mock import Mock, patch

def test_retry_on_timeout():
    """Test retry logic for timeout errors."""
    client = TellusClient(config)

    # Mock _make_request to fail twice, succeed third time
    with patch.object(client, '_make_request') as mock_request:
        mock_request.side_effect = [
            TellusTimeoutError("Timeout", url="http://test", timeout=30),
            TellusTimeoutError("Timeout", url="http://test", timeout=30),
            Mock(json=lambda: {"id": "sim_123"})
        ]

        result = client.create_simulation({"name": "test"})

        assert result["id"] == "sim_123"
        assert mock_request.call_count == 3

def test_no_retry_on_auth_error():
    """Test that auth errors don't retry."""
    client = TellusClient(config)

    with patch.object(client, '_make_request') as mock_request:
        mock_request.side_effect = TellusAuthenticationError(
            "Invalid key",
            provided=True
        )

        with pytest.raises(TellusAuthenticationError):
            client.create_simulation({"name": "test"})

        assert mock_request.call_count == 1  # No retries

def test_graceful_degradation():
    """Test optional Tellus failure."""
    config = TellusConfig(enabled=True, required=False, api_url="http://test")
    client = TellusClient(config)

    with patch.object(client, 'create_simulation') as mock_create:
        mock_create.side_effect = TellusConnectionError(
            "Connection failed",
            url="http://test"
        )

        result = client.register_simulation({"name": "test"})

        assert result is None  # Returns None instead of raising
```

---

## Configuration Examples

### Minimal Configuration

```yaml
tellus:
  enabled: true
  api_url: "http://localhost:8000"
```

### Full Configuration

```yaml
tellus:
  enabled: true
  required: false
  api_url: "http://tellus.example.com"
  api_key: "${TELLUS_API_KEY}"  # From environment
  timeout: 60.0
  max_retries: 5

  retry_backoff:
    base_delay: 2.0
    multiplier: 1.5
    max_delay: 60.0
    jitter_factor: 0.2

  circuit_breaker:
    enabled: true
    failure_threshold: 10
    recovery_timeout: 120.0
    half_open_success_threshold: 3

  logging:
    level: "DEBUG"
    file: "/var/log/tellus_client.log"
    console: true

  upload:
    max_file_size_mb: 500
    chunk_size_kb: 2048
```

### Environment Variables

```bash
export TELLUS_ENABLED=true
export TELLUS_API_URL=http://localhost:8000
export TELLUS_API_KEY=your-secret-key
export TELLUS_TIMEOUT=45.0
export TELLUS_MAX_RETRIES=4
export TELLUS_LOG_LEVEL=INFO
```

---

## Error Handling Decision Tree

```
Is Tellus enabled?
├─ No → Return None, log DEBUG
└─ Yes
   └─ Try operation
      ├─ Success → Return result
      └─ Error
         ├─ Is retryable?
         │  ├─ No → Check required flag
         │  │  ├─ required=true → Raise
         │  │  └─ required=false → Log WARNING, return None
         │  └─ Yes
         │     └─ Attempts remaining?
         │        ├─ No → Check required flag (same as above)
         │        └─ Yes → Backoff and retry
         └─ (loop back to Try operation)
```

---

## Common Mistakes to Avoid

### ❌ DON'T: Retry non-retryable errors

```python
# BAD
for attempt in range(3):
    try:
        return authenticate()
    except TellusAuthenticationError:
        time.sleep(1)  # Auth won't fix itself!
```

### ✅ DO: Check retryable flag

```python
# GOOD
for attempt in range(3):
    try:
        return make_request()
    except TellusClientError as e:
        if not e.retryable or attempt == 2:
            raise
        time.sleep(backoff.calculate_delay(attempt))
```

### ❌ DON'T: Raise on optional Tellus failures

```python
# BAD
if config.tellus.enabled:
    client.register()  # Might raise, stops workflow
```

### ✅ DO: Handle optional failures gracefully

```python
# GOOD
if config.tellus.enabled:
    try:
        client.register()
    except TellusClientError as e:
        if not config.tellus.required:
            logger.warning(f"Optional Tellus error: {e}")
        else:
            raise
```

### ❌ DON'T: Log retries at ERROR level

```python
# BAD
except TellusTimeoutError:
    logger.error("Request failed, retrying")  # Spams logs!
    retry()
```

### ✅ DO: Log retries at DEBUG level

```python
# GOOD
except TellusTimeoutError:
    logger.debug(f"Timeout on attempt {attempt}, retrying")
    retry()
```

### ❌ DON'T: Ignore Retry-After header

```python
# BAD
except TellusRateLimitError:
    time.sleep(60)  # Fixed delay ignores server guidance
```

### ✅ DO: Respect Retry-After header

```python
# GOOD
except TellusRateLimitError as e:
    time.sleep(e.retry_after)  # Use server-provided delay
```

---

## Debugging Tips

### 1. Enable DEBUG Logging

```python
import logging

logging.getLogger("tellus_client").setLevel(logging.DEBUG)
```

### 2. Inspect Exception Context

```python
try:
    client.create_simulation(data)
except TellusClientError as e:
    print(f"Error code: {e.error_code}")
    print(f"Retryable: {e.retryable}")
    print(f"Context: {e.context}")
    print(f"Full details: {e.to_dict()}")
```

### 3. Test Circuit Breaker State

```python
if client.circuit_breaker:
    print(f"Circuit state: {client.circuit_breaker.state}")
    print(f"Failure count: {client.circuit_breaker.failure_count}")
```

### 4. Simulate Errors

```python
# Force connection error
with patch('requests.request', side_effect=ConnectionError("Simulated")):
    try:
        client.create_simulation(data)
    except TellusConnectionError as e:
        print(f"Caught expected error: {e}")
```

### 5. Monitor Retry Attempts

```python
# Add logging to see retry progression
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)8s] %(message)s"
)
```

---

## File Structure (for Implementation)

```
workflow/scripts/tellus_client/
├── __init__.py
├── exceptions.py          # All exception classes
├── retry.py               # Retry logic and decorators
├── circuit_breaker.py     # Circuit breaker implementation
├── error_parser.py        # HTTP/network error parsing
├── logging.py             # Logging utilities
├── config.py              # Configuration models
└── client.py              # Main TellusClient (uses all above)

tests/
├── test_exceptions.py
├── test_retry.py
├── test_circuit_breaker.py
├── test_error_parser.py
├── test_logging.py
├── test_config.py
└── test_client_integration.py
```

---

## Performance Considerations

### Retry Budget

With default settings (3 attempts, exponential backoff):
- Best case (success first try): 0s overhead
- Worst case (all fail): ~3s overhead (1s + 2s)
- Total timeout: 30s max

### Circuit Breaker Impact

- CLOSED: No overhead
- OPEN: Immediate failure (fail fast)
- HALF_OPEN: Normal overhead

### Logging Performance

- DEBUG level: Minimal impact (disabled in production)
- Structured logging: Slightly more overhead, but worth it for observability

---

## Further Reading

- Full Architecture: `TELLUS_ERROR_HANDLING_ARCHITECTURE.md`
- Visual Diagrams: `TELLUS_ERROR_HANDLING_DIAGRAMS.md`
- Executive Summary: `TELLUS_ERROR_HANDLING_SUMMARY.md`
- Tellus Integration Guide: `docs/guides/tellus_integration.md`
- Troubleshooting: `docs/guides/troubleshooting.md`

---

**Quick Reference Version 1.0**
**Last Updated: 2025-10-07**
