# Tellus Client API Reference

**Companion Document to:** tellus_client_interface_design.md
**Purpose:** Detailed method signatures, type hints, and class diagrams

---

## Class Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                       TellusClient                          │
├─────────────────────────────────────────────────────────────┤
│ - base_url: str                                             │
│ - timeout: float                                            │
│ - retries: int                                              │
│ - retry_delay: float                                        │
│ - verify_ssl: bool                                          │
│ - client: httpx.Client                                      │
├─────────────────────────────────────────────────────────────┤
│ + __init__(base_url, timeout, retries, ...)                │
│ + _resolve_base_url(base_url, config) -> str               │
│ + discover_api_server(port_range, timeout) -> Optional[str]│
│ + _request(method, endpoint, params, json) -> Dict         │
│ + close() -> None                                           │
│ + __enter__() -> TellusClient                               │
│ + __exit__(...) -> None                                     │
└─────────────────────────────────────────────────────────────┘
                            ▲
                            │ uses
                            │
┌─────────────────────────────────────────────────────────────┐
│                   TellusSimulationAPI                       │
├─────────────────────────────────────────────────────────────┤
│ - client: TellusClient                                      │
├─────────────────────────────────────────────────────────────┤
│ + __init__(client: TellusClient)                            │
│ + find_simulation_by_expid(expid) -> Optional[Dict]        │
│ + create_simulation(expid, metadata) -> Dict               │
│ + find_or_create_simulation(expid, metadata) -> Dict       │
│ + update_simulation(sim_id, data) -> Dict                  │
│ + add_attribute(sim_id, key, value) -> None                │
│ + get_simulation_attributes(sim_id) -> Dict                │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   Exception Hierarchy                       │
├─────────────────────────────────────────────────────────────┤
│                   TellusClientError                         │
│                          │                                  │
│         ┌────────────────┼────────────────┐                │
│         │                │                │                │
│  TellusConnectionError   │          TellusTimeoutError     │
│                          │                                 │
│                    TellusAPIError                           │
│                          │                                  │
│         ┌────────────────┼────────────────┐                │
│         │                │                │                │
│  TellusNotFoundError TellusValidationError TellusConflictError│
└─────────────────────────────────────────────────────────────┘
```

---

## TellusClient Complete API

### Constructor

```python
class TellusClient:
    """Low-level HTTP client for Tellus REST API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
        retries: int = 3,
        retry_delay: float = 1.0,
        verify_ssl: bool = True,
        auto_discover: bool = True,
        discovery_port_range: tuple[int, int] = (1968, 2000),
        config: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Initialize Tellus REST API client.

        Args:
            base_url: Full API base URL (e.g., "http://localhost:1968/api/v0a3").
                      If None, tries configuration sources in order.
            timeout: Request timeout in seconds (default: 30.0)
            retries: Number of retry attempts for failed requests (default: 3)
            retry_delay: Initial delay between retries in seconds (default: 1.0)
            verify_ssl: Whether to verify SSL certificates (default: True)
            auto_discover: Attempt to auto-discover API server on localhost (default: True)
            discovery_port_range: Port range for auto-discovery (default: (1968, 2000))
            config: Optional config dict (default: None)

        Raises:
            TellusConnectionError: If base_url is unreachable after retries
            ValueError: If configuration is invalid

        Example:
            # Auto-discover on localhost
            client = TellusClient()

            # Explicit URL
            client = TellusClient(base_url="http://remote:8000/api/v0a3")

            # From config
            client = TellusClient(config={'tellus': {'api_url': 'http://...'}})
        """
```

### Configuration Resolution

```python
    def _resolve_base_url(
        self,
        base_url: Optional[str],
        config: Optional[Dict[str, Any]]
    ) -> str:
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

        Args:
            base_url: Explicit URL (highest priority)
            config: Configuration dict

        Returns:
            Resolved base URL (always ends with trailing slash)

        Example:
            # Priority 1: Explicit
            url = self._resolve_base_url("http://custom:8000/api/v0a3", None)
            # Returns: "http://custom:8000/api/v0a3/"

            # Priority 2: Environment
            os.environ['TELLUS_API_URL'] = "http://env:8000/api/v0a3"
            url = self._resolve_base_url(None, {})
            # Returns: "http://env:8000/api/v0a3/"

            # Priority 3: Config nested
            url = self._resolve_base_url(None, {'tellus': {'api_url': 'http://...'}})

            # Priority 4: Config server_url
            url = self._resolve_base_url(None, {'tellus': {'server_url': 'http://...'}})
            # Returns: "http://.../api/v0a3/"

            # Priority 5: Config flat
            url = self._resolve_base_url(None, {'tellus_api_url': 'http://...'})

            # Priority 6: Auto-discovery
            url = self._resolve_base_url(None, {})
            # Scans ports 1968-2000, returns first healthy server

            # Priority 7: Default
            # If all else fails: "http://localhost:1968/api/v0a3/"
        """
```

### Auto-Discovery

```python
    def discover_api_server(
        self,
        port_range: tuple[int, int] = (1968, 2000),
        timeout: float = 1.0
    ) -> Optional[str]:
        """
        Auto-discover running Tellus API server on localhost.

        Scans localhost ports in the specified range, checking for
        a healthy Tellus API server by calling the health endpoint.

        Args:
            port_range: Tuple of (start_port, end_port) to scan (default: (1968, 2000))
            timeout: Connection timeout per port in seconds (default: 1.0)

        Returns:
            Full API base URL if found (e.g., "http://localhost:1968/api/v0a3/")
            None if no server found

        Algorithm:
            1. For each port in range(start_port, end_port + 1):
            2.   Try: GET http://localhost:{port}/api/v0a3/health
            3.   If status_code == 200, return full URL
            4. Return None if no healthy server found

        Performance:
            - With 1.0s timeout, scanning 32 ports takes ~1-2s
            - Stops on first successful health check
            - Logs scanned ports at DEBUG level

        Example:
            # Scan default range
            url = client.discover_api_server()
            if url:
                print(f"Found API at {url}")
            else:
                print("No API server found")

            # Scan custom range
            url = client.discover_api_server(port_range=(8000, 8100))

        Based on:
            /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/cli/rest_client.py:82-104
        """
```

### HTTP Request Wrapper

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

        This is the core HTTP method used by all API operations.
        Implements exponential backoff retry logic.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path (relative to base_url)
                     Examples: "simulations/", "simulations/PI_2284_r1/attributes"
            params: Query parameters dict (default: None)
            json: JSON request body dict (default: None)
            headers: Additional HTTP headers dict (default: None)

        Returns:
            Parsed JSON response as dict

        Raises:
            TellusConnectionError: Network/connection errors (cannot reach server)
            TellusTimeoutError: Request timeout (exceeds configured timeout)
            TellusNotFoundError: HTTP 404 (resource not found)
            TellusValidationError: HTTP 422 (request validation failed)
            TellusConflictError: HTTP 400/409 (resource exists or conflict)
            TellusAPIError: Other HTTP 4xx/5xx errors

        Implementation Details:
            - Uses exponential backoff for retries: delay * (2 ** attempt)
            - Max retries controlled by self.retries
            - Only retries on: connection errors, timeouts, 5xx server errors
            - Does NOT retry: 4xx client errors (except specific cases)
            - Logs all requests at DEBUG level
            - Logs retry attempts at INFO level
            - Extracts error details from FastAPI response.json()['detail']

        Example:
            # GET request
            response = client._request(
                method="GET",
                endpoint="simulations/",
                params={"search": "PI_2284_r1", "page": 1}
            )

            # POST request
            response = client._request(
                method="POST",
                endpoint="simulations/",
                json={"simulation_id": "PI_2284_r1", "model_id": "fesom-2.5"}
            )

            # PUT request
            response = client._request(
                method="PUT",
                endpoint="simulations/PI_2284_r1/attributes/status",
                json={"key": "status", "value": "completed"}
            )

        Retry Logic:
            attempt = 0
            while attempt < self.retries:
                try:
                    return self.client.request(...)
                except (httpx.ConnectError, httpx.TimeoutException):
                    attempt += 1
                    delay = self.retry_delay * (2 ** attempt)
                    sleep(delay)
                except httpx.HTTPStatusError as e:
                    if 500 <= e.response.status_code < 600:
                        # Retry server errors
                        attempt += 1
                        continue
                    else:
                        # Don't retry client errors
                        raise TellusAPIError(...)
        """
```

### Context Manager

```python
    def __enter__(self) -> "TellusClient":
        """
        Enter context manager.

        Returns:
            Self for use in 'with' statement

        Example:
            with TellusClient() as client:
                api = TellusSimulationAPI(client)
                sim = api.find_simulation_by_expid("PI_2284_r1")
            # client.close() called automatically
        """

    def __exit__(
        self,
        exc_type: Optional[type],
        exc_val: Optional[BaseException],
        exc_tb: Optional[Any]
    ) -> None:
        """
        Exit context manager and close HTTP client.

        Args:
            exc_type: Exception type (if exception occurred)
            exc_val: Exception value (if exception occurred)
            exc_tb: Exception traceback (if exception occurred)

        Note:
            Closes httpx client regardless of whether exception occurred
        """

    def close(self) -> None:
        """
        Close httpx client and release resources.

        Safe to call multiple times (idempotent).
        Closes persistent HTTP connections and frees resources.

        Example:
            client = TellusClient()
            try:
                # ... use client ...
            finally:
                client.close()
        """
```

---

## TellusSimulationAPI Complete API

### Constructor

```python
class TellusSimulationAPI:
    """High-level API for simulation operations."""

    def __init__(self, client: TellusClient) -> None:
        """
        Initialize simulation API wrapper.

        Args:
            client: TellusClient instance to use for HTTP requests

        Example:
            with TellusClient() as client:
                api = TellusSimulationAPI(client)
                sim = api.find_simulation_by_expid("PI_2284_r1")
        """
```

### Find Simulation

```python
    def find_simulation_by_expid(self, expid: str) -> Optional[Dict[str, Any]]:
        """
        Find simulation by experiment ID (expid).

        Searches for simulation where simulation_id matches expid exactly.
        Uses Tellus search endpoint with text-based filtering.

        Args:
            expid: Experiment identifier (e.g., "PI_2284_r1")

        Returns:
            Simulation dict if found, None otherwise

            Dict structure (matches SimulationDto):
            {
                "simulation_id": "PI_2284_r1",
                "uid": "abc-123-def-456",
                "attributes": {
                    "realm": "ocean",
                    "resolution": "CORE2",
                    ...
                },
                "locations": {
                    "outdata": {
                        "path": "/work/.../outdata",
                        "kind": "filesystem",
                        ...
                    }
                },
                "namelists": {...},
                "workflows": {...}
            }

        Implementation:
            1. GET /simulations/?search={expid}&page=1&page_size=50
            2. Parse SimulationListDto from response
            3. Filter simulations where simulation_id == expid (exact match)
            4. Return first exact match or None

        Notes:
            - Search is text-based, may return partial matches
            - Always validates simulation_id exactly matches expid
            - Returns None if no exact match found (not exception)
            - Only searches first page (50 results)

        Example:
            api = TellusSimulationAPI(client)

            # Found
            sim = api.find_simulation_by_expid("PI_2284_r1")
            if sim:
                print(f"Found: {sim['uid']}")

            # Not found
            sim = api.find_simulation_by_expid("NONEXISTENT")
            if sim is None:
                print("Not found")
        """
```

### Create Simulation

```python
    def create_simulation(
        self,
        expid: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create new simulation entry.

        Args:
            expid: Experiment identifier (becomes simulation_id)
            metadata: Simulation metadata dict

                Expected keys (all optional except expid):
                {
                    "model_id": str,              # e.g., "fesom-2.5"
                    "path": str,                  # e.g., "/work/ab0246/a270077/PI_2284_r1"
                    "attrs": Dict[str, Any],      # Custom attributes
                    "namelists": Dict[str, Any],  # Namelist data
                    "snakemakes": Dict[str, Any], # Or "workflows"
                }

        Returns:
            Created simulation dict (includes generated uid)

            Example return:
            {
                "simulation_id": "PI_2284_r1",
                "uid": "generated-uuid-here",
                "attributes": {...},
                "locations": {},
                "namelists": {...},
                "workflows": {...}
            }

        Raises:
            TellusConflictError: If simulation with expid already exists (HTTP 400)
                Error message: "Simulation with ID 'PI_2284_r1' already exists"

            TellusValidationError: If metadata validation fails (HTTP 422)
                Common causes:
                - Invalid field types
                - Missing required fields
                - Invalid enum values

            TellusConnectionError: If API server is unreachable
            TellusTimeoutError: If request times out

        Implementation:
            POST /simulations/
            Headers: Content-Type: application/json
            Body:
            {
                "simulation_id": expid,
                "model_id": metadata.get("model_id"),
                "path": metadata.get("path"),
                "attrs": metadata.get("attrs", {}),
                "namelists": metadata.get("namelists", {}),
                "snakemakes": metadata.get("snakemakes", {})
            }

        Example:
            api = TellusSimulationAPI(client)

            # Minimal creation
            sim = api.create_simulation(
                expid="PI_2284_r1",
                metadata={}
            )

            # Full metadata
            sim = api.create_simulation(
                expid="PI_2284_r1",
                metadata={
                    "model_id": "fesom-2.5",
                    "path": "/work/ab0246/a270077/PI_2284_r1",
                    "attrs": {
                        "realm": "ocean",
                        "resolution": "CORE2",
                        "experiment_type": "piControl"
                    },
                    "namelists": {
                        "ice_in": {...},
                        "ocean_in": {...}
                    },
                    "workflows": {
                        "fingerprint": {
                            "status": "pending",
                            "last_run": None
                        }
                    }
                }
            )

            print(f"Created simulation: {sim['uid']}")

        Based on:
            - CreateSimulationDto: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py:90-100
            - POST /simulations/: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:124-167
        """
```

### Find or Create

```python
    def find_or_create_simulation(
        self,
        expid: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Find existing simulation or create if not found (idempotent).

        This is the primary method for workflow integration.
        Safe to call multiple times - always returns a simulation.

        Args:
            expid: Experiment identifier
            metadata: Metadata to use if creating (ignored if simulation exists)

        Returns:
            Simulation dict (existing or newly created)

        Raises:
            TellusValidationError: If creation fails due to invalid metadata
            TellusConnectionError: If API server is unreachable
            TellusTimeoutError: If request times out

        Implementation:
            1. Call find_simulation_by_expid(expid)
            2. If found, return existing simulation
            3. If not found, call create_simulation(expid, metadata)
            4. Return created simulation

        Notes:
            - Idempotent: safe to call multiple times
            - Does NOT update existing simulations
            - Metadata only used if creating new simulation
            - If simulation exists, metadata parameter is ignored

        Example:
            api = TellusSimulationAPI(client)

            metadata = {
                "model_id": "fesom-2.5",
                "attrs": {"realm": "ocean"}
            }

            # First call - creates simulation
            sim1 = api.find_or_create_simulation("PI_2284_r1", metadata)
            print(f"Created: {sim1['uid']}")

            # Second call - returns existing
            sim2 = api.find_or_create_simulation("PI_2284_r1", metadata)
            assert sim1['uid'] == sim2['uid']  # Same simulation

            # Third call with different metadata - still returns existing
            sim3 = api.find_or_create_simulation(
                "PI_2284_r1",
                {"model_id": "different"}  # Ignored!
            )
            assert sim3['uid'] == sim1['uid']

        Workflow Usage:
            # Snakemake rule
            with TellusClient() as client:
                api = TellusSimulationAPI(client)

                # Safe to call in every workflow run
                sim = api.find_or_create_simulation(
                    expid=config['experiment_id'],
                    metadata={
                        "model_id": config['model'],
                        "path": config['experiment_path'],
                        "attrs": {
                            "fingerprint_status": "in_progress"
                        }
                    }
                )

                # Use simulation UID for further operations
                api.add_attribute(sim['simulation_id'], "last_run", str(datetime.now()))
        """
```

### Update Simulation

```python
    def update_simulation(
        self,
        sim_id: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update existing simulation metadata.

        Supports partial updates - only provided fields are changed.
        Use this for updating large metadata sections (attrs, namelists, workflows).
        For single attribute updates, use add_attribute() instead.

        Args:
            sim_id: Simulation ID (expid or uid)
                   Can be either:
                   - simulation_id: "PI_2284_r1"
                   - uid: "abc-123-def-456"

            data: Fields to update (partial update supported)
                  Allowed keys:
                  {
                      "model_id": str,
                      "path": str,
                      "attrs": Dict[str, Any],
                      "namelists": Dict[str, Any],
                      "snakemakes": Dict[str, Any],  # or "workflows"
                  }

        Returns:
            Updated simulation dict

        Raises:
            TellusNotFoundError: If simulation doesn't exist (HTTP 404)
            TellusValidationError: If update data is invalid (HTTP 422)
            TellusConnectionError: If API server is unreachable
            TellusTimeoutError: If request times out

        Implementation:
            PUT /simulations/{sim_id}
            Headers: Content-Type: application/json
            Body: data (only provided fields)

        Notes:
            - Partial updates: only provided fields are changed
            - WARNING: attrs/namelists/workflows are REPLACED, not merged!
            - To merge attributes, use add_attribute() instead
            - Empty dicts are valid (clears that section)

        Example:
            api = TellusSimulationAPI(client)

            # Update single field
            sim = api.update_simulation(
                sim_id="PI_2284_r1",
                data={"model_id": "fesom-2.6"}
            )

            # Update multiple fields
            sim = api.update_simulation(
                sim_id="PI_2284_r1",
                data={
                    "model_id": "fesom-2.6",
                    "path": "/new/path/PI_2284_r1"
                }
            )

            # WARNING: This REPLACES all attrs!
            sim = api.update_simulation(
                sim_id="PI_2284_r1",
                data={
                    "attrs": {
                        "new_attr": "value"  # Old attrs are lost!
                    }
                }
            )

            # Better: Use add_attribute for granular updates
            api.add_attribute("PI_2284_r1", "new_attr", "value")  # Preserves existing attrs

        Based on:
            - UpdateSimulationDto: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py:102-111
            - PUT /simulations/{id}: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:206-245
        """
```

### Add/Update Attribute

```python
    def add_attribute(
        self,
        sim_id: str,
        key: str,
        value: Any
    ) -> None:
        """
        Add or update a single simulation attribute.

        More efficient than update_simulation() for single attribute changes.
        Preserves all other attributes (does not replace entire attrs dict).

        Args:
            sim_id: Simulation ID (expid or uid)
            key: Attribute key (e.g., "fingerprint_status")
            value: Attribute value (will be converted to string)
                   Can be any JSON-serializable type:
                   - str: stored as-is
                   - int/float: converted to str
                   - bool: converted to "true"/"false"
                   - datetime: convert to ISO format first
                   - dict/list: JSON-serialized

        Returns:
            None (operation is void)

        Raises:
            TellusNotFoundError: If simulation doesn't exist (HTTP 404)
            TellusValidationError: If key/value is invalid (HTTP 422)
                Common causes:
                - Empty key string
                - Invalid characters in key
            TellusConnectionError: If API server is unreachable
            TellusTimeoutError: If request times out

        Implementation:
            POST /simulations/{sim_id}/attributes
            Headers: Content-Type: application/json
            Body:
            {
                "key": key,
                "value": str(value)
            }

        Notes:
            - Overwrites if key already exists (idempotent)
            - Value is always stored as string in API
            - More efficient than update_simulation() for single attrs
            - Preserves all other attributes

        Example:
            api = TellusSimulationAPI(client)

            # String value
            api.add_attribute("PI_2284_r1", "fingerprint_status", "completed")

            # Integer value
            api.add_attribute("PI_2284_r1", "output_file_count", 42)
            # Stored as: "42"

            # Boolean value
            api.add_attribute("PI_2284_r1", "has_restart_files", True)
            # Stored as: "True"

            # Datetime value
            from datetime import datetime
            api.add_attribute("PI_2284_r1", "last_poll_time", datetime.now().isoformat())
            # Stored as: "2025-10-07T12:00:00.123456"

            # Dict value (JSON-serialize first)
            import json
            api.add_attribute("PI_2284_r1", "poll_stats", json.dumps({
                "total_files": 42,
                "new_files": 5
            }))

            # Overwrite existing
            api.add_attribute("PI_2284_r1", "fingerprint_status", "in_progress")
            api.add_attribute("PI_2284_r1", "fingerprint_status", "completed")  # Overwrites

        Workflow Usage:
            # Update status during workflow execution
            api.add_attribute(expid, "fingerprint_status", "polling")
            # ... poll files ...
            api.add_attribute(expid, "fingerprint_status", "analyzing")
            # ... analyze fingerprints ...
            api.add_attribute(expid, "fingerprint_status", "completed")

        Based on:
            - AttributeRequest: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:31-35
            - POST /simulations/{id}/attributes: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:426-472
        """
```

### Get Attributes

```python
    def get_simulation_attributes(self, sim_id: str) -> Dict[str, Any]:
        """
        Get all attributes for a simulation.

        Args:
            sim_id: Simulation ID (expid or uid)

        Returns:
            Dict of attribute key-value pairs

            Example:
            {
                "fingerprint_status": "completed",
                "last_poll_time": "2025-10-07T12:00:00Z",
                "output_file_count": "42",
                "has_restart_files": "True",
                "realm": "ocean",
                "resolution": "CORE2"
            }

        Raises:
            TellusNotFoundError: If simulation doesn't exist (HTTP 404)
            TellusConnectionError: If API server is unreachable
            TellusTimeoutError: If request times out

        Implementation:
            GET /simulations/{sim_id}/attributes
            Extract 'attributes' field from AttributesResponse

        Notes:
            - Returns empty dict {} if simulation has no attributes
            - All values are strings (convert back if needed)
            - Does not include namelists/workflows (use get_simulation for those)

        Example:
            api = TellusSimulationAPI(client)

            # Get all attributes
            attrs = api.get_simulation_attributes("PI_2284_r1")

            # Check specific attribute
            if attrs.get("fingerprint_status") == "completed":
                print("Fingerprinting completed")

            # Parse types
            file_count = int(attrs.get("output_file_count", "0"))
            has_restarts = attrs.get("has_restart_files") == "True"

            # Parse datetime
            from datetime import datetime
            last_poll = datetime.fromisoformat(attrs["last_poll_time"])

        Workflow Usage:
            # Check if fingerprinting already done
            attrs = api.get_simulation_attributes(expid)
            if attrs.get("fingerprint_status") == "completed":
                print("Skipping - already completed")
                return

            # Otherwise run fingerprinting
            run_fingerprint_workflow()

        Based on:
            - AttributesResponse: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:43-47
            - GET /simulations/{id}/attributes: /Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py:281-318
        """
```

---

## Exception Classes

### Base Exception

```python
class TellusClientError(Exception):
    """
    Base exception for all Tellus client errors.

    All client-specific exceptions inherit from this.
    Allows catching all client errors with single except block.

    Example:
        try:
            client = TellusClient()
            api = TellusSimulationAPI(client)
            sim = api.create_simulation(...)
        except TellusClientError as e:
            print(f"Tellus client error: {e}")
            # Handle all Tellus errors
        except Exception as e:
            print(f"Unexpected error: {e}")
            # Handle other errors
    """
```

### Connection Error

```python
class TellusConnectionError(TellusClientError):
    """
    Network/connection errors (cannot reach server).

    Raised when:
    - API server is not running
    - Network is down
    - DNS resolution fails
    - Connection refused
    - Connection timeout (different from request timeout)

    Example:
        try:
            client = TellusClient(base_url="http://unreachable:8000/api/v0a3")
        except TellusConnectionError:
            print("ERROR: Cannot connect to Tellus API")
            print("Make sure the server is running: pixi run api")
    """
```

### Timeout Error

```python
class TellusTimeoutError(TellusClientError):
    """
    Request timeout errors.

    Raised when:
    - Request takes longer than configured timeout
    - Server is slow to respond
    - Large data transfer exceeds timeout

    Example:
        try:
            client = TellusClient(timeout=5.0)  # 5 seconds
            # Slow operation
            api.create_simulation(expid, large_metadata)
        except TellusTimeoutError:
            print("Request timed out")
            # Retry with longer timeout
            client = TellusClient(timeout=60.0)
    """
```

### API Error

```python
class TellusAPIError(TellusClientError):
    """
    Base for HTTP 4xx/5xx errors.

    Attributes:
        status_code: int - HTTP status code
        message: str - Error message
        response_data: Optional[Dict] - Full response body (if JSON)

    Example:
        try:
            api.create_simulation(...)
        except TellusAPIError as e:
            print(f"HTTP {e.status_code}: {e.message}")
            if e.response_data:
                print(f"Details: {e.response_data}")
    """

    def __init__(
        self,
        status_code: int,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize API error.

        Args:
            status_code: HTTP status code
            message: Human-readable error message
            response_data: Full response JSON (if available)
        """
```

### Not Found Error

```python
class TellusNotFoundError(TellusAPIError):
    """
    HTTP 404 - Resource not found.

    Raised when:
    - Simulation doesn't exist
    - Attribute doesn't exist
    - Invalid simulation_id

    Always has status_code=404.

    Example:
        try:
            sim = api.update_simulation("NONEXISTENT", {...})
        except TellusNotFoundError:
            print("Simulation not found - create it first")
            sim = api.create_simulation("NONEXISTENT", {...})
    """

    def __init__(
        self,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """Initialize with status_code=404."""
```

### Validation Error

```python
class TellusValidationError(TellusAPIError):
    """
    HTTP 422 - Request validation failed.

    Raised when:
    - Required fields missing
    - Invalid field types
    - Invalid enum values
    - Pydantic validation fails

    Always has status_code=422.

    Example:
        try:
            sim = api.create_simulation(
                expid="",  # Invalid: empty string
                metadata={...}
            )
        except TellusValidationError as e:
            print(f"Validation error: {e.message}")
            # Fix the data and retry
    """

    def __init__(
        self,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """Initialize with status_code=422."""
```

### Conflict Error

```python
class TellusConflictError(TellusAPIError):
    """
    HTTP 400/409 - Resource already exists or conflict.

    Raised when:
    - Simulation with expid already exists
    - Attempting to create duplicate
    - State conflict (e.g., can't delete active simulation)

    status_code is either 400 or 409.

    Example:
        try:
            sim = api.create_simulation("PI_2284_r1", {...})
        except TellusConflictError:
            print("Simulation already exists")
            # Use find_or_create instead
            sim = api.find_or_create_simulation("PI_2284_r1", {...})
    """

    def __init__(
        self,
        status_code: int,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize conflict error.

        Args:
            status_code: 400 or 409
            message: Error message
            response_data: Full response JSON
        """
```

---

## Type Aliases

```python
from typing import Dict, Any, Optional, Tuple

# Type aliases for clarity
SimulationDict = Dict[str, Any]
AttributesDict = Dict[str, Any]
MetadataDict = Dict[str, Any]
PortRange = Tuple[int, int]
```

---

## Constants

```python
# Default configuration values
DEFAULT_BASE_URL = "http://localhost:1968/api/v0a3"
DEFAULT_TIMEOUT = 30.0
DEFAULT_RETRIES = 3
DEFAULT_RETRY_DELAY = 1.0
DEFAULT_PORT_RANGE = (1968, 2000)
DEFAULT_API_VERSION = "v0a3"

# HTTP status codes
HTTP_OK = 200
HTTP_CREATED = 201
HTTP_NO_CONTENT = 204
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNPROCESSABLE = 422
HTTP_SERVER_ERROR = 500

# Endpoints
ENDPOINT_SIMULATIONS = "simulations/"
ENDPOINT_SIMULATION = "simulations/{sim_id}"
ENDPOINT_ATTRIBUTES = "simulations/{sim_id}/attributes"
ENDPOINT_ATTRIBUTE = "simulations/{sim_id}/attributes/{key}"
ENDPOINT_HEALTH = "health"
```

---

## Import Examples

```python
# Full imports
from tellus_client import (
    TellusClient,
    TellusSimulationAPI,
    TellusClientError,
    TellusConnectionError,
    TellusTimeoutError,
    TellusAPIError,
    TellusNotFoundError,
    TellusValidationError,
    TellusConflictError
)

# Minimal imports
from tellus_client import TellusClient, TellusSimulationAPI

# With type hints
from tellus_client import TellusClient, TellusSimulationAPI
from typing import Dict, Any, Optional

def register_simulation(
    client: TellusClient,
    expid: str,
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    api = TellusSimulationAPI(client)
    return api.find_or_create_simulation(expid, metadata)
```

---

## Document Status

**Status:** COMPLETE - READY FOR IMPLEMENTATION (Iteration 2)
**Last Updated:** 2025-10-07
**Version:** 1.0
