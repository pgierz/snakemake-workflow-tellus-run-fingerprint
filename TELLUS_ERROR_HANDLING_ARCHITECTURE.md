# Tellus API Client - Error Handling Architecture

**Document Version:** 1.0
**Date:** 2025-10-07
**Status:** Design Phase - Iteration 1 (Foundation & Architecture)
**Agent:** Agent 2 - Error Handling Architecture

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Exception Hierarchy](#exception-hierarchy)
3. [Retry Strategy & Resilience Patterns](#retry-strategy--resilience-patterns)
4. [Error Message Templates](#error-message-templates)
5. [HTTP Integration & Status Code Mapping](#http-integration--status-code-mapping)
6. [Graceful Degradation Strategy](#graceful-degradation-strategy)
7. [Logging Architecture](#logging-architecture)
8. [Configuration Parameters](#configuration-parameters)
9. [Integration with Agent 1 (API Client)](#integration-with-agent-1-api-client)
10. [Error Handling Flows](#error-handling-flows)
11. [Alignment with Coordination Baseline](#alignment-with-coordination-baseline)

---

## Executive Summary

This document defines the comprehensive error handling architecture for the Tellus API client integration. The design prioritizes:

- **Robustness**: Distinguishing transient from permanent failures
- **User Experience**: Actionable error messages with troubleshooting guidance
- **Optional Integration**: Graceful degradation when Tellus is disabled
- **Observability**: Clear logging without noise
- **Production-Ready**: Retry logic with exponential backoff and circuit breaking

**Key Principles:**
- Fail fast for unrecoverable errors (authentication, validation)
- Retry intelligently for transient errors (network, server errors)
- Never crash the workflow if `tellus_enabled: false`
- Provide context-rich error messages that reference documentation
- Log at appropriate levels (DEBUG for retries, ERROR for failures)

---

## Exception Hierarchy

### Base Exception Class

```python
class TellusClientError(Exception):
    """
    Base exception for all Tellus client errors.

    All Tellus-related exceptions inherit from this base class to enable
    easy catching of all Tellus-related errors in one handler.

    Attributes:
        message (str): Human-readable error message
        error_code (Optional[str]): Machine-readable error code (e.g., "TELLUS_001")
        context (Dict[str, Any]): Additional context for debugging
        original_error (Optional[Exception]): Original exception if wrapping
        timestamp (datetime): When the error occurred
        retryable (bool): Whether this error should trigger retries
    """

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
        retryable: bool = False
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__.upper()
        self.context = context or {}
        self.original_error = original_error
        self.timestamp = datetime.now(timezone.utc)
        self.retryable = retryable

    def to_dict(self) -> Dict[str, Any]:
        """Serialize exception for logging/API responses."""
        return {
            "error_type": self.__class__.__name__,
            "error_code": self.error_code,
            "message": self.message,
            "context": self.context,
            "timestamp": self.timestamp.isoformat(),
            "retryable": self.retryable,
            "original_error": str(self.original_error) if self.original_error else None
        }

    def __str__(self) -> str:
        """Enhanced string representation."""
        parts = [f"[{self.error_code}] {self.message}"]
        if self.context:
            parts.append(f"Context: {self.context}")
        if self.original_error:
            parts.append(f"Caused by: {self.original_error}")
        return " | ".join(parts)
```

### Network & Connection Errors

```python
class TellusConnectionError(TellusClientError):
    """
    Raised when cannot connect to Tellus server.

    This is a RETRYABLE error - network issues are often transient.

    Attributes:
        url (str): The URL that failed to connect
        timeout (Optional[float]): Timeout value used
        attempt (int): Which retry attempt this was
    """

    def __init__(
        self,
        message: str,
        url: str,
        timeout: Optional[float] = None,
        attempt: int = 1,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "url": url,
            "timeout": timeout,
            "attempt": attempt
        })
        super().__init__(
            message=message,
            error_code="TELLUS_CONNECTION_ERROR",
            context=context,
            retryable=True,  # Network errors are retryable
            **kwargs
        )
        self.url = url
        self.timeout = timeout
        self.attempt = attempt


class TellusTimeoutError(TellusConnectionError):
    """
    Raised when API request times out.

    Subclass of TellusConnectionError - also RETRYABLE.
    """

    def __init__(self, message: str, url: str, timeout: float, **kwargs):
        super().__init__(
            message=message,
            url=url,
            timeout=timeout,
            error_code="TELLUS_TIMEOUT_ERROR",
            **kwargs
        )
```

### Authentication & Authorization Errors

```python
class TellusAuthenticationError(TellusClientError):
    """
    Raised when API key is invalid or missing.

    This is a NON-RETRYABLE error - authentication won't fix itself.

    Attributes:
        auth_type (str): Type of authentication attempted (api_key, bearer, etc.)
        provided (bool): Whether credentials were provided
    """

    def __init__(
        self,
        message: str,
        auth_type: str = "api_key",
        provided: bool = False,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "auth_type": auth_type,
            "credentials_provided": provided
        })
        super().__init__(
            message=message,
            error_code="TELLUS_AUTH_ERROR",
            context=context,
            retryable=False,  # Authentication errors won't fix with retries
            **kwargs
        )
        self.auth_type = auth_type
        self.provided = provided


class TellusAuthorizationError(TellusClientError):
    """
    Raised when authenticated but not authorized for the requested operation.

    This is a NON-RETRYABLE error - permissions won't change on retry.
    """

    def __init__(
        self,
        message: str,
        resource: Optional[str] = None,
        action: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "resource": resource,
            "action": action
        })
        super().__init__(
            message=message,
            error_code="TELLUS_AUTHORIZATION_ERROR",
            context=context,
            retryable=False,
            **kwargs
        )
```

### Data & Validation Errors

```python
class TellusValidationError(TellusClientError):
    """
    Raised when request data fails validation.

    This is a NON-RETRYABLE error - same data will fail again.

    Attributes:
        field_errors (Dict[str, List[str]]): Field-level validation errors
        validation_type (str): Type of validation (schema, business_rule, etc.)
    """

    def __init__(
        self,
        message: str,
        field_errors: Optional[Dict[str, List[str]]] = None,
        validation_type: str = "schema",
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "field_errors": field_errors or {},
            "validation_type": validation_type
        })
        super().__init__(
            message=message,
            error_code="TELLUS_VALIDATION_ERROR",
            context=context,
            retryable=False,
            **kwargs
        )
        self.field_errors = field_errors or {}
        self.validation_type = validation_type


class TellusResourceNotFoundError(TellusClientError):
    """
    Raised when requested resource doesn't exist.

    This is a NON-RETRYABLE error - resource won't appear on retry.
    """

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "resource_type": resource_type,
            "resource_id": resource_id
        })
        super().__init__(
            message=message,
            error_code="TELLUS_NOT_FOUND",
            context=context,
            retryable=False,
            **kwargs
        )


class TellusConflictError(TellusClientError):
    """
    Raised when operation conflicts with existing state (e.g., duplicate).

    This is generally NON-RETRYABLE unless conflict is transient.
    """

    def __init__(
        self,
        message: str,
        conflict_type: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({"conflict_type": conflict_type})
        super().__init__(
            message=message,
            error_code="TELLUS_CONFLICT",
            context=context,
            retryable=False,
            **kwargs
        )
```

### Upload & File Operation Errors

```python
class TellusUploadError(TellusClientError):
    """
    Raised when fingerprint upload fails.

    This may be RETRYABLE depending on the cause (network vs validation).

    Attributes:
        file_path (Optional[Path]): Path to file being uploaded
        upload_type (str): Type of upload (fingerprint, metadata, etc.)
        bytes_sent (Optional[int]): How many bytes were sent before failure
    """

    def __init__(
        self,
        message: str,
        file_path: Optional[Path] = None,
        upload_type: str = "fingerprint",
        bytes_sent: Optional[int] = None,
        retryable: bool = True,  # Default retryable, but can override
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "file_path": str(file_path) if file_path else None,
            "upload_type": upload_type,
            "bytes_sent": bytes_sent
        })
        super().__init__(
            message=message,
            error_code="TELLUS_UPLOAD_ERROR",
            context=context,
            retryable=retryable,
            **kwargs
        )
        self.file_path = file_path
        self.upload_type = upload_type
        self.bytes_sent = bytes_sent
```

### Server & Rate Limiting Errors

```python
class TellusServerError(TellusClientError):
    """
    Raised when Tellus server returns 5xx error.

    This is a RETRYABLE error - server issues are often transient.

    Attributes:
        status_code (int): HTTP status code (500, 502, 503, etc.)
        retry_after (Optional[int]): Seconds to wait before retry (from header)
    """

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        retry_after: Optional[int] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "status_code": status_code,
            "retry_after": retry_after
        })
        super().__init__(
            message=message,
            error_code="TELLUS_SERVER_ERROR",
            context=context,
            retryable=True,
            **kwargs
        )
        self.status_code = status_code
        self.retry_after = retry_after


class TellusRateLimitError(TellusClientError):
    """
    Raised when API rate limit is exceeded.

    This is a RETRYABLE error with backoff.

    Attributes:
        retry_after (int): Seconds to wait before retry (from Retry-After header)
        limit (Optional[int]): Rate limit threshold
        window (Optional[str]): Time window for rate limit
    """

    def __init__(
        self,
        message: str,
        retry_after: int,
        limit: Optional[int] = None,
        window: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "retry_after": retry_after,
            "limit": limit,
            "window": window
        })
        super().__init__(
            message=message,
            error_code="TELLUS_RATE_LIMIT",
            context=context,
            retryable=True,
            **kwargs
        )
        self.retry_after = retry_after
        self.limit = limit
        self.window = window
```

### Configuration Errors

```python
class TellusConfigurationError(TellusClientError):
    """
    Raised when Tellus client is misconfigured.

    This is a NON-RETRYABLE error - requires user intervention.

    Attributes:
        config_key (Optional[str]): Which configuration key is problematic
        expected (Optional[str]): What was expected
        actual (Optional[Any]): What was actually provided
    """

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        expected: Optional[str] = None,
        actual: Optional[Any] = None,
        **kwargs
    ):
        context = kwargs.pop("context", {})
        context.update({
            "config_key": config_key,
            "expected": expected,
            "actual": str(actual) if actual is not None else None
        })
        super().__init__(
            message=message,
            error_code="TELLUS_CONFIG_ERROR",
            context=context,
            retryable=False,
            **kwargs
        )
```

---

## Retry Strategy & Resilience Patterns

### Retry Decision Logic

```python
def should_retry(exception: TellusClientError, attempt: int, max_attempts: int) -> bool:
    """
    Determine if an operation should be retried.

    Args:
        exception: The exception that occurred
        attempt: Current attempt number (1-indexed)
        max_attempts: Maximum number of attempts allowed

    Returns:
        True if should retry, False otherwise
    """
    # Exceeded max attempts?
    if attempt >= max_attempts:
        return False

    # Check exception's retryable flag
    if not exception.retryable:
        return False

    # Special case: Rate limit errors always retry (but respect retry_after)
    if isinstance(exception, TellusRateLimitError):
        return True

    # Retryable exceptions
    retryable_types = (
        TellusConnectionError,
        TellusTimeoutError,
        TellusServerError,
        TellusUploadError  # Only if retryable=True
    )

    return isinstance(exception, retryable_types)
```

### Exponential Backoff Algorithm

```python
class ExponentialBackoff:
    """
    Implements exponential backoff with jitter for retry delays.

    Algorithm:
        delay = min(base_delay * (multiplier ^ attempt) + jitter, max_delay)
        jitter = random(0, base_delay * jitter_factor)

    Configuration (from Agent 0 coordination):
        - Initial delay: 1 second
        - Multiplier: 2.0 (doubles each attempt)
        - Max delay: 30 seconds
        - Jitter factor: 0.1 (adds 10% randomness)
        - Max attempts: 3
    """

    def __init__(
        self,
        base_delay: float = 1.0,
        multiplier: float = 2.0,
        max_delay: float = 30.0,
        jitter_factor: float = 0.1
    ):
        self.base_delay = base_delay
        self.multiplier = multiplier
        self.max_delay = max_delay
        self.jitter_factor = jitter_factor

    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for given attempt number.

        Args:
            attempt: Attempt number (0-indexed for calculation, 1-indexed in logs)

        Returns:
            Delay in seconds
        """
        # Exponential component
        delay = self.base_delay * (self.multiplier ** attempt)

        # Add jitter to prevent thundering herd
        jitter = random.uniform(0, self.base_delay * self.jitter_factor)
        delay += jitter

        # Cap at max_delay
        return min(delay, self.max_delay)

    def get_delays(self, max_attempts: int) -> List[float]:
        """Get all delays for max_attempts."""
        return [self.calculate_delay(i) for i in range(max_attempts - 1)]


# Example delays for 3 attempts (Agent 0 specification):
# Attempt 1: Initial request (no delay)
# Attempt 2: ~1s delay (1 * 2^0 + jitter)
# Attempt 3: ~2s delay (1 * 2^1 + jitter)
# Total: ~3 seconds of backoff across all retries
```

### Retry Decorator

```python
def with_retries(
    max_attempts: int = 3,
    timeout: float = 30.0,
    backoff: Optional[ExponentialBackoff] = None,
    logger: Optional[logging.Logger] = None
):
    """
    Decorator for adding retry logic to Tellus API methods.

    Args:
        max_attempts: Maximum number of attempts (default: 3 from Agent 0)
        timeout: Total timeout for all attempts in seconds (default: 30s)
        backoff: Backoff strategy (default: ExponentialBackoff())
        logger: Logger instance for retry notifications

    Usage:
        @with_retries(max_attempts=3, timeout=30.0)
        def upload_fingerprint(self, data: dict) -> dict:
            return self._make_request("POST", "/fingerprints", json=data)
    """

    if backoff is None:
        backoff = ExponentialBackoff()

    if logger is None:
        logger = logging.getLogger(__name__)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            last_exception = None

            for attempt in range(1, max_attempts + 1):
                try:
                    # Check global timeout
                    elapsed = time.time() - start_time
                    if elapsed >= timeout:
                        raise TellusTimeoutError(
                            f"Operation timed out after {elapsed:.2f}s",
                            url=kwargs.get("url", "unknown"),
                            timeout=timeout
                        )

                    # Attempt the operation
                    return func(*args, **kwargs)

                except TellusClientError as e:
                    last_exception = e

                    # Should we retry?
                    if not should_retry(e, attempt, max_attempts):
                        logger.error(
                            f"Non-retryable error in {func.__name__}: {e}",
                            extra={"error_context": e.to_dict()}
                        )
                        raise

                    # Last attempt?
                    if attempt == max_attempts:
                        logger.error(
                            f"Max retries ({max_attempts}) exhausted for {func.__name__}",
                            extra={"error_context": e.to_dict()}
                        )
                        raise

                    # Calculate delay
                    if isinstance(e, TellusRateLimitError) and e.retry_after:
                        delay = e.retry_after
                        logger.warning(
                            f"Rate limited, retrying in {delay}s (attempt {attempt}/{max_attempts})"
                        )
                    else:
                        delay = backoff.calculate_delay(attempt - 1)
                        logger.debug(
                            f"Retrying {func.__name__} in {delay:.2f}s "
                            f"(attempt {attempt}/{max_attempts}): {e.message}"
                        )

                    time.sleep(delay)

            # Should never reach here, but just in case
            if last_exception:
                raise last_exception

        return wrapper
    return decorator
```

### Circuit Breaker Pattern

```python
class CircuitBreaker:
    """
    Circuit breaker to prevent cascading failures.

    States:
        - CLOSED: Normal operation, requests pass through
        - OPEN: Failure threshold exceeded, fail fast
        - HALF_OPEN: Testing if service recovered

    Configuration:
        - Failure threshold: 5 consecutive failures
        - Recovery timeout: 60 seconds
        - Half-open success threshold: 2 successful requests
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        half_open_success_threshold: int = 2
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_success_threshold = half_open_success_threshold

        self.state = "CLOSED"
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function through circuit breaker.

        Raises:
            TellusConnectionError: If circuit is OPEN
        """
        # Check if we should transition from OPEN -> HALF_OPEN
        if self.state == "OPEN":
            if time.time() - self.last_failure_time >= self.recovery_timeout:
                self.state = "HALF_OPEN"
                self.success_count = 0
            else:
                raise TellusConnectionError(
                    f"Circuit breaker is OPEN (too many failures). "
                    f"Will retry in {self.recovery_timeout - (time.time() - self.last_failure_time):.0f}s",
                    url="circuit_breaker",
                    context={"circuit_state": self.state}
                )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except TellusClientError as e:
            self._on_failure(e)
            raise

    def _on_success(self):
        """Handle successful request."""
        if self.state == "HALF_OPEN":
            self.success_count += 1
            if self.success_count >= self.half_open_success_threshold:
                self.state = "CLOSED"
                self.failure_count = 0
        elif self.state == "CLOSED":
            self.failure_count = 0

    def _on_failure(self, exception: TellusClientError):
        """Handle failed request."""
        self.last_failure_time = time.time()

        if self.state == "HALF_OPEN":
            # Failed during recovery test, back to OPEN
            self.state = "OPEN"
            self.failure_count = 0
        elif self.state == "CLOSED":
            self.failure_count += 1
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
```

---

## Error Message Templates

### Design Principles

1. **Contextual**: Include specific details (URLs, file paths, error codes)
2. **Actionable**: Provide troubleshooting steps
3. **Referenced**: Link to documentation
4. **Structured**: Consistent format across all errors

### Template Format

```
[ERROR_CODE] Brief description of what failed.

Details:
  - Key: value
  - Key: value

Troubleshooting:
  1. First step to diagnose
  2. Second step to fix
  3. Where to find more help

See also: <link to documentation>
```

### Connection Errors

```python
# TellusConnectionError
TEMPLATE_CONNECTION_ERROR = """
Cannot connect to Tellus API at {url}.

Details:
  - URL: {url}
  - Timeout: {timeout}s
  - Attempt: {attempt}/{max_attempts}
  - Original error: {original_error}

Troubleshooting:
  1. Check if Tellus server is running:
     $ curl {url}/health

  2. Verify TELLUS_API_URL environment variable or config:
     $ echo $TELLUS_API_URL

  3. Check network connectivity:
     $ ping {hostname}

  4. Review Tellus server logs:
     $ docker logs tellus-web

  5. If using Docker, ensure container is accessible:
     $ docker ps | grep tellus

See also: docs/guides/tellus_integration.md#troubleshooting-connection-issues
"""

# Example usage:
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

### Authentication Errors

```python
# TellusAuthenticationError
TEMPLATE_AUTH_ERROR = """
Authentication failed for Tellus API.

Details:
  - Authentication type: {auth_type}
  - Credentials provided: {credentials_provided}
  - API URL: {url}

Troubleshooting:
  1. Check if TELLUS_API_KEY is set:
     $ echo $TELLUS_API_KEY

  2. Verify API key in configuration:
     $ cat config/config.yaml | grep tellus_api_key

  3. Test authentication manually:
     $ curl -H "X-API-Key: $TELLUS_API_KEY" {url}/api/simulations

  4. Generate new API key from Tellus admin panel:
     Visit {url}/admin/api-keys

  5. Check if API requires authentication:
     Some Tellus deployments may not require auth for local development

See also: docs/guides/tellus_integration.md#authentication
"""

# TellusAuthorizationError
TEMPLATE_AUTHORIZATION_ERROR = """
Not authorized to perform {action} on {resource}.

Details:
  - Resource: {resource}
  - Action: {action}
  - User/API Key: {user_identifier}

Troubleshooting:
  1. Verify your API key has the required permissions

  2. Check Tellus user roles and permissions:
     Visit {url}/admin/users

  3. Contact Tellus administrator to request access

  4. Review API key scopes:
     curl -H "X-API-Key: $TELLUS_API_KEY" {url}/api/auth/verify

See also: docs/guides/tellus_integration.md#authorization
"""
```

### Validation Errors

```python
# TellusValidationError
TEMPLATE_VALIDATION_ERROR = """
Request data failed validation.

Details:
  - Validation type: {validation_type}
  - Endpoint: {endpoint}

Field errors:
{field_errors_formatted}

Troubleshooting:
  1. Review the field errors above and correct the data

  2. Check Tellus API schema documentation:
     Visit {url}/api/docs (OpenAPI/Swagger UI)

  3. Validate your data against the schema:
     curl {url}/api/schema/simulations

  4. Review example requests:
     See docs/guides/tellus_integration.md#api-examples

Common fixes:
  - Ensure required fields are present and non-null
  - Check data types (strings, integers, dates)
  - Verify enum values match expected options
  - Ensure nested objects follow schema structure

See also: docs/guides/tellus_integration.md#data-validation
"""

# Helper function to format field errors
def format_field_errors(field_errors: Dict[str, List[str]]) -> str:
    """Format field errors for display."""
    if not field_errors:
        return "  (No specific field errors provided)"

    lines = []
    for field, errors in field_errors.items():
        for error in errors:
            lines.append(f"  - {field}: {error}")

    return "\n".join(lines)
```

### Upload Errors

```python
# TellusUploadError
TEMPLATE_UPLOAD_ERROR = """
Failed to upload {upload_type} to Tellus.

Details:
  - Upload type: {upload_type}
  - File path: {file_path}
  - Bytes sent: {bytes_sent}/{total_bytes}
  - Error: {error_message}

Troubleshooting:
  1. Check file exists and is readable:
     $ ls -lh {file_path}

  2. Verify file size is within limits:
     $ du -h {file_path}
     (Max upload size: {max_upload_size_mb}MB)

  3. Check network stability:
     $ ping -c 5 {hostname}

  4. Test with smaller file or retry:
     The upload will be retried automatically

  5. Review Tellus server upload logs:
     $ docker logs tellus-web | grep upload

If upload repeatedly fails:
  - Check Tellus server disk space
  - Verify upload endpoint is healthy: curl {url}/health
  - Try manual upload to isolate issue

See also: docs/guides/tellus_integration.md#troubleshooting-upload-failures
"""
```

### Server Errors

```python
# TellusServerError
TEMPLATE_SERVER_ERROR = """
Tellus server returned an error (HTTP {status_code}).

Details:
  - Status code: {status_code}
  - Endpoint: {endpoint}
  - Server message: {server_message}
  - Retry after: {retry_after}s

Troubleshooting:
  1. Check Tellus server health:
     $ curl {url}/health

  2. Review Tellus server logs:
     $ docker logs tellus-web --tail 100

  3. Check server resource usage:
     $ docker stats tellus-web

  4. Verify database connectivity:
     $ docker logs tellus-db --tail 50

  5. Wait and retry (automatic retries: {retries_remaining} remaining):
     Server errors are often transient

If error persists:
  - Restart Tellus services: docker-compose restart
  - Check for known issues: https://github.com/pgierz/tellus/issues
  - Contact system administrator

See also: docs/guides/tellus_integration.md#troubleshooting-server-errors
"""

# TellusRateLimitError
TEMPLATE_RATE_LIMIT_ERROR = """
API rate limit exceeded.

Details:
  - Rate limit: {limit} requests per {window}
  - Retry after: {retry_after}s
  - Current time: {current_time}
  - Retry at: {retry_at}

Troubleshooting:
  1. Wait {retry_after} seconds before retrying (automatic)

  2. Review your request patterns:
     - Are you making requests in a tight loop?
     - Can you batch operations?

  3. Increase poll interval in configuration:
     poll_interval: 600  # Increase from 300 seconds

  4. Contact administrator to increase rate limits

  5. Implement request queueing to smooth traffic

Rate limit will reset at: {retry_at}

See also: docs/guides/tellus_integration.md#rate-limiting
"""
```

### Configuration Errors

```python
# TellusConfigurationError
TEMPLATE_CONFIG_ERROR = """
Tellus client is misconfigured.

Details:
  - Configuration key: {config_key}
  - Expected: {expected}
  - Actual: {actual}

Troubleshooting:
  1. Review your configuration file:
     $ cat config/config.yaml

  2. Check environment variables:
     $ env | grep TELLUS

  3. Verify required configuration keys:
     - tellus_enabled: true/false
     - tellus_api_url: http://localhost:8000
     - tellus_api_key: <optional>
     - tellus_timeout: 30.0
     - tellus_max_retries: 3

  4. See configuration examples:
     docs/guides/tellus_integration.md#configuration

  5. Use configuration validation:
     $ snakemake --configfile config/config.yaml --validate

Example configuration:
```yaml
tellus:
  enabled: true
  api_url: "http://localhost:8000"
  timeout: 30.0
  max_retries: 3
```

See also: docs/guides/tellus_integration.md#configuration
"""
```

---

## HTTP Integration & Status Code Mapping

### Status Code → Exception Mapping Table

| HTTP Status Code | Exception Type | Retryable | Description |
|-----------------|----------------|-----------|-------------|
| **1xx Informational** |
| 100-199 | *(No exception)* | N/A | Continue processing |
| **2xx Success** |
| 200-299 | *(No exception)* | N/A | Success responses |
| **3xx Redirection** |
| 301, 302, 307, 308 | *(Follow redirect)* | N/A | Handle automatically |
| 304 Not Modified | *(No exception)* | N/A | Cache hit |
| **4xx Client Errors** |
| 400 Bad Request | `TellusValidationError` | No | Malformed request |
| 401 Unauthorized | `TellusAuthenticationError` | No | Missing/invalid credentials |
| 403 Forbidden | `TellusAuthorizationError` | No | Insufficient permissions |
| 404 Not Found | `TellusResourceNotFoundError` | No | Resource doesn't exist |
| 409 Conflict | `TellusConflictError` | No | Duplicate or state conflict |
| 422 Unprocessable Entity | `TellusValidationError` | No | Semantic validation error |
| 429 Too Many Requests | `TellusRateLimitError` | Yes | Rate limit exceeded |
| **5xx Server Errors** |
| 500 Internal Server Error | `TellusServerError` | Yes | Generic server error |
| 502 Bad Gateway | `TellusServerError` | Yes | Upstream server error |
| 503 Service Unavailable | `TellusServerError` | Yes | Server overloaded/maintenance |
| 504 Gateway Timeout | `TellusTimeoutError` | Yes | Upstream timeout |
| **Network Errors** |
| Connection refused | `TellusConnectionError` | Yes | Server not reachable |
| DNS resolution failed | `TellusConnectionError` | Yes | Hostname not found |
| Timeout | `TellusTimeoutError` | Yes | Request timed out |
| SSL/TLS error | `TellusConnectionError` | No | Certificate/protocol issue |

### HTTP Response Parser

```python
def parse_http_error(
    response: requests.Response,
    url: str,
    timeout: Optional[float] = None
) -> TellusClientError:
    """
    Parse HTTP response and raise appropriate exception.

    Args:
        response: requests.Response object
        url: Request URL
        timeout: Request timeout

    Returns:
        Appropriate TellusClientError subclass

    FastAPI Error Response Format:
        {
            "detail": "Error message",
            "errors": [{"field": "name", "message": "required"}]  # Optional
        }
    """
    status_code = response.status_code

    # Try to parse JSON error response
    try:
        error_data = response.json()
        server_message = error_data.get("detail", response.text)
        field_errors = error_data.get("errors", [])
    except Exception:
        server_message = response.text
        field_errors = []

    # Map status code to exception
    if status_code == 400:
        return TellusValidationError(
            message=f"Bad request: {server_message}",
            validation_type="request",
            context={"url": url, "status_code": status_code}
        )

    elif status_code == 401:
        return TellusAuthenticationError(
            message=f"Authentication failed: {server_message}",
            provided=True,  # Credentials were sent but rejected
            context={"url": url}
        )

    elif status_code == 403:
        return TellusAuthorizationError(
            message=f"Forbidden: {server_message}",
            resource=url,
            context={"url": url}
        )

    elif status_code == 404:
        return TellusResourceNotFoundError(
            message=f"Resource not found: {server_message}",
            context={"url": url}
        )

    elif status_code == 409:
        return TellusConflictError(
            message=f"Conflict: {server_message}",
            context={"url": url}
        )

    elif status_code == 422:
        # Convert field errors to dict format
        field_error_dict = {}
        for error in field_errors:
            field = error.get("field", "unknown")
            msg = error.get("message", "validation error")
            if field not in field_error_dict:
                field_error_dict[field] = []
            field_error_dict[field].append(msg)

        return TellusValidationError(
            message=f"Validation error: {server_message}",
            field_errors=field_error_dict,
            validation_type="schema",
            context={"url": url}
        )

    elif status_code == 429:
        # Extract Retry-After header
        retry_after = int(response.headers.get("Retry-After", 60))

        return TellusRateLimitError(
            message=f"Rate limit exceeded: {server_message}",
            retry_after=retry_after,
            context={"url": url}
        )

    elif 500 <= status_code < 600:
        # Extract Retry-After if present
        retry_after_header = response.headers.get("Retry-After")
        retry_after = int(retry_after_header) if retry_after_header else None

        return TellusServerError(
            message=f"Server error ({status_code}): {server_message}",
            status_code=status_code,
            retry_after=retry_after,
            context={"url": url}
        )

    else:
        # Unknown status code
        return TellusClientError(
            message=f"Unexpected HTTP status {status_code}: {server_message}",
            error_code=f"HTTP_{status_code}",
            context={"url": url, "status_code": status_code}
        )


def parse_network_error(exception: Exception, url: str) -> TellusClientError:
    """
    Parse network-level exceptions into TellusClientError.

    Args:
        exception: Original exception (ConnectionError, Timeout, etc.)
        url: Request URL

    Returns:
        Appropriate TellusClientError subclass
    """
    import requests.exceptions

    if isinstance(exception, requests.exceptions.Timeout):
        return TellusTimeoutError(
            message=f"Request timed out: {url}",
            url=url,
            timeout=None,  # Extract from request if available
            original_error=exception
        )

    elif isinstance(exception, requests.exceptions.ConnectionError):
        return TellusConnectionError(
            message=f"Connection failed: {url}. {str(exception)}",
            url=url,
            original_error=exception
        )

    elif isinstance(exception, requests.exceptions.SSLError):
        return TellusConnectionError(
            message=f"SSL/TLS error: {url}. {str(exception)}",
            url=url,
            original_error=exception,
            context={"error_type": "ssl"}
        )

    else:
        return TellusClientError(
            message=f"Network error: {str(exception)}",
            original_error=exception,
            context={"url": url}
        )
```

### HTTP Client Integration Example

```python
class TellusHTTPClient:
    """
    HTTP client with error handling integration.

    This shows how Agent 1's API client should integrate with error handling.
    """

    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> requests.Response:
        """
        Make HTTP request with comprehensive error handling.

        Raises:
            TellusClientError: On any error
        """
        url = f"{self.base_url}{endpoint}"

        try:
            response = requests.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )

            # Check for HTTP errors
            if not response.ok:
                raise parse_http_error(response, url, self.timeout)

            return response

        except TellusClientError:
            # Already parsed, re-raise
            raise

        except Exception as e:
            # Parse network/unexpected errors
            raise parse_network_error(e, url)
```

---

## Graceful Degradation Strategy

### Optional Integration Philosophy

**Key Principle**: Tellus integration is OPTIONAL. The fingerprinting workflow must succeed even if Tellus is unavailable or disabled.

### Configuration States

```yaml
# State 1: Tellus disabled (no errors should occur)
tellus:
  enabled: false

# State 2: Tellus enabled but optional (log warnings, don't crash)
tellus:
  enabled: true
  required: false  # Default
  api_url: "http://localhost:8000"

# State 3: Tellus enabled and required (fail workflow on errors)
tellus:
  enabled: true
  required: true
  api_url: "http://localhost:8000"
```

### Error Handling by State

```python
class TellusClient:
    """Tellus client with graceful degradation."""

    def __init__(self, config: Dict[str, Any]):
        self.enabled = config.get("tellus", {}).get("enabled", False)
        self.required = config.get("tellus", {}).get("required", False)
        self.logger = logging.getLogger(__name__)

    def register_simulation(self, simulation_data: dict) -> Optional[str]:
        """
        Register simulation with Tellus.

        Returns:
            Simulation ID if successful, None if failed and optional

        Raises:
            TellusClientError: Only if required=True
        """
        if not self.enabled:
            self.logger.debug("Tellus integration disabled, skipping registration")
            return None

        try:
            response = self._make_request("POST", "/api/simulations", json=simulation_data)
            sim_id = response.json()["id"]
            self.logger.info(f"Registered simulation with Tellus: {sim_id}")
            return sim_id

        except TellusClientError as e:
            if self.required:
                # Tellus is required, propagate error
                self.logger.error(f"Tellus registration failed (required): {e}")
                raise
            else:
                # Tellus is optional, log warning and continue
                self.logger.warning(
                    f"Tellus registration failed (optional, continuing): {e.message}",
                    extra={"error_context": e.to_dict()}
                )
                return None
```

### Logging Levels by State

| State | Tellus Available | Event | Log Level | Action |
|-------|-----------------|-------|-----------|--------|
| `enabled: false` | N/A | Any operation | DEBUG | Skip silently |
| `enabled: true, required: false` | Yes | Success | INFO | Log success |
| `enabled: true, required: false` | Yes | Failure | WARNING | Log, continue |
| `enabled: true, required: false` | No | Connection error | WARNING | Log, continue |
| `enabled: true, required: true` | Yes | Success | INFO | Log success |
| `enabled: true, required: true` | Yes | Failure | ERROR | Log, raise exception |
| `enabled: true, required: true` | No | Connection error | ERROR | Log, raise exception |

### Partial Success Handling

```python
class PartialSuccessResult:
    """
    Represents partial success when Tellus integration fails.

    Attributes:
        simulation_created: Whether simulation was created locally
        tellus_registered: Whether registered with Tellus
        files_uploaded: List of successfully uploaded files
        errors: List of errors that occurred
    """

    def __init__(self):
        self.simulation_created = False
        self.tellus_registered = False
        self.files_uploaded: List[str] = []
        self.errors: List[TellusClientError] = []

    def is_complete_success(self) -> bool:
        """Check if operation completely succeeded."""
        return self.simulation_created and self.tellus_registered and not self.errors

    def is_partial_success(self) -> bool:
        """Check if operation partially succeeded."""
        return self.simulation_created and not self.tellus_registered

    def summary(self) -> str:
        """Human-readable summary."""
        if self.is_complete_success():
            return "Simulation created and registered with Tellus"
        elif self.is_partial_success():
            return (
                f"Simulation created but Tellus registration failed "
                f"({len(self.errors)} errors). See logs for details."
            )
        else:
            return f"Simulation creation failed ({len(self.errors)} errors)"


def create_simulation_with_tellus(
    simulation_data: dict,
    tellus_client: TellusClient
) -> PartialSuccessResult:
    """
    Create simulation with optional Tellus registration.

    This demonstrates how to handle partial success.
    """
    result = PartialSuccessResult()

    # Step 1: Create local simulation (always required)
    try:
        create_local_simulation(simulation_data)
        result.simulation_created = True
    except Exception as e:
        result.errors.append(
            TellusClientError(
                message=f"Local simulation creation failed: {e}",
                error_code="LOCAL_ERROR",
                original_error=e
            )
        )
        return result  # Can't continue without local simulation

    # Step 2: Register with Tellus (optional)
    try:
        sim_id = tellus_client.register_simulation(simulation_data)
        if sim_id:
            result.tellus_registered = True
        else:
            # Tellus disabled or failed but optional
            result.tellus_registered = False
    except TellusClientError as e:
        # Only reached if required=True
        result.errors.append(e)
        result.tellus_registered = False

    return result
```

### User Communication

```python
def format_partial_success_message(result: PartialSuccessResult) -> str:
    """
    Format user-friendly message for partial success.

    This should be shown in workflow output.
    """
    if result.is_complete_success():
        return (
            "✓ Simulation created successfully\n"
            "✓ Registered with Tellus for tracking"
        )

    elif result.is_partial_success():
        return (
            "✓ Simulation created successfully\n"
            "⚠ Tellus registration failed (workflow will continue)\n"
            "\n"
            "The simulation is ready to run, but won't be tracked in Tellus.\n"
            "Check logs for details on the Tellus error.\n"
            "\n"
            "To retry registration later:\n"
            "  snakemake register_with_tellus --config experiment_id=<id>"
        )

    else:
        errors_formatted = "\n".join(f"  - {e.message}" for e in result.errors)
        return (
            "✗ Simulation creation failed\n"
            "\n"
            "Errors:\n"
            f"{errors_formatted}\n"
            "\n"
            "See troubleshooting guide: docs/guides/troubleshooting.md"
        )
```

---

## Logging Architecture

### Logger Configuration

```python
import logging
import sys
from pathlib import Path

def setup_tellus_logging(
    log_level: str = "INFO",
    log_file: Optional[Path] = None,
    log_to_console: bool = True
) -> logging.Logger:
    """
    Configure logging for Tellus client.

    Args:
        log_level: DEBUG, INFO, WARNING, ERROR, CRITICAL
        log_file: Optional file path for log output
        log_to_console: Whether to log to console

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("tellus_client")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Prevent duplicate handlers
    logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)8s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
```

### Logging Levels by Operation

| Operation | Success | Retryable Error | Non-Retryable Error | Disabled |
|-----------|---------|-----------------|---------------------|----------|
| **Connection** |
| Connect to API | DEBUG | DEBUG (retry attempt) | ERROR | DEBUG |
| Retry delay | N/A | DEBUG | N/A | N/A |
| Max retries reached | N/A | ERROR | ERROR | N/A |
| Circuit breaker open | N/A | WARNING | WARNING | N/A |
| **Authentication** |
| Auth success | DEBUG | N/A | ERROR | DEBUG |
| Auth failure | N/A | N/A | ERROR | N/A |
| **API Operations** |
| Create simulation | INFO | DEBUG (retry) | ERROR | DEBUG |
| Upload file | INFO | DEBUG (retry) | WARNING (if optional) | DEBUG |
| Update metadata | INFO | DEBUG (retry) | WARNING (if optional) | DEBUG |
| **Validation** |
| Data validation | N/A | N/A | ERROR | N/A |
| Schema mismatch | N/A | N/A | ERROR | N/A |
| **Rate Limiting** |
| Rate limit hit | N/A | WARNING | N/A | N/A |
| Waiting for retry | N/A | DEBUG | N/A | N/A |

### Structured Logging

```python
def log_operation(
    logger: logging.Logger,
    operation: str,
    status: str,
    **context
):
    """
    Log operation with structured context.

    Args:
        logger: Logger instance
        operation: Operation name (e.g., "create_simulation")
        status: Status (success, retry, failure, skipped)
        **context: Additional context to log
    """
    log_data = {
        "operation": operation,
        "status": status,
        **context
    }

    if status == "success":
        logger.info(
            f"Operation '{operation}' succeeded",
            extra={"structured_data": log_data}
        )
    elif status == "retry":
        logger.debug(
            f"Operation '{operation}' retrying (attempt {context.get('attempt', '?')})",
            extra={"structured_data": log_data}
        )
    elif status == "failure":
        logger.error(
            f"Operation '{operation}' failed: {context.get('error', 'Unknown error')}",
            extra={"structured_data": log_data}
        )
    elif status == "skipped":
        logger.debug(
            f"Operation '{operation}' skipped (Tellus disabled)",
            extra={"structured_data": log_data}
        )
```

### Example Logging Output

```
2025-10-07 14:32:01 [   DEBUG] tellus_client: Tellus integration disabled, skipping registration
2025-10-07 14:32:05 [    INFO] tellus_client: Operation 'create_simulation' succeeded
2025-10-07 14:32:06 [   DEBUG] tellus_client: Connecting to Tellus API at http://localhost:8000
2025-10-07 14:32:08 [   DEBUG] tellus_client: Operation 'upload_file' retrying (attempt 2/3)
2025-10-07 14:32:10 [    INFO] tellus_client: Uploaded fingerprint to Tellus: fingerprint_123.json
2025-10-07 14:32:15 [ WARNING] tellus_client: Rate limit exceeded, retrying in 60s
2025-10-07 14:33:20 [    INFO] tellus_client: Operation 'update_metadata' succeeded after retry
2025-10-07 14:35:00 [   ERROR] tellus_client: Operation 'create_simulation' failed: Authentication failed
```

---

## Configuration Parameters

### Required Configuration

These parameters must be provided by Agent 3 (Configuration Design):

```yaml
tellus:
  # Enable/disable Tellus integration
  enabled: true  # Default: false

  # Whether Tellus is required for workflow success
  required: false  # Default: false (graceful degradation)

  # Tellus API base URL
  api_url: "http://localhost:8000"

  # Optional authentication
  api_key: null  # Or set via TELLUS_API_KEY env var

  # Network & retry configuration
  timeout: 30.0  # Total timeout for all retries (seconds)
  max_retries: 3  # Maximum retry attempts (per Agent 0)

  # Backoff configuration
  retry_backoff:
    base_delay: 1.0      # Initial delay (seconds)
    multiplier: 2.0      # Exponential multiplier
    max_delay: 30.0      # Maximum delay (seconds)
    jitter_factor: 0.1   # Randomness factor (0-1)

  # Circuit breaker configuration
  circuit_breaker:
    enabled: true
    failure_threshold: 5        # Failures before opening circuit
    recovery_timeout: 60.0      # Seconds before attempting recovery
    half_open_success_threshold: 2  # Successes to close circuit

  # Logging configuration
  logging:
    level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    file: "logs/tellus_client.log"  # Optional log file
    console: true  # Log to console

  # Upload configuration
  upload:
    max_file_size_mb: 100  # Maximum file upload size
    chunk_size_kb: 1024    # Upload chunk size for large files
```

### Environment Variable Overrides

```bash
# Override configuration via environment variables
export TELLUS_ENABLED=true
export TELLUS_API_URL=http://tellus.example.com
export TELLUS_API_KEY=your-secret-key
export TELLUS_TIMEOUT=60.0
export TELLUS_MAX_RETRIES=5
export TELLUS_LOG_LEVEL=DEBUG
```

### Configuration Validation

```python
from pydantic import BaseModel, Field, HttpUrl, validator

class RetryBackoffConfig(BaseModel):
    """Retry backoff configuration."""
    base_delay: float = Field(1.0, gt=0, description="Initial delay in seconds")
    multiplier: float = Field(2.0, gt=1, description="Exponential multiplier")
    max_delay: float = Field(30.0, gt=0, description="Maximum delay in seconds")
    jitter_factor: float = Field(0.1, ge=0, le=1, description="Jitter factor")

    @validator("max_delay")
    def max_delay_must_exceed_base(cls, v, values):
        if "base_delay" in values and v < values["base_delay"]:
            raise ValueError("max_delay must be >= base_delay")
        return v


class CircuitBreakerConfig(BaseModel):
    """Circuit breaker configuration."""
    enabled: bool = True
    failure_threshold: int = Field(5, gt=0)
    recovery_timeout: float = Field(60.0, gt=0)
    half_open_success_threshold: int = Field(2, gt=0)


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = Field("INFO", regex="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    file: Optional[Path] = None
    console: bool = True


class UploadConfig(BaseModel):
    """Upload configuration."""
    max_file_size_mb: int = Field(100, gt=0)
    chunk_size_kb: int = Field(1024, gt=0)


class TellusConfig(BaseModel):
    """Complete Tellus configuration."""
    enabled: bool = False
    required: bool = False
    api_url: HttpUrl
    api_key: Optional[str] = None
    timeout: float = Field(30.0, gt=0)
    max_retries: int = Field(3, ge=1, le=10)
    retry_backoff: RetryBackoffConfig = RetryBackoffConfig()
    circuit_breaker: CircuitBreakerConfig = CircuitBreakerConfig()
    logging: LoggingConfig = LoggingConfig()
    upload: UploadConfig = UploadConfig()

    @validator("api_key", always=True)
    def api_key_from_env(cls, v):
        """Load API key from environment if not provided."""
        if v is None:
            return os.getenv("TELLUS_API_KEY")
        return v

    class Config:
        env_prefix = "TELLUS_"
```

---

## Integration with Agent 1 (API Client)

### Integration Points

Agent 1 (API Interface Design) should integrate error handling at these points:

1. **HTTP Client Layer**: Use `parse_http_error()` and `parse_network_error()`
2. **API Methods**: Apply `@with_retries` decorator
3. **Client Initialization**: Accept `TellusConfig` object
4. **Circuit Breaker**: Wrap critical operations
5. **Logging**: Use structured logging functions

### Example Integration

```python
# Agent 1's TellusClient should look like this:

class TellusClient:
    """
    Tellus API client with integrated error handling.

    Integration points for Agent 2's error handling:
    - __init__: Accept TellusConfig
    - _make_request: Use parse_http_error/parse_network_error
    - Public methods: Apply @with_retries decorator
    - Operations: Wrap in circuit breaker
    """

    def __init__(self, config: TellusConfig):
        """Initialize client with configuration."""
        self.config = config
        self.base_url = str(config.api_url).rstrip("/")
        self.timeout = config.timeout
        self.api_key = config.api_key

        # Setup logging
        self.logger = setup_tellus_logging(
            log_level=config.logging.level,
            log_file=config.logging.file,
            log_to_console=config.logging.console
        )

        # Setup circuit breaker if enabled
        if config.circuit_breaker.enabled:
            self.circuit_breaker = CircuitBreaker(
                failure_threshold=config.circuit_breaker.failure_threshold,
                recovery_timeout=config.circuit_breaker.recovery_timeout,
                half_open_success_threshold=config.circuit_breaker.half_open_success_threshold
            )
        else:
            self.circuit_breaker = None

        # Setup backoff strategy
        self.backoff = ExponentialBackoff(
            base_delay=config.retry_backoff.base_delay,
            multiplier=config.retry_backoff.multiplier,
            max_delay=config.retry_backoff.max_delay,
            jitter_factor=config.retry_backoff.jitter_factor
        )

    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> requests.Response:
        """
        Make HTTP request with error handling.

        This is the integration point for HTTP error parsing.
        """
        url = f"{self.base_url}{endpoint}"

        # Add authentication header if configured
        headers = kwargs.pop("headers", {})
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        try:
            # Use circuit breaker if enabled
            if self.circuit_breaker:
                response = self.circuit_breaker.call(
                    requests.request,
                    method=method,
                    url=url,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs
                )
            else:
                response = requests.request(
                    method=method,
                    url=url,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs
                )

            # Check for HTTP errors
            if not response.ok:
                raise parse_http_error(response, url, self.timeout)

            return response

        except TellusClientError:
            # Already parsed, re-raise
            raise

        except Exception as e:
            # Parse network/unexpected errors
            raise parse_network_error(e, url)

    @with_retries(max_attempts=3, timeout=30.0)  # Use defaults from config
    def create_simulation(self, simulation_data: dict) -> dict:
        """
        Create simulation in Tellus.

        This method has automatic retry logic via decorator.

        Args:
            simulation_data: Simulation metadata

        Returns:
            Created simulation object

        Raises:
            TellusValidationError: If data is invalid
            TellusConnectionError: If cannot connect
            TellusServerError: If server error
        """
        if not self.config.enabled:
            log_operation(
                self.logger,
                "create_simulation",
                "skipped",
                reason="tellus_disabled"
            )
            return {}

        try:
            response = self._make_request(
                "POST",
                "/api/simulations",
                json=simulation_data
            )

            result = response.json()
            log_operation(
                self.logger,
                "create_simulation",
                "success",
                simulation_id=result.get("id")
            )
            return result

        except TellusClientError as e:
            log_operation(
                self.logger,
                "create_simulation",
                "failure",
                error=str(e),
                error_code=e.error_code
            )

            # Re-raise or suppress based on required flag
            if self.config.required:
                raise
            else:
                self.logger.warning(f"Simulation creation failed (optional): {e}")
                return {}
```

### Method Signatures for Agent 1

Agent 1 should implement these methods with error handling:

```python
class TellusClient:
    # Core operations
    def create_simulation(self, data: dict) -> dict: ...
    def get_simulation(self, sim_id: str) -> dict: ...
    def update_simulation(self, sim_id: str, data: dict) -> dict: ...
    def delete_simulation(self, sim_id: str) -> None: ...

    # Location management
    def create_location(self, sim_id: str, location_data: dict) -> dict: ...
    def list_locations(self, sim_id: str) -> List[dict]: ...

    # File operations
    def upload_fingerprint(self, sim_id: str, file_path: Path) -> dict: ...
    def upload_file(self, sim_id: str, file_path: Path, metadata: dict) -> dict: ...
    def list_files(self, sim_id: str) -> List[dict]: ...

    # Health check
    def health_check(self) -> bool: ...
```

All methods should:
1. Check `config.enabled` first
2. Use `@with_retries` decorator for retryable operations
3. Call `_make_request()` which handles error parsing
4. Use structured logging via `log_operation()`
5. Respect `config.required` for error propagation

---

## Error Handling Flows

### Flow 1: Successful Request with Retries

```
┌─────────────────┐
│ User calls      │
│ create_sim()    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ @with_retries   │ ◄──────┐
│ decorator       │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Check circuit   │        │
│ breaker state   │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ _make_request() │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ HTTP request    │        │
│ times out       │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Parse network   │        │
│ error           │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Raise Tellus    │        │
│ TimeoutError    │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Check retryable │        │
│ (Yes, timeout)  │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Log retry at    │        │
│ DEBUG level     │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Calculate       │        │
│ backoff delay   │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Sleep for delay │        │
└────────┬────────┘        │
         │                 │
         ▼                 │
┌─────────────────┐        │
│ Increment       │        │
│ attempt count   │────────┘
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Request         │
│ succeeds        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Log success     │
│ at INFO level   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Return result   │
│ to user         │
└─────────────────┘
```

### Flow 2: Non-Retryable Error (Authentication)

```
┌─────────────────┐
│ User calls      │
│ create_sim()    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ _make_request() │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ HTTP request    │
│ returns 401     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Parse HTTP      │
│ error           │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Create Tellus   │
│ AuthError       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Check retryable │
│ (No, auth)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Log error at    │
│ ERROR level     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Check config    │
│ required flag   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
required=   required=
  true      false
    │         │
    ▼         ▼
┌───────┐ ┌──────┐
│ Raise │ │ Log  │
│ error │ │ warn │
└───────┘ └──┬───┘
    │         │
    │         ▼
    │    ┌──────┐
    │    │Return│
    │    │ None │
    │    └──────┘
    │         │
    └────┬────┘
         │
         ▼
┌─────────────────┐
│ User handles    │
│ exception       │
└─────────────────┘
```

### Flow 3: Circuit Breaker Opens

```
┌─────────────────┐
│ 5 consecutive   │
│ request         │
│ failures        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Circuit breaker │
│ opens           │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Next request    │
│ arrives         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Check circuit   │
│ state (OPEN)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Fail fast with  │
│ ConnectionError │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Log WARNING     │
│ "Circuit open"  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Wait 60s        │
│ (recovery time) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Circuit enters  │
│ HALF_OPEN state │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Next request    │
│ succeeds        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Increment       │
│ success counter │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 2 successes?    │
│ Yes             │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Circuit closes  │
│ Normal ops      │
└─────────────────┘
```

### Flow 4: Graceful Degradation (Tellus Optional)

```
┌─────────────────┐
│ Workflow starts │
│ tellus_enabled: │
│ true, required: │
│ false           │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Create local    │
│ simulation      │
│ ✓ Success       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Try to register │
│ with Tellus     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Connection to   │
│ Tellus fails    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Raise Tellus    │
│ ConnectionError │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Catch in        │
│ register_sim()  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Check required  │
│ flag (false)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Log WARNING:    │
│ "Tellus failed  │
│ (optional)"     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Return None     │
│ instead of ID   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Workflow        │
│ continues       │
│ normally        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ User sees:      │
│ "✓ Simulation   │
│  created        │
│  ⚠ Tellus       │
│  registration   │
│  failed"        │
└─────────────────┘
```

---

## Alignment with Coordination Baseline

### Checklist from Agent 0

- ✓ **Do error messages reference documented troubleshooting?**
  - Yes, all error templates include "See also:" links to `docs/guides/tellus_integration.md` and `docs/guides/troubleshooting.md`
  - Error messages provide specific troubleshooting steps

- ✓ **Are exception types aligned with Tellus API error responses?**
  - Yes, HTTP status code mapping table aligns with FastAPI error responses
  - `parse_http_error()` extracts `detail` field from FastAPI responses
  - Field-level validation errors are parsed from `errors` array

- ✓ **Does retry logic match Agent 0's recommendations?**
  - Yes, default configuration:
    - Max attempts: 3
    - Timeout: 30 seconds
    - Exponential backoff: base 1s, multiplier 2.0, max 30s
    - Jitter: 10% randomness

### Required Exception Classes (from Agent 0)

All four required exception classes are implemented:

1. ✓ `TellusClientError` - Base exception with rich attributes
2. ✓ `TellusConnectionError` - Connection failures (retryable)
3. ✓ `TellusAuthenticationError` - Authentication failures (non-retryable)
4. ✓ `TellusUploadError` - Upload failures (conditionally retryable)

### Additional Exception Classes (Enhanced Design)

Beyond Agent 0's requirements, added:

5. `TellusTimeoutError` - Timeout-specific errors
6. `TellusAuthorizationError` - Permission errors
7. `TellusValidationError` - Data validation errors
8. `TellusResourceNotFoundError` - 404 errors
9. `TellusConflictError` - Duplicate/conflict errors
10. `TellusServerError` - 5xx server errors
11. `TellusRateLimitError` - Rate limiting
12. `TellusConfigurationError` - Client misconfiguration

### Integration Requirements

- ✓ **Tellus is OPTIONAL**: Graceful degradation strategy implemented
- ✓ **Retry logic**: Exponential backoff with jitter, configurable
- ✓ **Timeout**: 30s default, configurable
- ✓ **Actionable messages**: All error templates include troubleshooting steps
- ✓ **Logging strategy**: DEBUG for retries, WARNING/ERROR for failures based on `required` flag
- ✓ **Circuit breaker**: Implemented for cascading failure prevention

---

## Next Steps for Implementation (Iteration 2)

When moving to implementation phase:

1. **Create `tellus_exceptions.py`**: Implement all exception classes
2. **Create `tellus_retry.py`**: Implement retry decorators and backoff
3. **Create `tellus_circuit_breaker.py`**: Implement circuit breaker
4. **Create `tellus_error_parser.py`**: Implement HTTP error parsing
5. **Create `tellus_logging.py`**: Implement logging utilities
6. **Integrate with Agent 1's client**: Add error handling to API methods
7. **Write tests**: Test all error scenarios and retry logic
8. **Update documentation**: Add error reference to docs

---

## Appendix: Error Code Reference

### Error Code Format

`TELLUS_<CATEGORY>_<ERROR>`

### Error Code Catalog

| Code | Exception | HTTP Status | Retryable | Description |
|------|-----------|-------------|-----------|-------------|
| `TELLUS_CONNECTION_ERROR` | `TellusConnectionError` | N/A | Yes | Cannot connect to server |
| `TELLUS_TIMEOUT_ERROR` | `TellusTimeoutError` | N/A | Yes | Request timed out |
| `TELLUS_AUTH_ERROR` | `TellusAuthenticationError` | 401 | No | Authentication failed |
| `TELLUS_AUTHORIZATION_ERROR` | `TellusAuthorizationError` | 403 | No | Insufficient permissions |
| `TELLUS_VALIDATION_ERROR` | `TellusValidationError` | 400, 422 | No | Data validation failed |
| `TELLUS_NOT_FOUND` | `TellusResourceNotFoundError` | 404 | No | Resource not found |
| `TELLUS_CONFLICT` | `TellusConflictError` | 409 | No | Duplicate or state conflict |
| `TELLUS_UPLOAD_ERROR` | `TellusUploadError` | N/A | Varies | File upload failed |
| `TELLUS_SERVER_ERROR` | `TellusServerError` | 500-599 | Yes | Server-side error |
| `TELLUS_RATE_LIMIT` | `TellusRateLimitError` | 429 | Yes | Rate limit exceeded |
| `TELLUS_CONFIG_ERROR` | `TellusConfigurationError` | N/A | No | Client misconfigured |

---

**End of Document**

This architecture provides a comprehensive foundation for robust error handling in the Tellus API client. All designs are ready for implementation in Iteration 2.
