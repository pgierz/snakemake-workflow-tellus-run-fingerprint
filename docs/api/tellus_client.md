# Tellus Client API

Complete API reference for the Tellus integration client.

## Module Overview

The `tellus_client` module provides a complete client library for interacting with the Tellus API. It handles configuration management, HTTP communication, error handling, and provides high-level convenience methods for common operations.

```{eval-rst}
.. automodule:: workflow.scripts.tellus_client
   :members:
   :undoc-members:
   :show-inheritance:
```

## Configuration Functions

### load_tellus_config

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.load_tellus_config
```

**Example:**

```python
from workflow.scripts.tellus_client import load_tellus_config

config = {
    "tellus": {
        "enabled": True,
        "server_url": "http://localhost:1968/api/v0a3"
    }
}

tellus_config = load_tellus_config(config)
print(tellus_config['server_url'])
```

### resolve_server_url

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.resolve_server_url
```

**Precedence Order:**
1. Environment variable `TELLUS_SERVER_URL` or `TELLUS_API_URL`
2. `config['tellus']['server_url']`
3. `config['tellus']['api_url']`
4. `config['tellus_api_url']` (legacy)
5. Default: `"http://localhost:1968/api/v0a3"`

### resolve_api_key

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.resolve_api_key
```

**Example:**

```python
from workflow.scripts.tellus_client import resolve_api_key
import os

os.environ['TELLUS_API_KEY'] = 'my-secret-key'

config = {"authentication": {"api_key_env_var": "TELLUS_API_KEY"}}
api_key = resolve_api_key(config)
```

### validate_tellus_config

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.validate_tellus_config
```

**Example:**

```python
errors = validate_tellus_config(tellus_config)
if errors:
    for error in errors:
        print(f"ERROR: {error}")
else:
    print("Configuration valid!")
```

## Exception Classes

### Base Exception

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusClientError
   :members:
   :show-inheritance:
```

### Connection Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusConnectionError
   :members:
   :show-inheritance:
```

**When raised:**
- Cannot connect to server
- Network errors
- Server is unreachable

### Authentication Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusAuthenticationError
   :members:
   :show-inheritance:
```

**When raised:**
- Invalid API key (HTTP 401)
- Missing authentication (HTTP 403)

### Timeout Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusTimeoutError
   :members:
   :show-inheritance:
```

**When raised:**
- Request exceeds configured timeout
- No response from server

### API Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusAPIError
   :members:
   :show-inheritance:
```

Base class for HTTP 4xx/5xx errors. Contains:
- `status_code` - HTTP status code
- `message` - Error message
- `response_data` - Full response JSON (if available)

### Not Found Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusNotFoundError
   :members:
   :show-inheritance:
```

**When raised:**
- Resource not found (HTTP 404)

### Validation Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusValidationError
   :members:
   :show-inheritance:
```

**When raised:**
- Invalid request data (HTTP 422)
- Schema validation failed

### Conflict Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusConflictError
   :members:
   :show-inheritance:
```

**When raised:**
- Resource already exists (HTTP 409)
- Constraint violation (HTTP 400)

### Upload Errors

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusUploadError
   :members:
   :show-inheritance:
```

**When raised:**
- Fingerprint upload failed
- Any error during upload process

## TellusClient Class

Low-level HTTP client for REST API communication.

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusClient
   :members:
   :undoc-members:
   :show-inheritance:
```

**Key Methods:**

### Constructor

```python
TellusClient(
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    timeout: float = 30.0,
    verify_ssl: bool = True,
    auto_discover: bool = False
)
```

**Parameters:**
- `base_url` - API base URL (e.g., "http://localhost:1968/api/v0a3")
- `api_key` - API key for authentication
- `timeout` - Request timeout in seconds
- `verify_ssl` - Whether to verify SSL certificates
- `auto_discover` - Attempt to auto-discover server

### discover_api_server

```python
def discover_api_server(
    start_port: int = 1968,
    end_port: int = 2000
) -> Optional[str]
```

Auto-discover running Tellus server on localhost.

**Returns:** API URL if found, None otherwise

**Example:**

```python
from workflow.scripts.tellus_client import TellusClient

client = TellusClient()
url = client.discover_api_server(start_port=1968, end_port=2000)
if url:
    print(f"Found server at: {url}")
```

### Context Manager Support

```python
with TellusClient(base_url="http://localhost:1968/api/v0a3") as client:
    # Use client
    pass
# Automatically closed
```

## TellusSimulationAPI Class

High-level API for simulation operations.

```{eval-rst}
.. autoclass:: workflow.scripts.tellus_client.TellusSimulationAPI
   :members:
   :undoc-members:
   :show-inheritance:
```

**Key Methods:**

### find_simulation_by_expid

```python
def find_simulation_by_expid(expid: str) -> Optional[Dict[str, Any]]
```

Find simulation by experiment ID.

**Parameters:**
- `expid` - Experiment identifier (e.g., "PI_2284_r1")

**Returns:** Simulation dict if found, None otherwise

**Example:**

```python
api = TellusSimulationAPI(client)
sim = api.find_simulation_by_expid("PI_2284_r1")
if sim:
    print(f"Found: {sim['uid']}")
```

### create_simulation

```python
def create_simulation(metadata: Dict[str, Any]) -> Dict[str, Any]
```

Create new simulation entry.

**Parameters:**
- `metadata` - Simulation metadata dict

**Required metadata keys:**
- `experiment_id` or `expid` - Experiment identifier

**Optional metadata keys:**
- `model_id` - Model version
- `path` - Base path
- `attrs` - Custom attributes
- `namelists` - Namelist data
- `workflows` - Workflow metadata

**Returns:** Created simulation dict with `uid`

**Raises:**
- `TellusConflictError` - Simulation already exists
- `TellusValidationError` - Invalid metadata

**Example:**

```python
sim = api.create_simulation({
    "experiment_id": "PI_2284_r1",
    "model_id": "fesom-2.5",
    "attrs": {"realm": "ocean"}
})
print(f"Created: {sim['uid']}")
```

### find_or_create_simulation

```python
def find_or_create_simulation(
    expid: str,
    metadata: Dict[str, Any]
) -> Dict[str, Any]
```

Find existing simulation or create if not found (idempotent).

**Parameters:**
- `expid` - Experiment identifier
- `metadata` - Metadata to use if creating

**Returns:** Simulation dict (existing or newly created)

**Example:**

```python
# Safe to call multiple times
sim = api.find_or_create_simulation(
    expid="PI_2284_r1",
    metadata={"model_id": "fesom-2.5"}
)
```

### update_simulation

```python
def update_simulation(
    simulation_id: str,
    data: Dict[str, Any]
) -> Dict[str, Any]
```

Update existing simulation metadata.

**Parameters:**
- `simulation_id` - Simulation ID (expid or uid)
- `data` - Fields to update (partial update)

**Returns:** Updated simulation dict

**Warning:** `attrs`, `namelists`, and `workflows` are REPLACED, not merged!

**Example:**

```python
sim = api.update_simulation(
    simulation_id="PI_2284_r1",
    data={"model_id": "fesom-2.6"}
)
```

### add_attribute

```python
def add_attribute(
    simulation_id: str,
    key: str,
    value: Any
) -> None
```

Add or update single simulation attribute.

**Parameters:**
- `simulation_id` - Simulation ID
- `key` - Attribute key
- `value` - Attribute value (converted to string)

**Example:**

```python
api.add_attribute("PI_2284_r1", "status", "completed")
api.add_attribute("PI_2284_r1", "file_count", 42)
```

### get_simulation_attributes

```python
def get_simulation_attributes(simulation_id: str) -> Dict[str, Any]
```

Get all attributes for a simulation.

**Parameters:**
- `simulation_id` - Simulation ID

**Returns:** Dict of attribute key-value pairs

**Example:**

```python
attrs = api.get_simulation_attributes("PI_2284_r1")
print(f"Status: {attrs['status']}")
print(f"Files: {attrs['file_count']}")
```

## Fingerprint Upload Functions

### prepare_fingerprint_for_upload

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.prepare_fingerprint_for_upload
```

**Example:**

```python
fingerprint = {
    "experiment_id": "PI_2284_r1",
    "workflow_config": {"model": "FESOM2"},
    "files": [...]
}

metadata = prepare_fingerprint_for_upload(fingerprint)
# Returns: {"experiment_id": "PI_2284_r1", "model_id": "FESOM2", "attrs": {...}}
```

### compress_fingerprint_if_needed

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.compress_fingerprint_if_needed
```

**Example:**

```python
import json

fp_json = json.dumps(large_fingerprint)
compressed = compress_fingerprint_if_needed(fp_json, threshold_bytes=1048576)

if compressed.startswith('gzip:'):
    print("Fingerprint was compressed")
```

### upload_fingerprint_to_tellus

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.upload_fingerprint_to_tellus
```

The upload process consists of seven sequential steps, each with a specific responsibility. The diagram below shows the complete workflow from metadata extraction to final verification. Steps 5-7 involve network communication and include automatic retry logic for resilience. Compression (step 4) is conditional based on fingerprint size. Any failure in steps 2, 5, 6, or 7 will raise a `TellusUploadError` after exhausting retry attempts.

```{mermaid}
flowchart LR
    Start([upload_fingerprint_to_tellus]) --> Step1

    Step1[Step 1: Prepare Metadata<br/>prepare_fingerprint_for_upload<br/>Extract expid, model_id, attrs]
    Step1 --> Step2

    Step2[Step 2: Find or Create Simulation<br/>find_or_create_simulation<br/>GET /simulations/?search=expid<br/>or POST /simulations/]
    Step2 --> Step3

    Step3[Step 3: Serialize Fingerprint<br/>json.dumps with indent=2<br/>Convert dict to JSON string]
    Step3 --> Step4

    Step4{Step 4: Check Size<br/>Fingerprint size<br/>> threshold?}
    Step4 -->|Yes, > 1MB| Compress[Compress Data<br/>gzip + base64 encode<br/>Prefix: 'gzip:']
    Step4 -->|No, <= 1MB| Step5
    Compress --> Step5

    Step5[Step 5: Upload Latest<br/>add_attribute<br/>'fingerprint_latest'<br/>POST /simulations/ID/attrs]
    Step5 --> Step6

    Step6[Step 6: Upload Snapshot<br/>add_attribute<br/>'fingerprint_YYYYMMDD_HHMMSS'<br/>POST /simulations/ID/attrs]
    Step6 --> Step7

    Step7[Step 7: Upload Metrics<br/>add_attribute per metric<br/>file_count, error_count, etc.<br/>POST /simulations/ID/attrs]
    Step7 --> Return

    Return([Return Upload Result<br/>status, size, compressed])

    Step2 -.->|Network error<br/>after retries| Fail1[Raise TellusUploadError]
    Step5 -.->|Network error<br/>after retries| Fail2[Raise TellusUploadError]
    Step6 -.->|Network error<br/>after retries| Fail3[Raise TellusUploadError]
    Step7 -.->|Network error<br/>after retries| Fail4[Raise TellusUploadError]

    Fail1 --> End([Upload Failed])
    Fail2 --> End
    Fail3 --> End
    Fail4 --> End

    style Step1 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Step2 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Step3 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Step4 fill:#fff3cd,stroke:#ffc107,stroke-width:3px
    style Compress fill:#d1ecf1,stroke:#0c5460,stroke-width:2px
    style Step5 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Step6 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Step7 fill:#e9ecef,stroke:#495057,stroke-width:2px
    style Return fill:#d4edda,stroke:#28a745,stroke-width:3px
    style Fail1 fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Fail2 fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Fail3 fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Fail4 fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style End fill:#f8d7da,stroke:#dc3545,stroke-width:3px
```

**Step-by-step breakdown:**

- **Steps 1-3** (metadata preparation): Pure data transformation with no network I/O. These steps are fast and deterministic.

- **Step 4** (conditional compression): Decision point based on size threshold (default 1MB). Compression typically achieves 70-90% size reduction for text-based fingerprints. The `gzip:` prefix signals the server to decompress before processing.

- **Steps 5-7** (network upload): Three separate POST requests to upload different representations of the fingerprint:
  - **Step 5**: Latest snapshot (overwrites previous) for current state
  - **Step 6**: Timestamped snapshot (append-only) for historical tracking
  - **Step 7**: Individual metrics (searchable) for filtering and aggregation

- **Error handling**: Steps 2, 5, 6, and 7 include automatic retry with exponential backoff (configurable via `connection.retry_attempts`). After exhausting retries, `TellusUploadError` is raised with detailed context for debugging.

**Performance considerations:** Steps 5-7 run sequentially to maintain data consistency. For large deployments, consider enabling compression to reduce network transfer time. Typical upload times: 100-500ms without compression, 50-200ms with compression (for 5MB fingerprint).

**Main orchestration function for uploading fingerprints.**

**Parameters:**
- `client` - TellusSimulationAPI instance
- `expid` - Experiment ID
- `fingerprint_data` - Complete fingerprint dict
- `compress` - Whether to compress (default: True)

**Returns:** Upload result dict with keys:
- `simulation_id` - Experiment ID
- `status` - Upload status ("uploaded")
- `fingerprint_size` - Original size (bytes)
- `compressed` - Whether compressed
- `metrics_uploaded` - Number of metrics uploaded

**Raises:**
- `TellusUploadError` - If upload fails

**Example:**

```python
from workflow.scripts.tellus_client import (
    create_client_from_config,
    upload_fingerprint_to_tellus,
    load_tellus_config
)

config = load_tellus_config(snakemake_config)
api = create_client_from_config(config)

result = upload_fingerprint_to_tellus(
    client=api,
    expid="PI_2284_r1",
    fingerprint_data=fingerprint,
    compress=True
)

print(f"Status: {result['status']}")
print(f"Size: {result['fingerprint_size']} bytes")
```

### create_client_from_config

```{eval-rst}
.. autofunction:: workflow.scripts.tellus_client.create_client_from_config
```

**Example:**

```python
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config
)

config = load_tellus_config(snakemake_config)
api = create_client_from_config(config)

# Now use api for operations
sim = api.find_simulation_by_expid("PI_2284_r1")
```

## Complete Example

```python
#!/usr/bin/env python3
"""Complete example of Tellus integration."""

import yaml
from workflow.scripts.tellus_client import (
    load_tellus_config,
    validate_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus,
    TellusUploadError
)

# Load configuration
with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

# Load and validate Tellus config
tellus_config = load_tellus_config(config)
errors = validate_tellus_config(tellus_config)

if errors:
    print("Configuration errors:")
    for error in errors:
        print(f"  - {error}")
    exit(1)

# Check if enabled
if not tellus_config['enabled']:
    print("Tellus integration is disabled")
    exit(0)

# Create client
api = create_client_from_config(tellus_config)

# Load fingerprint
with open('fingerprints/PI_2284_r1/fingerprint.yaml') as f:
    fingerprint = yaml.safe_load(f)

# Upload with error handling
try:
    result = upload_fingerprint_to_tellus(
        client=api,
        expid="PI_2284_r1",
        fingerprint_data=fingerprint,
        compress=True
    )

    print("Upload successful!")
    print(f"  Simulation ID: {result['simulation_id']}")
    print(f"  Status: {result['status']}")
    print(f"  Size: {result['fingerprint_size']} bytes")
    print(f"  Compressed: {result['compressed']}")
    print(f"  Metrics: {result['metrics_uploaded']}")

except TellusUploadError as e:
    print(f"Upload failed: {e}")
    exit(1)
```

## See Also

- [Tellus Usage Guide](../guides/tellus_usage.md) - Step-by-step usage instructions
- [Tellus Integration](../guides/tellus_integration.md) - Configuration and examples
- [Quick Start Guide](../guides/quick_start.md) - Getting started
