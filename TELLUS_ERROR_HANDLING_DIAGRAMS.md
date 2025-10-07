# Tellus Error Handling - Visual Diagrams

**Agent 2 Deliverable - Iteration 1**

This document provides visual diagrams for the error handling architecture.

---

## Exception Hierarchy Diagram

```
TellusClientError (Base)
│
├── TellusConnectionError (retryable)
│   └── TellusTimeoutError (retryable)
│
├── TellusAuthenticationError (non-retryable)
│   └── TellusAuthorizationError (non-retryable)
│
├── TellusValidationError (non-retryable)
│   ├── field_errors: Dict[str, List[str]]
│   └── validation_type: str
│
├── TellusResourceNotFoundError (non-retryable)
│   ├── resource_type: str
│   └── resource_id: str
│
├── TellusConflictError (non-retryable)
│   └── conflict_type: str
│
├── TellusUploadError (conditionally retryable)
│   ├── file_path: Path
│   ├── upload_type: str
│   └── bytes_sent: int
│
├── TellusServerError (retryable)
│   ├── status_code: int
│   └── retry_after: int
│
├── TellusRateLimitError (retryable)
│   ├── retry_after: int
│   ├── limit: int
│   └── window: str
│
└── TellusConfigurationError (non-retryable)
    ├── config_key: str
    ├── expected: str
    └── actual: Any

Base Attributes (all exceptions):
  - message: str
  - error_code: str
  - context: Dict[str, Any]
  - original_error: Exception
  - timestamp: datetime
  - retryable: bool
```

---

## Retry Decision Tree

```
                    ┌─────────────────┐
                    │ Exception Raised│
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Is retryable    │
                    │ flag True?      │
                    └────────┬────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
               NO                        YES
                │                         │
                ▼                         ▼
        ┌───────────────┐        ┌──────────────┐
        │ Log ERROR     │        │ Attempt count│
        │ Raise         │        │ < max?       │
        │ immediately   │        └──────┬───────┘
        └───────────────┘               │
                                ┌───────┴────────┐
                                │                │
                               NO               YES
                                │                │
                                ▼                ▼
                        ┌───────────┐    ┌──────────────┐
                        │ Log ERROR │    │ Is RateLimit?│
                        │ Max retries│   └──────┬───────┘
                        │ exhausted  │          │
                        │ Raise      │    ┌─────┴─────┐
                        └───────────┘    │           │
                                        YES          NO
                                         │           │
                                         ▼           ▼
                                ┌────────────┐  ┌──────────┐
                                │ Use retry_ │  │ Calculate│
                                │ after from │  │ exponent.│
                                │ header     │  │ backoff  │
                                └──────┬─────┘  └─────┬────┘
                                       │              │
                                       └──────┬───────┘
                                              │
                                              ▼
                                      ┌───────────────┐
                                      │ Log DEBUG     │
                                      │ "Retrying in  │
                                      │ Xs"           │
                                      └───────┬───────┘
                                              │
                                              ▼
                                      ┌───────────────┐
                                      │ Sleep(delay)  │
                                      └───────┬───────┘
                                              │
                                              ▼
                                      ┌───────────────┐
                                      │ Retry request │
                                      └───────────────┘
```

---

## Circuit Breaker State Machine

```
                        ┌─────────────┐
                   ┌───▶│   CLOSED    │◀────┐
                   │    │  (Normal)   │     │
                   │    └──────┬──────┘     │
                   │           │            │
                   │           │ 5 consecutive
                   │           │ failures   │
                   │           ▼            │
                   │    ┌─────────────┐     │
                   │    │    OPEN     │     │
                   │    │ (Fail Fast) │     │
                   │    └──────┬──────┘     │
                   │           │            │
                   │           │ Wait 60s   │
                   │           │ recovery   │
                   │           │ timeout    │
                   │           ▼            │
                   │    ┌─────────────┐     │
                   │    │ HALF_OPEN   │     │
                   │    │  (Testing)  │     │
                   │    └──────┬──────┘     │
                   │           │            │
                   │      ┌────┴─────┐      │
                   │      │          │      │
                   │  Success x2   Failure  │
                   │      │          │      │
                   └──────┘          └──────┘

State Behaviors:
  CLOSED:
    - Allow all requests
    - Count consecutive failures
    - Reset counter on success
    - Threshold: 5 failures → OPEN

  OPEN:
    - Reject all requests immediately
    - Raise TellusConnectionError
    - Wait recovery_timeout (60s)
    - Automatically → HALF_OPEN after timeout

  HALF_OPEN:
    - Allow limited requests (test recovery)
    - Count successes
    - 2 successes → CLOSED
    - 1 failure → OPEN
```

---

## Request Flow with Error Handling

```
┌────────────────────────────────────────────────────────────────────┐
│                        User Code                                   │
│  client.create_simulation(data)                                    │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                     @with_retries Decorator                        │
│  - Initialize retry counter                                        │
│  - Start timeout timer                                             │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                    Circuit Breaker Check                           │
│  State: CLOSED → Allow                                             │
│  State: OPEN → Fail fast (raise ConnectionError)                   │
│  State: HALF_OPEN → Allow (test mode)                              │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                      _make_request()                               │
│  - Add authentication headers                                      │
│  - Set timeout                                                     │
│  - Make HTTP request                                               │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
                        ┌───────────────┐
                        │ HTTP Request  │
                        │  to Tellus    │
                        └───────┬───────┘
                                │
                    ┌───────────┴────────────┐
                    │                        │
                 Success                   Error
                    │                        │
                    ▼                        ▼
        ┌──────────────────┐      ┌──────────────────┐
        │ HTTP 200-299     │      │ HTTP 4xx/5xx     │
        │ Return response  │      │ or Network Error │
        └────────┬─────────┘      └────────┬─────────┘
                 │                         │
                 │                         ▼
                 │               ┌──────────────────┐
                 │               │ Parse Error      │
                 │               │ - HTTP: parse_http_error()
                 │               │ - Network: parse_network_error()
                 │               └────────┬─────────┘
                 │                        │
                 │                        ▼
                 │               ┌──────────────────┐
                 │               │ Create Tellus    │
                 │               │ Exception        │
                 │               │ (appropriate type)
                 │               └────────┬─────────┘
                 │                        │
                 │                        ▼
                 │               ┌──────────────────┐
                 │               │ Should Retry?    │
                 │               │ - Check retryable
                 │               │ - Check attempt   │
                 │               └────┬───────┬─────┘
                 │                    │       │
                 │                   NO      YES
                 │                    │       │
                 │                    ▼       ▼
                 │            ┌─────────┐  ┌───────────┐
                 │            │Log ERROR│  │ Log DEBUG │
                 │            │ Raise   │  │ Calculate │
                 │            │exception│  │ backoff   │
                 │            └─────────┘  └─────┬─────┘
                 │                               │
                 │                               ▼
                 │                        ┌──────────────┐
                 │                        │ Sleep(delay) │
                 │                        └──────┬───────┘
                 │                               │
                 │                               ▼
                 │                        ┌──────────────┐
                 │                        │ Retry request│
                 │                        │ (loop back)  │
                 │                        └──────────────┘
                 │
                 ▼
        ┌──────────────────┐
        │ Update Circuit   │
        │ Breaker:         │
        │ - Success count  │
        │ - Reset failures │
        └────────┬─────────┘
                 │
                 ▼
        ┌──────────────────┐
        │ Log SUCCESS      │
        │ Return result    │
        │ to user          │
        └──────────────────┘
```

---

## Graceful Degradation Flow

```
┌─────────────────────────────────────────────────────────────┐
│                   Workflow Execution                        │
│                                                             │
│  Step 1: Create local simulation                           │
│  Step 2: Register with Tellus (optional)                   │
│  Step 3: Continue workflow                                 │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
                ┌───────────────────────┐
                │ Check tellus.enabled  │
                └───────────┬───────────┘
                            │
                ┌───────────┴────────────┐
                │                        │
           enabled=false            enabled=true
                │                        │
                ▼                        ▼
        ┌───────────────┐      ┌────────────────┐
        │ Log DEBUG:    │      │ Attempt Tellus │
        │ "Skipping"    │      │ registration   │
        │ Return None   │      └────────┬───────┘
        └───────┬───────┘               │
                │                       │
                │              ┌────────┴────────┐
                │              │                 │
                │           Success            Error
                │              │                 │
                │              ▼                 ▼
                │     ┌────────────────┐  ┌─────────────┐
                │     │ Log INFO:      │  │ Check       │
                │     │ "Registered"   │  │ required    │
                │     │ Return sim_id  │  │ flag        │
                │     └────────┬───────┘  └──────┬──────┘
                │              │                 │
                │              │        ┌────────┴────────┐
                │              │        │                 │
                │              │   required=true    required=false
                │              │        │                 │
                │              │        ▼                 ▼
                │              │  ┌──────────┐    ┌──────────────┐
                │              │  │Log ERROR │    │ Log WARNING  │
                │              │  │Raise exc │    │ "Failed but  │
                │              │  │STOP      │    │ optional"    │
                │              │  │workflow  │    │ Return None  │
                │              │  └──────────┘    └──────┬───────┘
                │              │                         │
                └──────────────┴─────────────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Continue Workflow    │
                    │                      │
                    │ Result communicated: │
                    │ ✓ Simulation created │
                    │ ⚠ Tellus optional    │
                    │   error (if any)     │
                    └──────────────────────┘
```

---

## HTTP Status Code Mapping

```
HTTP Response
     │
     ▼
┌─────────────────────────────────────────┐
│        Status Code Analysis             │
└────────────────┬────────────────────────┘
                 │
    ┌────────────┼────────────┬───────────┬──────────┐
    │            │            │           │          │
  1xx          2xx          3xx         4xx        5xx
  Info       Success    Redirect     Client     Server
    │            │            │        Error      Error
    │            │            │           │          │
    ▼            ▼            ▼           ▼          ▼
Continue     Return      Follow      Parse       Parse
Normal       Result     Redirect    4xx Map     5xx Map
    │            │            │           │          │
    │            │            │           │          │
    │            │            │           ▼          │
    │            │            │    ┌──────────────┐  │
    │            │            │    │ 400 → Validation
    │            │            │    │ 401 → Authentication
    │            │            │    │ 403 → Authorization
    │            │            │    │ 404 → NotFound
    │            │            │    │ 409 → Conflict
    │            │            │    │ 422 → Validation
    │            │            │    │ 429 → RateLimit
    │            │            │    └──────────────┘  │
    │            │            │                      │
    │            │            │                      ▼
    │            │            │               ┌──────────────┐
    │            │            │               │ 500 → Server │
    │            │            │               │ 502 → Server │
    │            │            │               │ 503 → Server │
    │            │            │               │ 504 → Timeout│
    │            │            │               └──────────────┘
    │            │            │                      │
    └────────────┴────────────┴──────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ Raise appropriate│
                    │ TellusException  │
                    └──────────────────┘
```

---

## Exponential Backoff Visualization

```
Attempt Sequence with 3 max retries:

Time: 0s
│
├─ Attempt 1 (initial)
│  │
│  └─ FAIL (timeout)
│     │
│     ▼
│  Calculate delay: 1.0 * (2^0) + jitter(0-0.1s) = ~1.0s
│     │
│     ▼
Time: 1s
│
├─ Sleep ~1.0s
│
Time: 2s
│
├─ Attempt 2 (retry 1)
│  │
│  └─ FAIL (connection error)
│     │
│     ▼
│  Calculate delay: 1.0 * (2^1) + jitter(0-0.1s) = ~2.0s
│     │
│     ▼
Time: 4s
│
├─ Sleep ~2.0s
│
Time: 6s
│
├─ Attempt 3 (retry 2, final)
│  │
│  └─ SUCCESS or FAIL
│     │
│     ▼
│  If FAIL: Raise exception (max retries exhausted)
│  If SUCCESS: Return result
│
Time: 6-7s (total time)

Visual Delay Progression:
Attempt:  1        2              3
Delay:    0s      ~1s            ~2s
Total:    0s      ~1s            ~3s

         │▓│
         │▓│
         │▓│       │▓▓▓▓▓▓│
         │▓│       │▓▓▓▓▓▓│
         │▓│       │▓▓▓▓▓▓│      │▓▓▓▓▓▓▓▓▓▓▓▓│
         │▓│       │▓▓▓▓▓▓│      │▓▓▓▓▓▓▓▓▓▓▓▓│
        ─┴─┴───────┴──────┴──────┴────────────┴────▶ Time
         0s        1s            3s
       Initial  After 1s      After 2s more
                backoff        backoff

Characteristics:
  - Delays grow exponentially (1s, 2s, 4s, 8s...)
  - Jitter prevents thundering herd
  - Capped at max_delay (30s) for very long sequences
  - Total time reasonable (3s for 3 attempts)
```

---

## Configuration Hierarchy

```
Configuration Sources (priority order):

1. Environment Variables (highest priority)
   │
   ├─ TELLUS_ENABLED=true
   ├─ TELLUS_API_URL=http://...
   ├─ TELLUS_API_KEY=secret
   ├─ TELLUS_TIMEOUT=60.0
   └─ TELLUS_MAX_RETRIES=5
   │
   ▼
2. config/config.yaml
   │
   tellus:
     enabled: true
     required: false
     api_url: "http://localhost:8000"
     timeout: 30.0
     max_retries: 3
     retry_backoff:
       base_delay: 1.0
       multiplier: 2.0
       max_delay: 30.0
       jitter_factor: 0.1
     circuit_breaker:
       enabled: true
       failure_threshold: 5
       recovery_timeout: 60.0
   │
   ▼
3. Defaults (lowest priority)
   │
   - enabled: false
   - required: false
   - timeout: 30.0
   - max_retries: 3
   - All other sensible defaults

Validation Flow:

Raw Config
   │
   ▼
Pydantic Model (TellusConfig)
   │
   ├─ Type validation
   ├─ Range validation
   ├─ Cross-field validation
   └─ Environment variable injection
   │
   ▼
Validated Config Object
   │
   └─ Used by TellusClient
```

---

## Logging Output Example

```
Timeline of a typical request with retries:

2025-10-07 14:32:00 [   DEBUG] tellus_client: Connecting to Tellus API at http://localhost:8000
2025-10-07 14:32:00 [   DEBUG] tellus_client: Circuit breaker state: CLOSED
2025-10-07 14:32:01 [   DEBUG] tellus_client: HTTP POST /api/simulations
2025-10-07 14:32:05 [   DEBUG] tellus_client: Request timeout after 4.0s
2025-10-07 14:32:05 [   DEBUG] tellus_client: Operation 'create_simulation' retrying (attempt 1/3)
2025-10-07 14:32:05 [   DEBUG] tellus_client: Retry delay: 1.05s (exponential backoff)
2025-10-07 14:32:06 [   DEBUG] tellus_client: HTTP POST /api/simulations (retry 1)
2025-10-07 14:32:07 [    INFO] tellus_client: HTTP 201 Created
2025-10-07 14:32:07 [    INFO] tellus_client: Operation 'create_simulation' succeeded
2025-10-07 14:32:07 [   DEBUG] tellus_client: Response: {"id": "sim_123", "name": "PI_2284"}
2025-10-07 14:32:07 [    INFO] tellus_client: Registered simulation with Tellus: sim_123

Log Level Distribution:
  DEBUG:   Technical details, retries, delays, request/response data
  INFO:    Successful operations, important state changes
  WARNING: Optional operations failed, rate limits, circuit breaker state
  ERROR:   Required operations failed, max retries exhausted
  CRITICAL: (Reserved for catastrophic failures)

Verbosity Control:
  DEBUG:   Full trace (development, troubleshooting)
  INFO:    Normal operations (production default)
  WARNING: Problems that don't stop workflow
  ERROR:   Failures that stop workflow (if required=true)
```

---

## Error Message Anatomy

```
┌────────────────────────────────────────────────────────────────┐
│ [TELLUS_CONNECTION_ERROR] Cannot connect to Tellus API at      │
│ http://localhost:8000.                                         │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ Details:                                                       │
│   - URL: http://localhost:8000                                 │
│   - Timeout: 30.0s                                             │
│   - Attempt: 2/3                                               │
│   - Original error: Connection refused                         │
│                                                                │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ Troubleshooting:                                               │
│   1. Check if Tellus server is running:                        │
│      $ curl http://localhost:8000/health                       │
│                                                                │
│   2. Verify TELLUS_API_URL environment variable or config:     │
│      $ echo $TELLUS_API_URL                                    │
│                                                                │
│   3. Check network connectivity:                               │
│      $ ping localhost                                          │
│                                                                │
│   4. Review Tellus server logs:                                │
│      $ docker logs tellus-web                                  │
│                                                                │
│   5. If using Docker, ensure container is accessible:          │
│      $ docker ps | grep tellus                                 │
│                                                                │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ See also: docs/guides/tellus_integration.md#troubleshooting   │
│                                                                │
└────────────────────────────────────────────────────────────────┘

Components:
  ┌─────────────────────────┐
  │ [ERROR_CODE]            │ Machine-readable identifier
  └─────────────────────────┘
  ┌─────────────────────────┐
  │ Brief description       │ Human-readable summary
  └─────────────────────────┘
  ┌─────────────────────────┐
  │ Details                 │ Context-specific information
  └─────────────────────────┘
  ┌─────────────────────────┐
  │ Troubleshooting         │ Actionable steps to resolve
  └─────────────────────────┘
  ┌─────────────────────────┐
  │ See also                │ Link to documentation
  └─────────────────────────┘
```

---

**End of Diagrams Document**
