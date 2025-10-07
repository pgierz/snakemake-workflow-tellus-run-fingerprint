# Tellus Client Architecture Diagram

**Visual overview of the Tellus client design for fingerprinting workflow integration**

---

## High-Level Architecture

```
┌───────────────────────────────────────────────────────────────────────┐
│                    Snakemake Fingerprinting Workflow                  │
│                                                                       │
│  Rules: register_with_tellus, update_tellus_files                    │
│  Scripts: workflow/scripts/register_with_tellus.py                   │
│           workflow/scripts/update_tellus_files.py                    │
└────────────────────────────┬──────────────────────────────────────────┘
                             │ imports
                             ▼
┌───────────────────────────────────────────────────────────────────────┐
│                    Tellus Client Library                              │
│                    workflow/scripts/tellus_client/                    │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │         TellusSimulationAPI (High-Level)                    │    │
│  │                                                             │    │
│  │  • find_simulation_by_expid(expid) -> Optional[Dict]       │    │
│  │  • create_simulation(expid, metadata) -> Dict              │    │
│  │  • find_or_create_simulation(expid, metadata) -> Dict      │    │
│  │  • update_simulation(sim_id, data) -> Dict                 │    │
│  │  • add_attribute(sim_id, key, value) -> None               │    │
│  │  • get_simulation_attributes(sim_id) -> Dict               │    │
│  │                                                             │    │
│  │  Responsibilities:                                          │    │
│  │  - Domain operations (simulations, attributes)              │    │
│  │  - expid ↔ simulation_id mapping                           │    │
│  │  - Business logic                                           │    │
│  └──────────────────────┬──────────────────────────────────────┘    │
│                         │ uses                                       │
│                         ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │         TellusClient (Low-Level HTTP)                       │    │
│  │                                                             │    │
│  │  • __init__(base_url, timeout, retries, ...)               │    │
│  │  • _resolve_base_url(base_url, config) -> str              │    │
│  │  • discover_api_server(port_range) -> Optional[str]        │    │
│  │  • _request(method, endpoint, params, json) -> Dict        │    │
│  │  • close()                                                  │    │
│  │  • __enter__() / __exit__()                                │    │
│  │                                                             │    │
│  │  Responsibilities:                                          │    │
│  │  - HTTP connection management                               │    │
│  │  - Request/response handling                                │    │
│  │  - Auto-discovery (port 1968-2000)                         │    │
│  │  - Retry logic with exponential backoff                    │    │
│  │  - Error translation                                        │    │
│  └──────────────────────┬──────────────────────────────────────┘    │
│                         │ uses                                       │
│                         ▼                                            │
│                    httpx.Client                                      │
│                                                                       │
└────────────────────────────┬──────────────────────────────────────────┘
                             │ HTTP/REST
                             ▼
┌───────────────────────────────────────────────────────────────────────┐
│                    Tellus REST API Server                             │
│                    (FastAPI + Pydantic)                               │
│                                                                       │
│  Endpoints:                                                           │
│  • GET    /simulations/?search={expid}                               │
│  • POST   /simulations/                                              │
│  • GET    /simulations/{simulation_id}                               │
│  • PUT    /simulations/{simulation_id}                               │
│  • GET    /simulations/{simulation_id}/attributes                    │
│  • POST   /simulations/{simulation_id}/attributes                    │
│  • PUT    /simulations/{simulation_id}/attributes/{key}              │
│                                                                       │
│  Port: 1968 (default, auto-discovered)                               │
│  Version: /api/v0a3                                                  │
└───────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow: Find or Create Simulation

```
Workflow Script                TellusSimulationAPI           TellusClient              Tellus API
─────────────────────────────────────────────────────────────────────────────────────────────────

1. find_or_create_simulation()
   expid="PI_2284_r1"
   metadata={...}                 │
                                  │
                      ──────────> │ find_simulation_by_expid()
                                  │    expid="PI_2284_r1"
                                  │                          │
                                  │          ──────────────> │ _request(GET, "simulations/",
                                  │                          │          params={"search": "PI_2284_r1"})
                                  │                          │                          │
                                  │                          │          ──────────────> │ GET /simulations/?search=PI_2284_r1
                                  │                          │          <────────────── │ 200 OK
                                  │                          │                          │ {simulations: [...], pagination: {...}}
                                  │                          │
                                  │          <────────────── │ return {simulation_id: "PI_2284_r1", ...}
                                  │
                      <────────── │ return None (not found)
                                  │
2. (not found, create)            │
                      ──────────> │ create_simulation()
                                  │    expid="PI_2284_r1"
                                  │    metadata={...}
                                  │                          │
                                  │          ──────────────> │ _request(POST, "simulations/",
                                  │                          │          json={simulation_id: "PI_2284_r1", ...})
                                  │                          │                          │
                                  │                          │          ──────────────> │ POST /simulations/
                                  │                          │          <────────────── │ 201 Created
                                  │                          │                          │ {simulation_id: "PI_2284_r1", uid: "...", ...}
                                  │                          │
                                  │          <────────────── │ return {simulation_id: "PI_2284_r1", ...}
                                  │
                      <────────── │ return simulation_dict
                                  │
<─────────────────── return sim   │

3. add_attribute()
   sim_id="PI_2284_r1"
   key="fingerprint_status"
   value="completed"              │
                      ──────────> │ add_attribute()
                                  │                          │
                                  │          ──────────────> │ _request(POST, "simulations/PI_2284_r1/attributes",
                                  │                          │          json={key: "...", value: "..."})
                                  │                          │                          │
                                  │                          │          ──────────────> │ POST /simulations/PI_2284_r1/attributes
                                  │                          │          <────────────── │ 201 Created
                                  │                          │
                                  │          <────────────── │ return None
                                  │
                      <────────── │ return None
                                  │
<─────────────────── None         │
```

---

## Configuration Resolution Flow

```
┌────────────────────────────────────────────────────────────────────┐
│                     TellusClient.__init__()                        │
│                                                                    │
│  Input: base_url=None, config={...}                               │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 1: Explicit base_url parameter?                  │    │
│  │   if base_url is not None:                                │    │
│  │       use base_url ──────────────────────────────────┐    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No                                     │
│                           ▼                                        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 2: Environment variable TELLUS_API_URL?          │    │
│  │   if os.getenv('TELLUS_API_URL'):                         │    │
│  │       use env var ───────────────────────────────────┐    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No                                     │
│                           ▼                                        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 3: Config nested structure?                      │    │
│  │   if config['tellus']['api_url']:                         │    │
│  │       use config['tellus']['api_url'] ───────────────┐    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No                                     │
│                           ▼                                        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 4: Config server_url + version?                  │    │
│  │   if config['tellus']['server_url']:                      │    │
│  │       url = server_url + '/api/v0a3' ────────────────┐    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No                                     │
│                           ▼                                        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 5: Config flat structure?                        │    │
│  │   if config['tellus_api_url']:                            │    │
│  │       use config['tellus_api_url'] ──────────────────┐    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No                                     │
│                           ▼                                        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 6: Auto-discovery (if enabled)?                  │    │
│  │   if auto_discover:                                       │    │
│  │       url = discover_api_server() ───────────────────┐    │    │
│  │       if url: use discovered ─────────────────────┐  │    │    │
│  └──────────────────────────────────────────────────────────┘    │
│                           │ No/Failed         │          │        │
│                           ▼                   │          │        │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ Priority 7: Default                                       │    │
│  │   use "http://localhost:1968/api/v0a3" <──────┴──────┴───┤    │
│  └──────────────────────────────────────────────────────────┘    │
│                                                                    │
│  Output: self.base_url = resolved URL                             │
└────────────────────────────────────────────────────────────────────┘
```

---

## Auto-Discovery Algorithm

```
┌──────────────────────────────────────────────────────────────────────┐
│              discover_api_server(port_range=(1968, 2000))            │
│                                                                      │
│  for port in range(1968, 2001):                                     │
│                                                                      │
│      ┌────────────────────────────────────────────────────────┐    │
│      │ Try health check:                                       │    │
│      │   GET http://localhost:{port}/api/v0a3/health          │    │
│      │   timeout=1.0 second                                    │    │
│      └────────────────────────────────────────────────────────┘    │
│                   │                                                  │
│                   ├──> Success (status=200)?                        │
│                   │    YES: return "http://localhost:{port}/api/v0a3/"│
│                   │                                                  │
│                   └──> Failure (timeout/connection refused)?        │
│                        NO: continue to next port                     │
│                                                                      │
│  end for                                                             │
│                                                                      │
│  return None  # No server found in range                            │
│                                                                      │
│  Performance:                                                        │
│  - Scans ~32 ports (1968-2000)                                      │
│  - With 1s timeout: ~1-2 seconds total (stops on first success)     │
│  - Logs scanned ports at DEBUG level                                │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Error Handling Flow

```
Workflow                 TellusSimulationAPI    TellusClient           httpx              Tellus API
────────────────────────────────────────────────────────────────────────────────────────────────────

try:
  api.create_simulation()
                               │
                   ──────────> │ create()
                               │              │
                               │  ──────────> │ _request(POST, ...)
                               │              │              │
                               │              │  ──────────> │ client.post(...)
                               │              │              │              │
                               │              │              │  ──────────> │ POST /simulations/
                               │              │              │              │
Case 1: Already exists        │              │              │  <────────── │ 400 Bad Request
                               │              │              │              │ {detail: "Simulation ... already exists"}
                               │              │              │
                               │              │              X httpx.HTTPStatusError
                               │              │
                               │              X TellusConflictError(400, "Simulation ... already exists")
                               │
                               X (propagate)
                               │
except TellusConflictError:    │
  # Handle duplicate
  use find_or_create instead   │
                               │
───────────────────────────────────────────────────────────────────────────────────────────────────

Case 2: Not found             │              │              │  <────────── │ 404 Not Found
                               │              │              │              │ {detail: "Simulation ... not found"}
                               │              │              X
                               │              X TellusNotFoundError(404, "...")
                               X (propagate)

except TellusNotFoundError:
  # Create simulation first
───────────────────────────────────────────────────────────────────────────────────────────────────

Case 3: Connection refused    │              │              X httpx.ConnectError
                               │              │
                               │              │ Retry attempt 1 (delay: 1s)
                               │              │ Retry attempt 2 (delay: 2s)
                               │              │ Retry attempt 3 (delay: 4s)
                               │              │
                               │              X TellusConnectionError("Cannot reach server")
                               X (propagate)

except TellusConnectionError:
  print("API server not running")
  print("Start with: pixi run api")
```

---

## Exception Hierarchy

```
BaseException
    └── Exception
            └── TellusClientError ──────────────────┐
                    │                               │ Base for all client errors
                    │                               │
                    ├── TellusConnectionError ──────┤ Network errors
                    │       • Cannot reach server   │
                    │       • Connection refused    │
                    │       • DNS resolution failed │
                    │                               │
                    ├── TellusTimeoutError ─────────┤ Request timeouts
                    │       • Exceeded timeout      │
                    │       • Slow server           │
                    │                               │
                    └── TellusAPIError ─────────────┤ HTTP 4xx/5xx errors
                            │                       │ Attributes:
                            │                       │   - status_code: int
                            │                       │   - message: str
                            │                       │   - response_data: Optional[Dict]
                            │                       │
                            ├── TellusNotFoundError ┤ HTTP 404
                            │       • Simulation not found
                            │       • Attribute not found
                            │                       │
                            ├── TellusValidationError ┤ HTTP 422
                            │       • Invalid metadata
                            │       • Missing required fields
                            │       • Type errors
                            │                       │
                            └── TellusConflictError ┤ HTTP 400/409
                                    • Simulation already exists
                                    • State conflict

Usage:

try:
    with TellusClient() as client:
        api = TellusSimulationAPI(client)
        sim = api.create_simulation(...)
except TellusConflictError:
    # Handle duplicate
except TellusNotFoundError:
    # Handle missing resource
except TellusConnectionError:
    # Handle server down
except TellusClientError:
    # Catch-all for any client error
```

---

## File Structure

```
snakemake-workflow-tellus-run-fingerprint/
│
├── workflow/
│   ├── scripts/
│   │   ├── tellus_client/          # Client library (Iteration 2)
│   │   │   ├── __init__.py
│   │   │   ├── client.py           # TellusClient class (~120-150 lines)
│   │   │   ├── api.py              # TellusSimulationAPI class (~80-100 lines)
│   │   │   ├── exceptions.py       # Exception hierarchy (~30-40 lines)
│   │   │   └── config.py           # Config helpers (optional, ~30-40 lines)
│   │   │
│   │   ├── register_with_tellus.py   # Workflow script (uses client)
│   │   └── update_tellus_files.py    # Workflow script (uses client)
│   │
│   └── Snakefile                      # Workflow rules
│
├── config/
│   └── config.yaml                    # Configuration
│       tellus:
│         api_url: "http://localhost:1968/api/v0a3"
│         auto_register: true
│         timeout: 30.0
│
└── docs/
    └── design/                        # Design documents (Iteration 1)
        ├── tellus_client_interface_design.md      # Main design (this iteration)
        ├── tellus_client_api_reference.md         # API reference
        ├── tellus_client_architecture_diagram.md  # This file
        └── AGENT1_SUMMARY.md                      # Summary for Agent 0
```

---

## Integration Example: Workflow Script

```python
# workflow/scripts/register_with_tellus.py

from tellus_client import TellusClient, TellusSimulationAPI
from tellus_client import TellusConnectionError, TellusConflictError
import sys
from datetime import datetime

def register_simulation(expid: str, config: dict):
    """Register simulation with Tellus."""

    metadata = {
        "model_id": config.get("model"),
        "path": config.get("experiment_path"),
        "attrs": {
            "realm": "ocean",
            "resolution": config.get("resolution"),
            "experiment_type": config.get("experiment_type"),
            "fingerprint_status": "pending",
            "registered_at": datetime.now().isoformat()
        }
    }

    try:
        # Use context manager for automatic cleanup
        with TellusClient(config=config) as client:
            api = TellusSimulationAPI(client)

            # Idempotent: safe to call multiple times
            sim = api.find_or_create_simulation(expid, metadata)

            print(f"Registered simulation: {sim['uid']}")
            print(f"  Experiment ID: {sim['simulation_id']}")
            print(f"  Status: {sim['attributes'].get('fingerprint_status')}")

            # Update status
            api.add_attribute(expid, "fingerprint_status", "in_progress")

            return sim

    except TellusConnectionError:
        print("ERROR: Cannot connect to Tellus API server", file=sys.stderr)
        print("Make sure the server is running: pixi run api", file=sys.stderr)
        sys.exit(1)

    except Exception as e:
        print(f"ERROR: Failed to register simulation: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    # Snakemake provides: snakemake.config, snakemake.wildcards
    expid = snakemake.wildcards.experiment_id
    config = snakemake.config

    register_simulation(expid, config)
```

---

## Performance Characteristics

| **Operation** | **API Calls** | **Typical Latency** | **Notes** |
|---------------|---------------|---------------------|-----------|
| Auto-discovery | 1-32 | 1-2 seconds | Stops on first success |
| find_simulation_by_expid() | 1 | 50-100ms | Searches first page only |
| create_simulation() | 1 | 50-150ms | Includes validation |
| find_or_create_simulation() | 1-2 | 100-250ms | 2 calls if creating |
| update_simulation() | 1 | 50-100ms | Partial update |
| add_attribute() | 1 | 50-100ms | Single attribute |
| get_simulation_attributes() | 1 | 50-100ms | All attributes |

**Retry Performance:**
- Max retries: 3 (configurable)
- Exponential backoff: 1s, 2s, 4s
- Total retry time: ~7 seconds max

---

## Design Status

**Status:** COMPLETE - READY FOR AGENT 0 REVIEW
**Version:** 1.0
**Date:** 2025-10-07

**Next Phase:** Iteration 2 - Implementation by specialized agents
