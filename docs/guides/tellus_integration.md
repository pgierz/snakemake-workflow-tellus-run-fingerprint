# Tellus Integration

This guide explains how the fingerprinting workflow integrates with Tellus, a metadata tracking system for scientific simulations.

## Overview

The workflow provides complete integration with Tellus, enabling automatic upload and tracking of workflow fingerprints. The Tellus client (`workflow/scripts/tellus_client.py`) provides:

- **Configuration Management** - Flexible configuration with environment variable support
- **HTTP Client** - Low-level REST API client with retry logic and error handling
- **Simulation API** - High-level API for simulation CRUD operations
- **Fingerprint Upload** - Automatic fingerprint compression and upload utilities
- **Auto-Discovery** - Optional automatic detection of Tellus API server

## Configuration

The Tellus client supports flexible configuration through both YAML config files and environment variables.

### Minimal Configuration

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

### Full Configuration

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"

  authentication:
    api_key_env_var: "TELLUS_API_KEY"  # Environment variable name
    # api_key: "your-key"  # Not recommended - use env var instead

  connection:
    timeout: 30                         # Request timeout (seconds)
    retry_attempts: 3                   # Number of retry attempts
    retry_delay: 1.0                    # Initial retry delay (seconds)
    retry_backoff: 2.0                  # Backoff multiplier
    verify_ssl: true                    # Verify SSL certificates

  discovery:
    auto_discover: false                # Auto-discover API server
    port_range: [1968, 2000]           # Port range for auto-discovery
    discovery_timeout: 5                # Timeout per port (seconds)

  upload:
    compress_large_fingerprints: true   # Compress large fingerprints
    compression_threshold_mb: 1         # Size threshold (MB)
    fingerprint_history_limit: 10       # Max fingerprints to keep
    upload_mode: "incremental"          # "incremental" or "full"

  error_handling:
    fail_on_error: false                # Fail workflow on Tellus errors
    log_level: "WARNING"                # Logging level
    retry_on_network_error: true        # Retry network errors
    fallback_to_local: true             # Fall back to local on failure
```

### Environment Variables

Override configuration using environment variables:

```bash
# Enable/disable Tellus
export TELLUS_ENABLED=true

# Set server URL (highest priority)
export TELLUS_SERVER_URL="http://tellus.example.com/api/v0a3"
export TELLUS_API_URL="http://tellus.example.com/api/v0a3"  # Alternative

# Authentication
export TELLUS_API_KEY="your-api-key-here"

# Connection settings
export TELLUS_TIMEOUT=60
export TELLUS_VERIFY_SSL=false

# Discovery
export TELLUS_AUTO_DISCOVER=true

# Error handling
export TELLUS_FAIL_ON_ERROR=true
```

### Configuration Precedence

The configuration follows this precedence order (highest to lowest):

1. Environment variables
2. Structured config (`config['tellus']`)
3. Legacy flat config (`config['tellus_api_url']`)
4. Default values

## Working with the API

### Fingerprint Upload Sequence

The following diagram illustrates the complete lifecycle of a fingerprint upload to Tellus. The interaction involves multiple layers: the user script calls the high-level TellusSimulationAPI, which prepares and validates data before delegating to the low-level TellusClient for HTTP communication. The client handles authentication, automatic retries with exponential backoff, and detailed error reporting. Three distinct paths are shown: successful upload (happy path), timeout recovery with retry, and validation error handling.

```{mermaid}
sequenceDiagram
    participant U as User Script
    participant A as TellusSimulationAPI
    participant C as TellusClient
    participant S as Tellus Server

    Note over U,S: Happy Path: Successful Upload
    U->>A: upload_fingerprint_to_tellus(expid, data)
    A->>A: Prepare metadata<br/>prepare_fingerprint_for_upload()
    A->>A: Find or create simulation<br/>find_or_create_simulation()
    A->>A: Serialize to JSON<br/>json.dumps(fingerprint)

    alt Fingerprint > 1MB
        A->>A: Compress with gzip<br/>compress_fingerprint_if_needed()
        Note over A: Data prefixed with 'gzip:'
    end

    A->>C: POST /simulations/{id}/attributes
    Note over C: Add Authorization header<br/>(if api_key configured)
    C->>S: HTTP POST with fingerprint

    alt Timeout - Retry Path
        S--xC: (No response - timeout)
        Note over C: Wait 1s (exponential backoff)
        C->>S: HTTP POST (retry 1/3)
        S--xC: (Timeout again)
        Note over C: Wait 2s (exponential backoff)
        C->>S: HTTP POST (retry 2/3)
        S-->>C: 200 OK
    else Validation Error Path
        S-->>C: 422 Unprocessable Entity
        C->>A: Raise TellusValidationError
        A->>U: Propagate exception
        Note over U: User handles error
    else Success Path
        S-->>C: 200 OK
        C->>A: Parse response JSON
        A->>A: Upload timestamped snapshot<br/>fingerprint_YYYYMMDD_HHMMSS
        A->>A: Upload metrics<br/>(file_count, error_count, etc.)
        A->>U: Return upload result dict
        Note over U: Upload complete!
    end

    style A fill:#d1ecf1,stroke:#0c5460,stroke-width:2px
    style C fill:#fff3cd,stroke:#856404,stroke-width:2px
    style S fill:#d4edda,stroke:#155724,stroke-width:2px
```

**Key observations from the sequence diagram:**

1. **Layered architecture**: The high-level API (TellusSimulationAPI) handles business logic while the low-level client (TellusClient) manages HTTP communication and retries.

2. **Automatic compression**: Fingerprints larger than 1MB are automatically compressed using gzip and base64 encoding, reducing upload time and server storage.

3. **Resilient retry logic**: Network timeouts trigger automatic retries with exponential backoff (1s, 2s, 4s), making uploads robust against transient failures.

4. **Multi-attribute upload**: Each upload creates three attributes: `fingerprint_latest` (current state), a timestamped snapshot (historical record), and individual metrics (searchable metadata).

5. **Clear error paths**: Validation errors are immediately propagated to the user, allowing quick diagnosis and correction of data issues.

For detailed method signatures, see the [API Reference](../api/tellus_client.md).

### Basic Usage Example

```python
from workflow.scripts.tellus_client import (
    TellusClient,
    TellusSimulationAPI,
    load_tellus_config
)

# Load configuration from Snakemake config
config = snakemake.config
tellus_config = load_tellus_config(config)

# Create client
with TellusClient(
    base_url=tellus_config['server_url'],
    api_key=tellus_config['api_key'],
    timeout=tellus_config['connection']['timeout']
) as client:
    # Create high-level API
    api = TellusSimulationAPI(client)

    # Find or create simulation
    simulation = api.find_or_create_simulation(
        expid="PI_2284_r1",
        metadata={
            "model_id": "fesom-2.5",
            "path": "/work/ab0246/a270077/PI_2284_r1",
            "attrs": {
                "realm": "ocean",
                "resolution": "CORE2"
            }
        }
    )

    print(f"Simulation UID: {simulation['uid']}")
```

### Uploading a Fingerprint

```python
from workflow.scripts.tellus_client import (
    create_client_from_config,
    upload_fingerprint_to_tellus,
    load_tellus_config
)
import yaml

# Load fingerprint data
with open('fingerprints/PI_2284_r1/fingerprint.yaml') as f:
    fingerprint_data = yaml.safe_load(f)

# Load and create client
tellus_config = load_tellus_config(snakemake.config)
api = create_client_from_config(tellus_config)

# Upload fingerprint
result = upload_fingerprint_to_tellus(
    client=api,
    expid="PI_2284_r1",
    fingerprint_data=fingerprint_data,
    compress=True
)

print(f"Status: {result['status']}")
print(f"Size: {result['fingerprint_size']} bytes")
print(f"Compressed: {result['compressed']}")
print(f"Metrics uploaded: {result['metrics_uploaded']}")
```

### Managing Simulation Attributes

```python
# Add single attribute
api.add_attribute("PI_2284_r1", "fingerprint_status", "completed")

# Add multiple attributes
api.add_attribute("PI_2284_r1", "output_file_count", 42)
api.add_attribute("PI_2284_r1", "has_errors", False)

# Get all attributes
attrs = api.get_simulation_attributes("PI_2284_r1")
print(f"Status: {attrs['fingerprint_status']}")
```

## Data Structures

### Simulation Entity

When you create or find a simulation, the API returns a dict matching the Tellus SimulationDto schema:

```python
{
    "simulation_id": "PI_2284_r1",         # Experiment ID
    "uid": "abc-123-def-456",              # Unique identifier
    "model_id": "fesom-2.5",               # Model version
    "path": "/work/ab0246/.../PI_2284_r1", # Base path
    "attributes": {
        "realm": "ocean",
        "resolution": "CORE2",
        "fingerprint_status": "completed",
        "fingerprint_timestamp": "2025-10-07T12:00:00Z",
        "fingerprint_file_count": "150",
        "fingerprint_error_count": "0"
    },
    "locations": {},    # Location mappings
    "namelists": {},    # Model configuration
    "workflows": {}     # Workflow metadata
}
```

### Fingerprint Upload Result

The `upload_fingerprint_to_tellus()` function returns:

```python
{
    "simulation_id": "PI_2284_r1",        # Experiment ID
    "status": "uploaded",                  # Upload status
    "fingerprint_size": 524288,            # Original size (bytes)
    "compressed": True,                    # Whether compressed
    "metrics_uploaded": 7                  # Number of metrics uploaded
}
```

## Troubleshooting

### Connection Issues

Test Tellus API connectivity:

```bash
# Test health endpoint
curl http://localhost:1968/api/v0a3/health

# Should return: {"status": "healthy"}
```

Check if server is running:

```bash
# Check server logs
docker-compose logs tellus

# Or check with Python
python -c "
from workflow.scripts.tellus_client import TellusClient
with TellusClient(base_url='http://localhost:1968/api/v0a3') as client:
    print('Connection successful!')
"
```

### Authentication Errors

If you get authentication errors:

```bash
# Check if API key is set
echo $TELLUS_API_KEY

# If empty, set it
export TELLUS_API_KEY="your-api-key-here"

# Test authentication
python -c "
from workflow.scripts.tellus_client import TellusClient
with TellusClient(api_key='your-api-key') as client:
    print('Authentication successful!')
"
```

### Upload Failures

Enable debug logging to diagnose upload issues:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Your upload code here
```

Common issues:
- **Network timeout**: Increase `connection.timeout` in config
- **Large fingerprints**: Enable compression with `upload.compress_large_fingerprints: true`
- **Server errors**: Check Tellus server logs for details
- **Validation errors**: Verify fingerprint data structure

### Configuration Validation

Validate your configuration:

```python
from workflow.scripts.tellus_client import (
    load_tellus_config,
    validate_tellus_config
)

config = snakemake.config
tellus_config = load_tellus_config(config)
errors = validate_tellus_config(tellus_config)

if errors:
    for error in errors:
        print(f"ERROR: {error}")
else:
    print("Configuration is valid!")
```

### Auto-Discovery Not Working

If auto-discovery fails:

```python
from workflow.scripts.tellus_client import TellusClient

# Try manual discovery
client = TellusClient(auto_discover=False)
discovered_url = client.discover_api_server(
    start_port=1968,
    end_port=2000
)

if discovered_url:
    print(f"Found server at: {discovered_url}")
else:
    print("No server found in port range")
```

## Error Handling

The client provides custom exception classes for different error types:

```python
from workflow.scripts.tellus_client import (
    TellusConnectionError,
    TellusAuthenticationError,
    TellusNotFoundError,
    TellusValidationError,
    TellusUploadError,
    TellusTimeoutError
)

try:
    result = upload_fingerprint_to_tellus(api, expid, fingerprint_data)
except TellusConnectionError:
    print("Cannot connect to Tellus server")
except TellusAuthenticationError:
    print("Invalid API key")
except TellusValidationError as e:
    print(f"Invalid data: {e}")
except TellusUploadError as e:
    print(f"Upload failed: {e}")
except TellusTimeoutError:
    print("Request timed out")
```

## Related Documentation

- [Quick Start Guide](tellus_quickstart.md) - Get started in 5 minutes
- [Usage Guide](tellus_usage.md) - Advanced configuration options
- [Troubleshooting Guide](tellus_troubleshooting.md) - Debugging and error resolution
- [API Reference](../api/tellus_client.md) - Complete method documentation
