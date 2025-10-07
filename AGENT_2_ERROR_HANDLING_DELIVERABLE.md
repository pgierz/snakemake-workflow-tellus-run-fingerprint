# Agent 2: Error Handling Architecture - Final Deliverable

**Project:** Tellus API Client Implementation
**Iteration:** 1 (Foundation & Architecture)
**Agent:** Agent 2 - Error Handling Architecture
**Date:** 2025-10-07
**Status:** Design Complete - Ready for Implementation

---

## Executive Summary

Agent 2 has completed the comprehensive error handling architecture design for the Tellus API client integration. This deliverable provides production-ready specifications for robust, resilient error handling with graceful degradation.

**Key Achievements:**
- ✅ Designed 12-class exception hierarchy aligned with Agent 0 requirements
- ✅ Specified retry strategy with exponential backoff (3 attempts, 30s timeout)
- ✅ Designed circuit breaker pattern for cascading failure prevention
- ✅ Created actionable error message templates linking to documentation
- ✅ Defined HTTP status code → exception mapping
- ✅ Designed graceful degradation for optional Tellus integration
- ✅ Specified logging strategy (DEBUG for retries, WARNING/ERROR for failures)
- ✅ Defined configuration schema for Agent 3
- ✅ Specified integration points for Agent 1's API client

---

## Deliverable Documents

This deliverable consists of 4 comprehensive documents:

### 1. **TELLUS_ERROR_HANDLING_ARCHITECTURE.md** (Primary Specification)
   - **Size:** ~2,500 lines
   - **Content:** Complete architectural specification
   - **Sections:**
     - Exception hierarchy (12 classes with full specifications)
     - Retry strategy & resilience patterns
     - Error message templates (9 templates)
     - HTTP integration & status code mapping
     - Graceful degradation strategy
     - Logging architecture
     - Configuration parameters
     - Integration with Agent 1
     - Error handling flows
     - Alignment with Agent 0 baseline

### 2. **TELLUS_ERROR_HANDLING_SUMMARY.md** (Executive Summary)
   - **Size:** ~600 lines
   - **Content:** High-level overview for stakeholders
   - **Sections:**
     - Key design decisions
     - Exception types and retry strategy
     - HTTP status code mapping table
     - Integration points with Agent 1
     - Configuration schema
     - Error handling flows
     - Alignment checklist
     - Implementation checklist
     - Questions for other agents

### 3. **TELLUS_ERROR_HANDLING_DIAGRAMS.md** (Visual Reference)
   - **Size:** ~800 lines
   - **Content:** ASCII diagrams and flowcharts
   - **Diagrams:**
     - Exception hierarchy tree
     - Retry decision tree
     - Circuit breaker state machine
     - Request flow with error handling
     - Graceful degradation flow
     - HTTP status code mapping
     - Exponential backoff visualization
     - Configuration hierarchy
     - Logging output examples
     - Error message anatomy

### 4. **TELLUS_ERROR_HANDLING_QUICK_REFERENCE.md** (Developer Guide)
   - **Size:** ~800 lines
   - **Content:** Practical implementation guide
   - **Sections:**
     - Exception quick reference
     - Code snippets (10 common patterns)
     - Testing checklist
     - Configuration examples
     - Error handling decision tree
     - Common mistakes to avoid
     - Debugging tips
     - File structure recommendations
     - Performance considerations

---

## Design Highlights

### Exception Hierarchy (12 Classes)

**Base Class:**
- `TellusClientError` - Rich base with error_code, context, timestamp, retryable flag

**Network Errors (Retryable):**
- `TellusConnectionError` - Connection failures
- `TellusTimeoutError` - Request timeouts

**Authentication/Authorization (Non-Retryable):**
- `TellusAuthenticationError` - Invalid credentials
- `TellusAuthorizationError` - Insufficient permissions

**Data Errors (Non-Retryable):**
- `TellusValidationError` - Schema/validation failures
- `TellusResourceNotFoundError` - 404 errors
- `TellusConflictError` - Duplicate/state conflicts

**Operational Errors:**
- `TellusUploadError` - File upload failures (conditionally retryable)
- `TellusServerError` - 5xx errors (retryable)
- `TellusRateLimitError` - 429 rate limiting (retryable)
- `TellusConfigurationError` - Client misconfiguration (non-retryable)

### Retry Strategy

**Algorithm:** Exponential backoff with jitter
- Initial delay: 1 second
- Multiplier: 2.0
- Max delay: 30 seconds
- Jitter: 10% randomness
- Max attempts: 3 (configurable)
- Total timeout: 30 seconds (configurable)

**Retryable Exceptions:** Connection, Timeout, Server, RateLimit, Upload (conditional)
**Non-Retryable:** Authentication, Authorization, Validation, NotFound, Conflict, Configuration

### Circuit Breaker

**Purpose:** Prevent cascading failures during extended outages

**Configuration:**
- Failure threshold: 5 consecutive failures
- Recovery timeout: 60 seconds
- Half-open success threshold: 2 successes

**States:** CLOSED (normal) → OPEN (fail fast) → HALF_OPEN (testing) → CLOSED

### Graceful Degradation

**Three Modes:**
1. `enabled: false` → Skip silently (DEBUG log)
2. `enabled: true, required: false` → Log WARNING, continue workflow
3. `enabled: true, required: true` → Log ERROR, raise exception

**Philosophy:** Tellus integration is OPTIONAL by default. Workflow succeeds even if Tellus unavailable.

### Error Message Design

All error messages follow this template:
```
[ERROR_CODE] Brief description

Details:
  - Contextual information

Troubleshooting:
  1. Actionable steps
  2. Diagnostic commands
  3. Where to get help

See also: <documentation link>
```

---

## Alignment with Agent 0 Requirements

### Required Exception Classes ✅

- ✅ `TellusClientError` - Base exception (enhanced with rich attributes)
- ✅ `TellusConnectionError` - Connection failures (retryable, as specified)
- ✅ `TellusAuthenticationError` - Auth failures (non-retryable, as specified)
- ✅ `TellusUploadError` - Upload failures (conditionally retryable)

### Retry Configuration ✅

- ✅ Max attempts: 3 (configurable)
- ✅ Timeout: 30 seconds (configurable)
- ✅ Exponential backoff (specified algorithm)

### Integration Requirements ✅

- ✅ Tellus is optional (graceful degradation strategy)
- ✅ Actionable error messages (templates with troubleshooting steps)
- ✅ Documentation references (all errors link to docs)
- ✅ Appropriate logging (DEBUG for retries, WARNING/ERROR for failures)

---

## Integration Points

### For Agent 1 (API Interface Design)

**Required Integrations:**

1. **Client Initialization:**
   ```python
   def __init__(self, config: TellusConfig):
       self.logger = setup_tellus_logging(...)
       self.backoff = ExponentialBackoff(...)
       self.circuit_breaker = CircuitBreaker(...)
   ```

2. **HTTP Request Method:**
   ```python
   def _make_request(self, method, endpoint, **kwargs):
       # Use parse_http_error() and parse_network_error()
   ```

3. **Apply Retry Decorator:**
   ```python
   @with_retries(max_attempts=3, timeout=30.0)
   def create_simulation(self, data: dict) -> dict:
       ...
   ```

4. **Graceful Degradation:**
   ```python
   if self.config.enabled:
       try:
           return self.create_simulation(data)
       except TellusClientError as e:
           if not self.config.required:
               logger.warning(f"Optional Tellus error: {e}")
               return None
           raise
   ```

**Method Signatures:**
- `create_simulation(data: dict) -> dict`
- `get_simulation(sim_id: str) -> dict`
- `update_simulation(sim_id: str, data: dict) -> dict`
- `delete_simulation(sim_id: str) -> None`
- `create_location(sim_id: str, location_data: dict) -> dict`
- `upload_fingerprint(sim_id: str, file_path: Path) -> dict`
- `upload_file(sim_id: str, file_path: Path, metadata: dict) -> dict`
- `health_check() -> bool`

### For Agent 3 (Configuration Design)

**Required Configuration Schema:**

```yaml
tellus:
  # Core settings
  enabled: true              # Enable/disable Tellus
  required: false            # Whether Tellus is required for success
  api_url: "http://..."      # Tellus API base URL
  api_key: null              # Optional API key (or from env)

  # Retry settings
  timeout: 30.0              # Total timeout (seconds)
  max_retries: 3             # Max retry attempts
  retry_backoff:
    base_delay: 1.0          # Initial delay
    multiplier: 2.0          # Exponential multiplier
    max_delay: 30.0          # Max delay cap
    jitter_factor: 0.1       # Randomness (0-1)

  # Circuit breaker
  circuit_breaker:
    enabled: true
    failure_threshold: 5
    recovery_timeout: 60.0
    half_open_success_threshold: 2

  # Logging
  logging:
    level: "INFO"            # DEBUG, INFO, WARNING, ERROR, CRITICAL
    file: "logs/tellus_client.log"
    console: true

  # Upload limits
  upload:
    max_file_size_mb: 100
    chunk_size_kb: 1024
```

**Environment Variable Support:**
- `TELLUS_ENABLED`
- `TELLUS_API_URL`
- `TELLUS_API_KEY`
- `TELLUS_TIMEOUT`
- `TELLUS_MAX_RETRIES`
- `TELLUS_LOG_LEVEL`

### For Agent 4 (Implementation)

**Implementation Structure:**

```
workflow/scripts/tellus_client/
├── __init__.py
├── exceptions.py          # All exception classes
├── retry.py               # Retry logic and decorators
├── circuit_breaker.py     # Circuit breaker
├── error_parser.py        # HTTP/network error parsing
├── logging.py             # Logging utilities
├── config.py              # Configuration models (Pydantic)
└── client.py              # Main TellusClient

tests/
├── test_exceptions.py
├── test_retry.py
├── test_circuit_breaker.py
├── test_error_parser.py
├── test_logging.py
├── test_config.py
└── test_client_integration.py
```

**Testing Requirements:**
- Unit tests for each exception type
- Retry logic tests with mocked delays
- Circuit breaker state transition tests
- HTTP error parsing tests
- Graceful degradation scenario tests
- Configuration validation tests
- Integration tests with real HTTP calls (mocked Tellus server)

---

## Implementation Checklist

When moving to Iteration 2 (Implementation):

- [ ] **Create exception classes** (`exceptions.py`)
  - [ ] Base `TellusClientError` with all attributes
  - [ ] 11 specialized exception types
  - [ ] `to_dict()` serialization methods
  - [ ] Rich `__str__()` representations

- [ ] **Implement retry logic** (`retry.py`)
  - [ ] `ExponentialBackoff` class
  - [ ] `should_retry()` decision function
  - [ ] `@with_retries` decorator
  - [ ] Timeout enforcement

- [ ] **Implement circuit breaker** (`circuit_breaker.py`)
  - [ ] `CircuitBreaker` class
  - [ ] State machine (CLOSED → OPEN → HALF_OPEN)
  - [ ] Failure/success counting
  - [ ] Recovery timeout logic

- [ ] **Implement error parsing** (`error_parser.py`)
  - [ ] `parse_http_error()` function
  - [ ] `parse_network_error()` function
  - [ ] HTTP status → exception mapping
  - [ ] FastAPI error response parsing

- [ ] **Implement logging** (`logging.py`)
  - [ ] `setup_tellus_logging()` function
  - [ ] `log_operation()` structured logging
  - [ ] Log formatters

- [ ] **Implement configuration** (`config.py`)
  - [ ] Pydantic models for validation
  - [ ] Environment variable support
  - [ ] Validation logic

- [ ] **Integrate with Agent 1's client** (`client.py`)
  - [ ] Update `_make_request()` with error handling
  - [ ] Apply `@with_retries` to public methods
  - [ ] Add circuit breaker integration
  - [ ] Add graceful degradation logic

- [ ] **Write comprehensive tests**
  - [ ] All exception types
  - [ ] Retry scenarios
  - [ ] Circuit breaker scenarios
  - [ ] Error parsing
  - [ ] Configuration validation
  - [ ] Integration tests

- [ ] **Update documentation**
  - [ ] Error reference in `docs/guides/tellus_integration.md`
  - [ ] Troubleshooting guide updates
  - [ ] Configuration examples
  - [ ] Integration examples

---

## Key Design Principles

1. **Fail Fast for Permanent Errors**
   - Authentication, validation, configuration errors → immediate failure
   - No retry on errors that won't fix themselves

2. **Retry Intelligently for Transient Errors**
   - Network, timeout, server errors → exponential backoff
   - Rate limits → respect Retry-After header

3. **Never Crash the Workflow**
   - When `tellus_enabled: false` → skip silently
   - When `required: false` → log warning, continue
   - Only fail when `required: true`

4. **Provide Context-Rich Errors**
   - Error code for machine parsing
   - Human-readable message
   - Troubleshooting steps
   - Documentation links

5. **Log at Appropriate Levels**
   - DEBUG: Retries, technical details
   - INFO: Successful operations
   - WARNING: Optional failures
   - ERROR: Required failures

6. **Prevent Cascading Failures**
   - Circuit breaker opens after repeated failures
   - Fail fast during outages
   - Automatic recovery testing

---

## Performance Characteristics

### Retry Overhead

**Best Case (success first try):** 0s overhead
**Average Case (success after 1 retry):** ~1s overhead
**Worst Case (all retries fail):** ~3s overhead (1s + 2s backoff)
**Timeout Protection:** 30s max (configurable)

### Circuit Breaker Impact

**CLOSED state:** No overhead
**OPEN state:** Immediate failure (fail fast, good for performance)
**HALF_OPEN state:** Normal overhead

### Logging Performance

**DEBUG level:** Minimal impact (disabled in production)
**Structured logging:** Slightly more overhead, worth it for observability

---

## Questions for Other Agents

### For Agent 1 (API Interface):
1. Do you need any additional exception types beyond the 12 specified?
2. Should we add bulk operation error handling (e.g., partial batch upload)?
3. Do you need streaming upload support with progress tracking?
4. Should health check be blocking or async?

### For Agent 3 (Configuration):
1. Should circuit breaker be opt-in or opt-out (currently opt-out)?
2. Should we support per-endpoint timeout configuration?
3. Do you need configuration profiles (dev, staging, prod)?
4. Should API key support multiple authentication methods (Bearer, API key, etc.)?

### For Agent 4 (Implementation):
1. Should we create a custom logging formatter for structured logs (JSON)?
2. Do you need error metrics/monitoring integration (Prometheus, StatsD)?
3. Should we add error event hooks for custom handlers?
4. Do you need async/await support for the client?

---

## Success Criteria

This design is considered successful if:

- ✅ All Agent 0 requirements met (4 exception classes, retry logic, timeout)
- ✅ Graceful degradation works (workflow succeeds when Tellus disabled/unavailable)
- ✅ Error messages are actionable (troubleshooting steps, documentation links)
- ✅ Retry logic is resilient (exponential backoff, circuit breaker)
- ✅ Logging is appropriate (DEBUG for retries, not spamming logs)
- ✅ Configuration is validated (Pydantic models, environment variables)
- ✅ Integration with Agent 1 is clear (specified integration points)
- ✅ Implementation is testable (clear separation of concerns)

---

## Risk Assessment

### Low Risks ✅
- Exception hierarchy design (standard Python patterns)
- Retry logic (well-established algorithm)
- Configuration validation (Pydantic is mature)

### Medium Risks ⚠️
- Circuit breaker complexity (state machine needs careful testing)
- Graceful degradation (many edge cases to consider)
- Error message maintenance (templates need to stay in sync with docs)

### Mitigation Strategies
- Comprehensive unit tests for circuit breaker
- Integration tests for graceful degradation scenarios
- Automated link checking for documentation references
- Regular error message reviews with users

---

## Next Steps

1. **Review with Agent 0** (Coordinator)
   - Verify alignment with baseline requirements
   - Get approval to proceed to implementation

2. **Coordinate with Agent 1** (API Interface)
   - Review integration points
   - Clarify any questions about method signatures
   - Agree on error handling strategy

3. **Coordinate with Agent 3** (Configuration)
   - Finalize configuration schema
   - Agree on environment variable naming
   - Validate configuration validation logic

4. **Begin Implementation** (Agent 4 or Iteration 2)
   - Follow implementation checklist
   - Write tests alongside code
   - Update documentation as needed

---

## Document Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-07 | Agent 2 | Initial design complete |

---

## Contact & Questions

For questions about this design:
- Review the full architecture: `TELLUS_ERROR_HANDLING_ARCHITECTURE.md`
- Check visual diagrams: `TELLUS_ERROR_HANDLING_DIAGRAMS.md`
- See implementation guide: `TELLUS_ERROR_HANDLING_QUICK_REFERENCE.md`
- Consult executive summary: `TELLUS_ERROR_HANDLING_SUMMARY.md`

---

**Agent 2 Deliverable - Status: COMPLETE**

This design is ready for review and implementation. All specifications are production-ready and aligned with Agent 0's coordination baseline.

**Deliverable Files:**
1. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/TELLUS_ERROR_HANDLING_ARCHITECTURE.md`
2. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/TELLUS_ERROR_HANDLING_SUMMARY.md`
3. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/TELLUS_ERROR_HANDLING_DIAGRAMS.md`
4. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/TELLUS_ERROR_HANDLING_QUICK_REFERENCE.md`
5. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/AGENT_2_ERROR_HANDLING_DELIVERABLE.md` (this file)

---

**End of Deliverable**
