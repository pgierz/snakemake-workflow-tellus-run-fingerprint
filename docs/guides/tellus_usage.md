# Tellus Usage Guide

This guide provides step-by-step instructions for using the Tellus integration in the fingerprinting workflow.

## Overview

Tellus is a metadata tracking system that stores and manages information about scientific simulations. The fingerprinting workflow can automatically upload fingerprints to Tellus, making them searchable and accessible through the Tellus web interface.

## Prerequisites

Before using Tellus integration, ensure you have:

1. A running Tellus server (see [Tellus documentation](https://github.com/pgierz/tellus))
2. Network access to the Tellus server
3. (Optional) API key if your Tellus instance requires authentication
4. The fingerprinting workflow deployed and configured

## Quick Start

### Step 1: Start Tellus Server

If you have Tellus installed locally:

```bash
# Using Docker Compose
cd /path/to/tellus
docker-compose up -d

# Or using Python directly
cd /path/to/tellus
python -m tellus.server --port 1968
```

Verify the server is running:

```bash
curl http://localhost:1968/api/v0a3/health
# Expected output: {"status":"healthy"}
```

### Step 2: Configure Workflow

Edit your workflow configuration file (`config/config.yaml`):

```yaml
# Minimal Tellus configuration
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

If your Tellus instance requires authentication:

```bash
# Set API key in environment
export TELLUS_API_KEY="your-api-key-here"
```

### Step 3: Upload a Fingerprint

Create a simple upload script or use the provided Snakemake rule.

**Option A: Python script**

Create `upload_fingerprint.py`:

```python
#!/usr/bin/env python3
"""Upload fingerprint to Tellus."""

import sys
import yaml
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus
)

# Load Snakemake config
with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

# Load fingerprint
expid = sys.argv[1]
fingerprint_path = f'fingerprints/{expid}/fingerprint.yaml'

with open(fingerprint_path) as f:
    fingerprint_data = yaml.safe_load(f)

# Create Tellus client
tellus_config = load_tellus_config(config)
api = create_client_from_config(tellus_config)

# Upload fingerprint
result = upload_fingerprint_to_tellus(
    client=api,
    expid=expid,
    fingerprint_data=fingerprint_data,
    compress=True
)

print(f"Upload complete!")
print(f"  Simulation ID: {result['simulation_id']}")
print(f"  Status: {result['status']}")
print(f"  Size: {result['fingerprint_size']} bytes")
print(f"  Compressed: {result['compressed']}")
print(f"  Metrics uploaded: {result['metrics_uploaded']}")
```

Run it:

```bash
python upload_fingerprint.py PI_2284_r1
```

**Option B: Snakemake rule**

The workflow includes an `upload_to_tellus.py` script that can be invoked via Snakemake rules (being implemented by Agent 1).

## Configuration Guide

### Minimal Configuration

For local development with default settings:

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

### Production Configuration

For production deployments with authentication and error handling:

```yaml
tellus:
  enabled: true
  server_url: "https://tellus.example.com/api/v0a3"

  authentication:
    api_key_env_var: "TELLUS_API_KEY"

  connection:
    timeout: 60                    # Longer timeout for slow networks
    retry_attempts: 5              # More retries for reliability
    verify_ssl: true               # Always verify SSL in production

  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 1
    upload_mode: "incremental"

  error_handling:
    fail_on_error: false           # Don't fail workflow if upload fails
    log_level: "INFO"
    retry_on_network_error: true
    fallback_to_local: true        # Save locally if upload fails
```

### HPC Configuration

For HPC systems with restricted outbound access:

```yaml
tellus:
  enabled: true
  server_url: "http://tellus-gateway.hpc.institution.edu/api/v0a3"

  connection:
    timeout: 120                   # HPC networks can be slow
    verify_ssl: false              # Internal certificates may not be trusted

  discovery:
    auto_discover: false           # Disable on HPC systems

  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 0.5  # Compress more aggressively

  error_handling:
    fail_on_error: false           # Never fail jobs due to upload
    fallback_to_local: true
```

## Common Workflows

### Workflow 1: Upload After Discovery

Generate a fingerprint, then upload it:

```bash
# Step 1: Generate fingerprint
snakemake discover_all --cores 1

# Step 2: Upload to Tellus
python upload_fingerprint.py PI_2284_r1
```

### Workflow 2: Continuous Upload

Set up automatic upload after each poll:

```python
# In your polling script
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus
)

# After each fingerprint update
if tellus_config['enabled']:
    try:
        result = upload_fingerprint_to_tellus(
            client=api,
            expid=expid,
            fingerprint_data=fingerprint_data
        )
        print(f"Uploaded fingerprint for {expid}")
    except Exception as e:
        print(f"Upload failed: {e}")
        # Continue anyway if fallback_to_local is enabled
```

### Workflow 3: Batch Upload

Upload multiple fingerprints:

```bash
# Upload all fingerprints
for expid in PI_2284_r1 PI_2284_r2 PI_2284_r3; do
    python upload_fingerprint.py $expid
done
```

Or use Python:

```python
import yaml
from pathlib import Path
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus
)

# Load config
with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

tellus_config = load_tellus_config(config)
api = create_client_from_config(tellus_config)

# Upload all fingerprints
fingerprints_dir = Path('fingerprints')
for exp_dir in fingerprints_dir.iterdir():
    if exp_dir.is_dir():
        fp_file = exp_dir / 'fingerprint.yaml'
        if fp_file.exists():
            expid = exp_dir.name
            with open(fp_file) as f:
                fp_data = yaml.safe_load(f)

            result = upload_fingerprint_to_tellus(
                client=api,
                expid=expid,
                fingerprint_data=fp_data
            )
            print(f"Uploaded {expid}: {result['status']}")
```

## Environment Variables

All configuration options can be overridden via environment variables:

```bash
# Enable/disable
export TELLUS_ENABLED=true

# Server connection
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
export TELLUS_FAIL_ON_ERROR=false
```

Environment variables take precedence over config file settings, making them ideal for:
- CI/CD pipelines
- Different environments (dev/staging/prod)
- Temporary configuration changes
- Sensitive data (API keys)

### Configuration Precedence

The following flowchart visualizes how the Tellus client resolves the server URL from multiple possible sources. The algorithm checks six locations in strict priority order, taking the first available value. This design allows environment variables to override configuration files, making it easy to adapt deployments across different environments (development, staging, production) without editing configuration files.

```{mermaid}
flowchart TD
    Start([Server URL Resolution]) --> CheckEnv1

    CheckEnv1{TELLUS_SERVER_URL<br/>environment variable<br/>set?}
    CheckEnv1 -->|Yes| Return1[Use TELLUS_SERVER_URL]
    CheckEnv1 -->|No| CheckEnv2

    CheckEnv2{TELLUS_API_URL<br/>environment variable<br/>set?}
    CheckEnv2 -->|Yes| Return2[Use TELLUS_API_URL]
    CheckEnv2 -->|No| CheckConfig1

    CheckConfig1{config['tellus']<br/>['server_url']<br/>defined?}
    CheckConfig1 -->|Yes| Return3[Use config server_url]
    CheckConfig1 -->|No| CheckConfig2

    CheckConfig2{config['tellus']<br/>['api_url']<br/>defined?}
    CheckConfig2 -->|Yes| Return4[Use config api_url]
    CheckConfig2 -->|No| CheckLegacy

    CheckLegacy{config['tellus_api_url']<br/>legacy key defined?}
    CheckLegacy -->|Yes| WarnLegacy[Emit deprecation warning]
    WarnLegacy --> Return5[Use tellus_api_url]
    CheckLegacy -->|No| ReturnDefault[Use default:<br/>http://localhost:1968/api/v0a3]

    Return1 --> End([Server URL Configured])
    Return2 --> End
    Return3 --> End
    Return4 --> End
    Return5 --> End
    ReturnDefault --> End

    style CheckEnv1 fill:#d4edda,stroke:#28a745,stroke-width:2px
    style CheckEnv2 fill:#d4edda,stroke:#28a745,stroke-width:2px
    style CheckConfig1 fill:#cfe2ff,stroke:#0d6efd,stroke-width:2px
    style CheckConfig2 fill:#cfe2ff,stroke:#0d6efd,stroke-width:2px
    style CheckLegacy fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    style Return1 fill:#28a745,color:#fff,stroke:#155724,stroke-width:2px
    style Return2 fill:#28a745,color:#fff,stroke:#155724,stroke-width:2px
    style Return3 fill:#0d6efd,color:#fff,stroke:#084298,stroke-width:2px
    style Return4 fill:#0d6efd,color:#fff,stroke:#084298,stroke-width:2px
    style Return5 fill:#fd7e14,color:#fff,stroke:#dc3545,stroke-width:2px
    style WarnLegacy fill:#ffc107,color:#000,stroke:#997404,stroke-width:2px
    style ReturnDefault fill:#6c757d,color:#fff,stroke:#495057,stroke-width:2px
```

**Color Legend:**
- **Green nodes**: Environment variables (highest priority - override everything)
- **Blue nodes**: Structured config under `tellus:` namespace (recommended approach)
- **Orange nodes**: Legacy configuration (deprecated - shows warning)
- **Gray node**: Default fallback value (lowest priority)

**Decision nodes** use light background colors matching their category for easy tracing of configuration sources.

**Why precedence matters:**

Environment variables take highest priority because they're ideal for:
- CI/CD pipelines where configuration varies per deployment
- Quick testing without modifying tracked files
- Secure credential handling (never commit API keys to version control)
- Multi-environment workflows (dev/staging/prod on same codebase)

The structured `config['tellus']` dictionary is recommended for permanent configuration, as it keeps all Tellus settings organized in one location. The legacy `tellus_api_url` key is supported for backward compatibility but will emit a deprecation warning.

For production deployments, use `TELLUS_SERVER_URL` environment variable to override the configured URL without changing configuration files.

## Working with Simulation Attributes

Tellus stores fingerprint data as simulation attributes. You can add custom attributes:

```python
from workflow.scripts.tellus_client import (
    TellusClient,
    TellusSimulationAPI
)

with TellusClient(base_url="http://localhost:1968/api/v0a3") as client:
    api = TellusSimulationAPI(client)

    # Add custom attributes
    api.add_attribute("PI_2284_r1", "project_id", "CMIP6")
    api.add_attribute("PI_2284_r1", "institution", "AWI")
    api.add_attribute("PI_2284_r1", "contact_email", "user@example.com")

    # Retrieve attributes
    attrs = api.get_simulation_attributes("PI_2284_r1")
    print(f"Project: {attrs['project_id']}")
    print(f"Institution: {attrs['institution']}")
```

### Automatically Uploaded Attributes

The `upload_fingerprint_to_tellus()` function automatically uploads these attributes:

- `fingerprint_latest` - Most recent fingerprint (full data)
- `fingerprint_YYYYMMDD_HHMMSS` - Timestamped snapshot
- `fingerprint_timestamp` - Last upload time (ISO format)
- `fingerprint_file_count` - Number of files in fingerprint
- `fingerprint_error_count` - Number of errors detected
- `fingerprint_total_size_bytes` - Total size of tracked files
- `fingerprint_workflow_status` - Workflow status (running/completed/failed)
- `fingerprint_compressed` - Whether fingerprint was compressed
- `fingerprint_duration_seconds` - Workflow execution time (if available)

## Compression

Large fingerprints are automatically compressed to reduce upload time and server storage:

```python
# Default: compress fingerprints larger than 1 MB
result = upload_fingerprint_to_tellus(
    client=api,
    expid=expid,
    fingerprint_data=fingerprint_data,
    compress=True  # Default
)

# Check if compression was applied
if result['compressed']:
    print(f"Compressed: {result['fingerprint_size']} bytes")
```

Configure compression threshold:

```yaml
tellus:
  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 1  # Compress if > 1 MB
```

Compression uses gzip and base64 encoding:
- Original fingerprint: JSON string
- Compressed: `gzip:base64_encoded_data`
- Server must recognize the `gzip:` prefix to decompress

## Error Handling Best Practices

### Graceful Degradation

Never fail a workflow due to Tellus issues:

```python
from workflow.scripts.tellus_client import TellusUploadError

try:
    result = upload_fingerprint_to_tellus(api, expid, fp_data)
    print(f"Uploaded to Tellus: {result['status']}")
except TellusUploadError as e:
    print(f"Tellus upload failed: {e}")
    print("Continuing with workflow...")
    # Workflow continues normally
```

### Retry Logic

The client includes automatic retry with exponential backoff:

```yaml
tellus:
  connection:
    retry_attempts: 3      # Try 3 times
    retry_delay: 1.0       # Initial delay: 1s
    retry_backoff: 2.0     # Backoff: 1s, 2s, 4s
```

### Detailed Error Messages

Enable debug logging for troubleshooting:

```python
import logging

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Now run upload
result = upload_fingerprint_to_tellus(api, expid, fp_data)
```

### Exception Hierarchy

```python
from workflow.scripts.tellus_client import (
    TellusClientError,         # Base class
    TellusConnectionError,     # Network issues
    TellusAuthenticationError, # Auth failures
    TellusNotFoundError,       # 404 errors
    TellusValidationError,     # Invalid data (422)
    TellusConflictError,       # Resource conflicts
    TellusUploadError,         # Upload failures
    TellusTimeoutError         # Timeouts
)

try:
    result = upload_fingerprint_to_tellus(api, expid, fp_data)
except TellusConnectionError:
    print("Cannot reach Tellus server - check network")
except TellusAuthenticationError:
    print("Invalid API key - check TELLUS_API_KEY")
except TellusValidationError as e:
    print(f"Invalid fingerprint data: {e}")
except TellusUploadError as e:
    print(f"Upload failed: {e}")
```

## Auto-Discovery

The client can automatically discover running Tellus servers:

```python
from workflow.scripts.tellus_client import TellusClient

# Enable auto-discovery
client = TellusClient(auto_discover=True)

# Or manually discover
discovered_url = client.discover_api_server(
    start_port=1968,
    end_port=2000
)

if discovered_url:
    print(f"Found Tellus at: {discovered_url}")
```

Configure in YAML:

```yaml
tellus:
  discovery:
    auto_discover: true
    port_range: [1968, 2000]
    discovery_timeout: 5  # seconds per port
```

Auto-discovery is useful for:
- Local development (server port may vary)
- Dynamic environments (containers, cloud)
- Multi-tenant systems (different ports per user)

**Do not use auto-discovery:**
- In production (explicit URLs are better)
- On HPC systems (slow and unnecessary)
- With fixed server deployments

## Verification

After uploading, verify the data in Tellus:

```python
from workflow.scripts.tellus_client import (
    TellusClient,
    TellusSimulationAPI
)

with TellusClient(base_url="http://localhost:1968/api/v0a3") as client:
    api = TellusSimulationAPI(client)

    # Find simulation
    sim = api.find_simulation_by_expid("PI_2284_r1")

    if sim:
        print(f"Found simulation: {sim['simulation_id']}")
        print(f"UID: {sim['uid']}")

        # Check attributes
        attrs = api.get_simulation_attributes(sim['simulation_id'])

        if 'fingerprint_latest' in attrs:
            print("Fingerprint uploaded successfully!")
            print(f"  Timestamp: {attrs['fingerprint_timestamp']}")
            print(f"  File count: {attrs['fingerprint_file_count']}")
            print(f"  Error count: {attrs['fingerprint_error_count']}")
        else:
            print("No fingerprint found")
    else:
        print("Simulation not found in Tellus")
```

## Troubleshooting

### Cannot Connect to Server

```bash
# Test connectivity
curl http://localhost:1968/api/v0a3/health

# If that fails, check if server is running
docker ps | grep tellus

# Check firewall rules
sudo iptables -L | grep 1968
```

### Authentication Failures

```bash
# Verify API key is set
echo $TELLUS_API_KEY

# Test authentication
python -c "
from workflow.scripts.tellus_client import TellusClient
try:
    with TellusClient(
        base_url='http://localhost:1968/api/v0a3',
        api_key='$TELLUS_API_KEY'
    ) as client:
        print('Authentication successful')
except Exception as e:
    print(f'Authentication failed: {e}')
"
```

### Upload Timeouts

Increase timeout for large fingerprints:

```yaml
tellus:
  connection:
    timeout: 120  # 2 minutes
```

Or enable compression:

```yaml
tellus:
  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 0.5  # Compress more aggressively
```

### Validation Errors

Check fingerprint structure:

```python
import yaml

with open('fingerprints/PI_2284_r1/fingerprint.yaml') as f:
    fp = yaml.safe_load(f)

# Verify required fields
required_fields = ['experiment_id', 'workflow_system']
for field in required_fields:
    if field not in fp:
        print(f"Missing required field: {field}")
```

## Related Documentation

- [Quick Start Guide](tellus_quickstart.md) - Get started in 5 minutes
- [Integration Guide](tellus_integration.md) - Architecture and concepts
- [Troubleshooting Guide](tellus_troubleshooting.md) - Debugging and error resolution
- [API Reference](../api/tellus_client.md) - Complete method documentation
