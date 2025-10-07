# Tellus Client Interface Design Document

**Project:** Snakemake Workflow Tellus Run Fingerprint
**Iteration:** 1 (Foundation & Architecture)
**Agent:** Agent 1 - API Research & Interface Design
**Status:** DESIGN PHASE - NOT IMPLEMENTATION
**Date:** 2025-10-07

---

## Executive Summary

This document defines the interface design for `TellusClient` and `TellusSimulationAPI` classes that will wrap the Tellus REST API for the fingerprinting workflow. These classes provide a thin, focused client layer (~200-250 lines total) specifically tailored for fingerprinting use cases.

**Key Design Decisions:**
- **HTTP Library:** `httpx` (matches Tellus server, async-ready)
- **Return Types:** Dict (not Pydantic - keep client simple, DTO conversion happens in workflow)
- **Field Mapping:** `experiment_id` (workflow) → `expid` (API) handled transparently
- **Configuration:** Support 3 key patterns from coordination report
- **Auto-discovery:** Port scanning 1968-2000 with health check validation

---

## 1. API Endpoint Research

### 1.1 Tellus API Endpoint Mapping

Based on analysis of `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py`:

| **Workflow Need** | **HTTP Method** | **Endpoint** | **Request Body** | **Response** |
|-------------------|-----------------|--------------|------------------|--------------|
| Find simulation by expid | GET | `/simulations/?search={expid}` | - | `SimulationListDto` |
| Get simulation details | GET | `/simulations/{simulation_id}` | - | `SimulationDto` |
| Create simulation | POST | `/simulations/` | `CreateSimulationDto` | `SimulationDto` (201) |
| Update simulation | PUT | `/simulations/{simulation_id}` | `UpdateSimulationDto` | `SimulationDto` |
| Get all attributes | GET | `/simulations/{sim_id}/attributes` | - | `AttributesResponse` |
| Get single attribute | GET | `/simulations/{sim_id}/attributes/{key}` | - | `AttributeResponse` |
| Set/add attribute | POST | `/simulations/{sim_id}/attributes` | `AttributeRequest` | `AttributeResponse` (201) |
| Update attribute | PUT | `/simulations/{sim_id}/attributes/{key}` | `AttributeRequest` | `AttributeResponse` |

### 1.2 Critical Field Mappings

**CRITICAL:** Tellus API uses `simulation_id` field, NOT `name` field.

From DTOs analysis (`/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py`):

```python
# CreateSimulationDto (line 90-100)
class CreateSimulationDto:
    simulation_id: str  # THIS is the expid!
    model_id: Optional[str] = None
    path: Optional[str] = None
    attrs: Dict[str, Any] = Field(default_factory=dict)
    namelists: Dict[str, Any] = Field(default_factory=dict)
    snakemakes: Dict[str, Any] = Field(default_factory=dict)

# SimulationDto (line 113-159)
class SimulationDto:
    simulation_id: str  # User-provided ID (e.g., "PI_2284_r1")
    uid: str            # System-generated UUID
    attributes: Dict[str, Any]
    locations: Dict[str, Dict[str, Any]]
    namelists: Dict[str, Any]
    workflows: Dict[str, Any]
```

**Mapping Strategy:**
- Workflow calls: `client.find_simulation_by_expid("PI_2284_r1")`
- Client translates to: `GET /simulations/?search=PI_2284_r1`
- Client extracts first match where `simulation_id == "PI_2284_r1"`

### 1.3 Pagination Behavior

```python
# SimulationListDto (line 163-170)
class SimulationListDto:
    simulations: List[SimulationDto]
    pagination: PaginationInfo
    filters_applied: FilterOptions

# PaginationInfo (line 65-74)
class PaginationInfo:
    page: int = 1
    page_size: int = 50
    total_count: Optional[int] = None
    has_next: bool = False
    has_previous: bool = False
```

**Default pagination:** 50 items per page. For `find_simulation_by_expid`, we only need page 1.

---

## 2. TellusClient Class Design

### 2.1 Class Structure

```python
class TellusClient:
    """
    Low-level HTTP client for Tellus REST API.

    Responsibilities:
    - HTTP connection management (httpx)
    - Request/response handling
    - Error translation to custom exceptions
    - Auto-discovery of API server
    - Context manager support

    Does NOT:
    - Parse/validate DTOs (workflow handles that)
    - Implement business logic
    - Cache responses
    """
```

### 2.2 Constructor Signature

```python
def __init__(
    self,
    base_url: Optional[str] = None,
    timeout: float = 30.0,
    retries: int = 3,
    retry_delay: float = 1.0,
    verify_ssl: bool = True,
    auto_discover: bool = True,
    discovery_port_range: tuple[int, int] = (1968, 2000)
) -> None:
    """
    Initialize Tellus REST API client.

    Args:
        base_url: Full API base URL (e.g., "http://localhost:1968/api/v0a3").
                  If None, tries configuration sources in order:
                  1. TELLUS_API_URL environment variable
                  2. tellus.api_url from config
                  3. tellus.server_url from config
                  4. Auto-discovery if auto_discover=True
                  5. Default: "http://localhost:1968/api/v0a3"
        timeout: Request timeout in seconds
        retries: Number of retry attempts for failed requests
        retry_delay: Delay between retries in seconds
        verify_ssl: Whether to verify SSL certificates
        auto_discover: Attempt to auto-discover API server on localhost
        discovery_port_range: Port range for auto-discovery (start, end)

    Raises:
        TellusConnectionError: If base_url is unreachable
    """
```

**Configuration Resolution Logic:**

```python
def _resolve_base_url(self, base_url: Optional[str], config: Dict) -> str:
    """
    Resolve API base URL from multiple sources.

    Priority order:
    1. Explicit base_url parameter (if provided)
    2. Environment variable TELLUS_API_URL
    3. config['tellus']['api_url']
    4. config['tellus']['server_url'] + '/api/v0a3'
    5. config['tellus_api_url']
    6. Auto-discovery (if enabled)
    7. Default: 'http://localhost:1968/api/v0a3'

    Returns:
        Resolved base URL (always ends with trailing slash)
    """
```

### 2.3 Core Methods

#### 2.3.1 HTTP Request Wrapper

```python
def _request(
    self,
    method: str,
    endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    json: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Execute HTTP request with retry logic and error handling.

    Args:
        method: HTTP method (GET, POST, PUT, DELETE)
        endpoint: API endpoint path (relative to base_url)
        params: Query parameters
        json: JSON request body
        headers: Additional HTTP headers

    Returns:
        Parsed JSON response as dict

    Raises:
        TellusConnectionError: Network/connection errors
        TellusAPIError: HTTP 4xx/5xx errors
        TellusTimeoutError: Request timeout

    Implementation notes:
    - Uses exponential backoff for retries
    - Logs all requests at DEBUG level
    - Validates response status codes
    - Extracts error details from response body
    """
```

#### 2.3.2 Auto-Discovery

```python
def discover_api_server(
    self,
    port_range: tuple[int, int] = (1968, 2000),
    timeout: float = 1.0
) -> Optional[str]:
    """
    Auto-discover running Tellus API server on localhost.

    Args:
        port_range: Tuple of (start_port, end_port) to scan
        timeout: Connection timeout per port

    Returns:
        Full API base URL if found, None otherwise

    Algorithm:
    1. Iterate through port range
    2. For each port, try: GET http://localhost:{port}/api/v0a3/health
    3. Return first successful health check
    4. Return None if no server found

    Based on: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/cli/rest_client.py:82-104
    """
```

#### 2.3.3 Context Manager Support

```python
def __enter__(self) -> "TellusClient":
    """Enter context manager."""
    return self

def __exit__(self, exc_type, exc_val, exc_tb) -> None:
    """Exit context manager and close HTTP client."""
    self.close()

def close(self) -> None:
    """Close httpx client and release resources."""
    if self.client:
        self.client.close()
```

---

## 3. TellusSimulationAPI Class Design

### 3.1 Class Structure

```python
class TellusSimulationAPI:
    """
    High-level API for simulation operations.

    Wraps TellusClient to provide domain-specific operations for
    the fingerprinting workflow. Handles expid↔simulation_id mapping.

    All methods return Dict (NOT Pydantic DTOs - keep it simple).
    Workflow scripts can convert to DTOs if needed.
    """
```

### 3.2 Constructor

```python
def __init__(self, client: TellusClient) -> None:
    """
    Initialize simulation API wrapper.

    Args:
        client: TellusClient instance to use for HTTP requests

    Example:
        client = TellusClient()
        api = TellusSimulationAPI(client)
    """
```

### 3.3 Required Methods

#### 3.3.1 Find Simulation by Expid

```python
def find_simulation_by_expid(self, expid: str) -> Optional[Dict[str, Any]]:
    """
    Find simulation by experiment ID (expid).

    Args:
        expid: Experiment identifier (e.g., "PI_2284_r1")

    Returns:
        Simulation dict if found, None otherwise
        Dict structure matches SimulationDto:
        {
            "simulation_id": "PI_2284_r1",
            "uid": "abc-123-def",
            "attributes": {...},
            "locations": {...},
            "namelists": {...},
            "workflows": {...}
        }

    Implementation:
        GET /simulations/?search={expid}&page=1&page_size=50
        Extract first match where simulation_id == expid

    Notes:
        - Search is text-based, may return partial matches
        - Always validates simulation_id exactly matches expid
        - Returns None if no exact match found
    """
```

#### 3.3.2 Create Simulation

```python
def create_simulation(self, expid: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create new simulation entry.

    Args:
        expid: Experiment identifier (becomes simulation_id)
        metadata: Simulation metadata
            Expected keys:
            - model_id: Optional[str]
            - path: Optional[str]
            - attrs: Dict[str, Any] (custom attributes)
            - namelists: Dict[str, Any]
            - snakemakes/workflows: Dict[str, Any]

    Returns:
        Created simulation dict (includes generated uid)

    Raises:
        TellusAPIError: If simulation with expid already exists (HTTP 400)
        TellusValidationError: If metadata validation fails (HTTP 422)

    Implementation:
        POST /simulations/
        Body: {
            "simulation_id": expid,
            **metadata
        }

    Example:
        api.create_simulation(
            expid="PI_2284_r1",
            metadata={
                "model_id": "fesom-2.5",
                "attrs": {"realm": "ocean", "resolution": "CORE2"},
                "path": "/work/ab0246/a270077/PI_2284_r1"
            }
        )
    """
```

#### 3.3.3 Find or Create Simulation

```python
def find_or_create_simulation(
    self,
    expid: str,
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Find existing simulation or create if not found (idempotent).

    Args:
        expid: Experiment identifier
        metadata: Metadata to use if creating (ignored if exists)

    Returns:
        Simulation dict (existing or newly created)

    Implementation:
        1. Call find_simulation_by_expid(expid)
        2. If found, return existing
        3. If not found, call create_simulation(expid, metadata)

    Notes:
        - This is the primary method for workflow integration
        - Idempotent: safe to call multiple times
        - Does NOT update existing simulations
    """
```

#### 3.3.4 Update Simulation

```python
def update_simulation(
    self,
    sim_id: str,
    data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Update existing simulation metadata.

    Args:
        sim_id: Simulation ID (expid or uid)
        data: Fields to update (partial update supported)
            Allowed keys:
            - model_id: Optional[str]
            - path: Optional[str]
            - attrs: Dict[str, Any]
            - namelists: Dict[str, Any]
            - snakemakes/workflows: Dict[str, Any]

    Returns:
        Updated simulation dict

    Raises:
        TellusNotFoundError: If simulation doesn't exist (HTTP 404)

    Implementation:
        PUT /simulations/{sim_id}
        Body: data (only provided fields are updated)

    Notes:
        - Partial updates: only provided fields are changed
        - attrs/namelists/workflows are REPLACED, not merged
        - Use add_attribute() for granular attribute updates
    """
```

#### 3.3.5 Add/Update Attribute

```python
def add_attribute(
    self,
    sim_id: str,
    key: str,
    value: Any
) -> None:
    """
    Add or update a single simulation attribute.

    Args:
        sim_id: Simulation ID (expid or uid)
        key: Attribute key
        value: Attribute value (will be converted to string)

    Raises:
        TellusNotFoundError: If simulation doesn't exist

    Implementation:
        POST /simulations/{sim_id}/attributes
        Body: {"key": key, "value": str(value)}

    Notes:
        - Overwrites if key already exists
        - Value is always stored as string
        - More efficient than update_simulation() for single attrs

    Example:
        api.add_attribute("PI_2284_r1", "fingerprint_status", "completed")
        api.add_attribute("PI_2284_r1", "last_poll_time", "2025-10-07T12:00:00Z")
    """
```

#### 3.3.6 Get Attributes

```python
def get_simulation_attributes(self, sim_id: str) -> Dict[str, Any]:
    """
    Get all attributes for a simulation.

    Args:
        sim_id: Simulation ID (expid or uid)

    Returns:
        Dict of attribute key-value pairs

    Raises:
        TellusNotFoundError: If simulation doesn't exist

    Implementation:
        GET /simulations/{sim_id}/attributes
        Extract 'attributes' field from response

    Example:
        attrs = api.get_simulation_attributes("PI_2284_r1")
        # Returns: {
        #     "fingerprint_status": "completed",
        #     "last_poll_time": "2025-10-07T12:00:00Z",
        #     "output_file_count": "42"
        # }
    """
```

---

## 4. Error Handling Design

### 4.1 Exception Hierarchy

Based on coordination report requirements:

```python
class TellusClientError(Exception):
    """Base exception for all Tellus client errors."""
    pass

class TellusConnectionError(TellusClientError):
    """Network/connection errors (cannot reach server)."""
    pass

class TellusTimeoutError(TellusClientError):
    """Request timeout errors."""
    pass

class TellusAPIError(TellusClientError):
    """Base for HTTP 4xx/5xx errors."""

    def __init__(self, status_code: int, message: str, response_data: Optional[Dict] = None):
        self.status_code = status_code
        self.message = message
        self.response_data = response_data
        super().__init__(f"HTTP {status_code}: {message}")

class TellusNotFoundError(TellusAPIError):
    """HTTP 404 - Resource not found."""

    def __init__(self, message: str, response_data: Optional[Dict] = None):
        super().__init__(404, message, response_data)

class TellusValidationError(TellusAPIError):
    """HTTP 422 - Request validation failed."""

    def __init__(self, message: str, response_data: Optional[Dict] = None):
        super().__init__(422, message, response_data)

class TellusConflictError(TellusAPIError):
    """HTTP 400/409 - Resource already exists or conflict."""

    def __init__(self, status_code: int, message: str, response_data: Optional[Dict] = None):
        super().__init__(status_code, message, response_data)
```

### 4.2 Error Mapping

| **HTTP Status** | **Exception** | **Workflow Action** |
|-----------------|---------------|---------------------|
| Connection refused | `TellusConnectionError` | Retry or fail with clear message |
| Timeout | `TellusTimeoutError` | Retry with backoff |
| 400 (already exists) | `TellusConflictError` | Use find_or_create instead |
| 404 (not found) | `TellusNotFoundError` | Create simulation first |
| 422 (validation) | `TellusValidationError` | Fix metadata and retry |
| 500 (server error) | `TellusAPIError` | Log and retry |

### 4.3 Integration Points for Agent 2

**Agent 2 (Error Handling) needs to implement:**
1. Retry logic with exponential backoff in `_request()`
2. Error detail extraction from FastAPI responses
3. Logging integration (structured logs)
4. Circuit breaker pattern (optional, if API unreliable)

---

## 5. Configuration Design

### 5.1 Configuration Sources

Support 3 key patterns from coordination report:

```yaml
# Pattern 1: Nested structure (preferred)
tellus:
  api_url: "http://localhost:1968/api/v0a3"
  auto_register: true
  timeout: 30.0

# Pattern 2: Alternative nested structure
tellus:
  server_url: "http://localhost:1968"
  api_version: "v0a3"

# Pattern 3: Flat structure (legacy)
tellus_api_url: "http://localhost:1968/api/v0a3"
```

### 5.2 Configuration Parameters

**Agent 3 (Configuration) needs to implement:**

| **Parameter** | **Type** | **Default** | **Description** |
|---------------|----------|-------------|-----------------|
| `tellus.api_url` | str | Auto-discover | Full API base URL |
| `tellus.server_url` | str | `http://localhost:1968` | Server base (if api_url not set) |
| `tellus.api_version` | str | `v0a3` | API version path segment |
| `tellus.timeout` | float | 30.0 | Request timeout (seconds) |
| `tellus.retries` | int | 3 | Max retry attempts |
| `tellus.retry_delay` | float | 1.0 | Initial retry delay |
| `tellus.verify_ssl` | bool | true | Verify SSL certificates |
| `tellus.auto_discover` | bool | true | Auto-discover API server |
| `tellus.auto_register` | bool | false | Auto-register simulations |

---

## 6. Type Hints and Return Types

### 6.1 Return Type Convention

**Decision: Return Dict, NOT Pydantic DTOs**

**Rationale:**
1. **Simplicity:** Client stays thin (~200 lines)
2. **Flexibility:** Workflow can parse/validate as needed
3. **No coupling:** Client doesn't depend on Tellus DTO classes
4. **Easier testing:** Mock responses are just dicts

**Example:**

```python
# Client returns Dict
sim_dict = api.find_simulation_by_expid("PI_2284_r1")

# Workflow can convert to DTO if needed
from tellus.application.dtos import SimulationDto
sim_dto = SimulationDto(**sim_dict)

# Or use directly as dict
print(f"Found simulation: {sim_dict['simulation_id']}")
```

### 6.2 Type Annotations

```python
from typing import Dict, Any, Optional, List

# Method signatures use explicit types
def find_simulation_by_expid(self, expid: str) -> Optional[Dict[str, Any]]:
    ...

def create_simulation(self, expid: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    ...

def get_simulation_attributes(self, sim_id: str) -> Dict[str, Any]:
    ...
```

---

## 7. Usage Examples

### 7.1 Basic Workflow Integration

```python
from tellus_client import TellusClient, TellusSimulationAPI

# Initialize client with auto-discovery
with TellusClient() as client:
    api = TellusSimulationAPI(client)

    # Find or create simulation
    sim = api.find_or_create_simulation(
        expid="PI_2284_r1",
        metadata={
            "model_id": "fesom-2.5",
            "attrs": {
                "realm": "ocean",
                "resolution": "CORE2",
                "experiment_type": "piControl"
            },
            "path": "/work/ab0246/a270077/PI_2284_r1"
        }
    )

    print(f"Simulation UID: {sim['uid']}")

    # Update fingerprinting status
    api.add_attribute(
        sim_id=sim['simulation_id'],
        key="fingerprint_status",
        value="in_progress"
    )

    # Later: mark as completed
    api.add_attribute(
        sim_id=sim['simulation_id'],
        key="fingerprint_status",
        value="completed"
    )
    api.add_attribute(
        sim_id=sim['simulation_id'],
        key="last_poll_time",
        value="2025-10-07T12:00:00Z"
    )
```

### 7.2 Error Handling

```python
from tellus_client import (
    TellusClient, TellusSimulationAPI,
    TellusConnectionError, TellusNotFoundError
)

try:
    with TellusClient() as client:
        api = TellusSimulationAPI(client)

        # Try to get existing simulation
        sim = api.find_simulation_by_expid("PI_2284_r1")

        if sim is None:
            # Create if not found
            sim = api.create_simulation(
                expid="PI_2284_r1",
                metadata={...}
            )

except TellusConnectionError:
    print("ERROR: Cannot connect to Tellus API server")
    print("Make sure the server is running: pixi run api")
    sys.exit(1)

except TellusNotFoundError as e:
    print(f"ERROR: Resource not found: {e}")
    sys.exit(1)
```

### 7.3 Configuration Override

```python
# Explicit URL (no auto-discovery)
client = TellusClient(
    base_url="http://remote-server:8000/api/v0a3",
    timeout=60.0,
    verify_ssl=False  # For testing only!
)

# Or from config dict
config = {
    'tellus': {
        'api_url': 'http://remote-server:8000/api/v0a3',
        'timeout': 60.0
    }
}

client = TellusClient(
    base_url=config['tellus']['api_url'],
    timeout=config['tellus']['timeout']
)
```

---

## 8. Design Rationale

### 8.1 Why httpx over requests?

1. **Consistency:** Tellus server uses httpx
2. **Async-ready:** Future migration path if needed
3. **Modern:** Better timeout handling, HTTP/2 support
4. **Similar API:** Drop-in replacement for requests

### 8.2 Why Dict return types?

1. **Thin client:** Keeps implementation simple
2. **No DTO coupling:** Client doesn't import Tellus DTOs
3. **Flexibility:** Workflow decides how to parse
4. **Easier mocking:** Tests use plain dicts

### 8.3 Why auto-discovery?

1. **Developer UX:** Works out-of-box on localhost
2. **CI/CD friendly:** Handles dynamic port assignment
3. **Fallback:** Only used if no explicit config
4. **Fast:** 1-second timeout per port

### 8.4 Why separate Client and API classes?

1. **Separation of concerns:**
   - `TellusClient`: HTTP transport
   - `TellusSimulationAPI`: Business operations
2. **Testability:** Can mock Client for API tests
3. **Reusability:** Client can wrap other Tellus APIs (locations, workflows)

---

## 9. Endpoint Mapping Summary

| **Method** | **Endpoint** | **HTTP Method** | **Notes** |
|------------|--------------|-----------------|-----------|
| `find_simulation_by_expid()` | `/simulations/?search={expid}` | GET | Filters by simulation_id |
| `create_simulation()` | `/simulations/` | POST | Returns 201 on success |
| `update_simulation()` | `/simulations/{sim_id}` | PUT | Partial update supported |
| `add_attribute()` | `/simulations/{sim_id}/attributes` | POST | Idempotent |
| `get_simulation_attributes()` | `/simulations/{sim_id}/attributes` | GET | Returns all attrs |

---

## 10. Notes for Other Agents

### 10.1 For Agent 2 (Error Handling)

**Integration points:**
1. `TellusClient._request()` - Add retry logic here
2. Exception classes - Implement hierarchy defined in Section 4.1
3. HTTP status mapping - Use table in Section 4.2
4. Logging - Add structured logging to all errors

**Requirements:**
- Exponential backoff: `retry_delay * (2 ** attempt)`
- Max retries: From constructor parameter
- Log all retry attempts at DEBUG level
- Extract error details from FastAPI responses (check `detail` field)

### 10.2 For Agent 3 (Configuration)

**Required config parameters:** See Section 5.2

**Priority resolution order:**
1. Constructor parameters (highest)
2. Environment variables (`TELLUS_API_URL`)
3. Config file (`tellus.api_url`)
4. Auto-discovery
5. Defaults (lowest)

**Validation:**
- `timeout`: Must be > 0
- `retries`: Must be >= 0
- `api_url`: Must be valid URL if provided

### 10.3 For Agent 4 (Testing)

**Test cases needed:**
1. Auto-discovery success/failure
2. Configuration priority order
3. Each API method (happy path)
4. Error handling for each exception type
5. Context manager cleanup
6. Retry logic (with mock delays)
7. expid → simulation_id mapping

**Mock patterns:**
```python
# Mock httpx client
mock_client = Mock(spec=httpx.Client)
mock_client.get.return_value = Mock(
    status_code=200,
    json=lambda: {"simulations": [...], "pagination": {...}}
)
```

---

## 11. Implementation Guidelines for Iteration 2

**When implementing (Iteration 2):**

1. **File structure:**
   ```
   workflow/scripts/tellus_client/
   ├── __init__.py
   ├── client.py          # TellusClient class
   ├── api.py             # TellusSimulationAPI class
   ├── exceptions.py      # Exception hierarchy
   └── config.py          # Configuration helpers
   ```

2. **Dependencies:**
   ```toml
   [dependencies]
   httpx = ">=0.25.0"
   pydantic = ">=2.0.0"  # For validation only, not DTOs
   ```

3. **Code size targets:**
   - `client.py`: ~120-150 lines
   - `api.py`: ~80-100 lines
   - `exceptions.py`: ~30 lines
   - `config.py`: ~40 lines
   - **Total: ~200-250 lines** (as specified in coordination report)

4. **Testing:**
   - Mock all HTTP calls
   - Test auto-discovery with fake servers
   - Test each exception type
   - Integration test against real Tellus API (optional)

---

## 12. Open Questions / Decisions Needed

### 12.1 For Coordination (Agent 0)

**Q1:** Should `find_or_create_simulation()` update metadata if simulation exists?
- **Current design:** No, returns existing as-is
- **Alternative:** Merge/update metadata on existing simulations

**Q2:** Should client support bulk operations (create multiple simulations)?
- **Current design:** No, single operations only
- **Rationale:** Workflow calls in loop if needed

**Q3:** Authentication/API keys support?
- **Current design:** None (localhost development)
- **Future:** Add `api_key` parameter when Tellus implements auth

### 12.2 For Implementation (Iteration 2)

**Q4:** Should we add caching to `find_simulation_by_expid()`?
- **Pro:** Reduces API calls in workflow loops
- **Con:** Adds complexity, stale data risk
- **Recommendation:** No caching in client, let workflow handle

**Q5:** Logging library preference?
- **Options:** stdlib `logging`, `loguru`, `structlog`
- **Recommendation:** stdlib `logging` (simplest, no dependencies)

---

## 13. Version History

| **Version** | **Date** | **Author** | **Changes** |
|-------------|----------|------------|-------------|
| 1.0 | 2025-10-07 | Agent 1 | Initial design document |

---

## 14. References

- **Tellus API Router:** `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py`
- **Tellus DTOs:** `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py`
- **Reference Client:** `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/cli/rest_client.py`
- **Integration Guide:** `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/guides/tellus_integration.md`
- **Coordination Report:** (Referenced in task briefing)

---

**Document Status:** COMPLETE - READY FOR REVIEW BY AGENT 0
**Next Step:** Agent 0 reviews design, provides feedback, approves for Iteration 2 implementation
