# Tellus Quick Start Guide

Get started with Tellus fingerprint uploads in under 10 minutes.

## Introduction

Tellus is a metadata tracking system designed for scientific simulations. It stores information about your workflow runs, making them searchable, comparable, and reproducible. Think of it as a centralized database for all your simulation metadata - instead of fingerprints scattered across file systems, everything is organized and accessible through a web interface or API.

**What you'll learn:**
- How to configure the Tellus client for your workflow
- How to upload your first fingerprint to Tellus
- How to verify your upload succeeded
- Where to find your fingerprints in Tellus

**What you need:**
- Python 3.8+ installed
- A Snakemake workflow that generates fingerprints
- 10-15 minutes of your time

This tutorial assumes you have basic familiarity with Python and YAML configuration files. No prior knowledge of Tellus or REST APIs is required - we'll explain everything as we go.

> **Note:** For detailed architecture and advanced configuration, see the [Tellus Integration Guide](tellus_integration.md) after completing this tutorial.

## Prerequisites

Before you begin, make sure you have:

**System Requirements:**
- [ ] Python 3.8 or higher installed
- [ ] `httpx` and `pyyaml` Python packages installed
- [ ] Network access to your Tellus server (or localhost for development)

**Workflow Requirements:**
- [ ] A deployed Snakemake workflow with fingerprinting enabled
- [ ] At least one fingerprint already generated (in `fingerprints/` directory)

**Tellus Server:**
- [ ] A running Tellus server (version 0.3.0+), OR
- [ ] Ability to start Tellus locally for testing

**Optional:**
- [ ] API key if your Tellus instance requires authentication

### Verify Your Setup

Check your Python version:

```bash
python --version
# Expected: Python 3.8.0 or higher
```

Check required packages:

```bash
python -c "import httpx, yaml; print('All packages installed!')"
# Expected: All packages installed!
```

Check if you have a fingerprint:

```bash
ls fingerprints/*/fingerprint.yaml
# Expected: at least one fingerprint file path
```

> **Tip:** If you don't have a fingerprint yet, generate one by running your workflow's discovery step: `snakemake discover_all --cores 1`

## Starting Tellus (Optional)

If you need to start a local Tellus server for testing, here are two methods:

### Method 1: Docker (Recommended)

```bash
# Navigate to your Tellus installation directory
cd /path/to/tellus

# Start server in background
docker-compose up -d

# Check if it's running
curl http://localhost:1968/api/v0a3/health
# Expected: {"status":"ok","version":"0.3.0"}
```

### Method 2: Python Direct

```bash
# Install Tellus if not already installed
pip install tellus

# Start server (default port: 1968)
python -m tellus.server --port 1968
```

### Verify Server is Running

> **Warning:** All examples in this tutorial require a running Tellus server. If you don't have one running, the examples will fail with connection errors.

Test connectivity:

```bash
curl http://localhost:1968/api/v0a3/health
```

Expected response:
```json
{"status":"ok","version":"0.3.0"}
```

If this fails, see the [Troubleshooting Guide](tellus_troubleshooting.md#connection-errors) for help.

## 5-Minute Hello World

Let's upload your first fingerprint to Tellus in 5 simple steps.

### Step 1: Minimal Configuration

Create or edit your workflow configuration file at `config/config.yaml` and add these lines:

> **Warning: REQUIRES RUNNING TELLUS SERVER**

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

That's it - that's the minimal configuration! Two lines to enable Tellus integration.

> **Tip:** The `server_url` must include the full API path including `/api/v0a3`. Don't forget the version suffix.

### Step 2: Set Authentication (If Needed)

If your Tellus server requires authentication, set your API key:

```bash
export TELLUS_API_KEY="your-api-key-here"

# Verify it's set
echo $TELLUS_API_KEY
```

> **Note:** If your Tellus server runs locally without authentication (common for development), you can skip this step entirely.

### Step 3: Create Upload Script

Create a simple upload script named `upload_fingerprint.py` in your workflow directory:

> **Warning: REQUIRES RUNNING TELLUS SERVER**

```python
#!/usr/bin/env python3
"""Upload a fingerprint to Tellus - Quick Start Example."""

import sys
import yaml
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus
)

# Check command-line arguments
if len(sys.argv) < 2:
    print("Usage: python upload_fingerprint.py EXPID")
    print("Example: python upload_fingerprint.py PI_2284_r1")
    sys.exit(1)

expid = sys.argv[1]

# Step 1: Load your workflow configuration
with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

# Step 2: Extract Tellus configuration
tellus_config = load_tellus_config(config)

# Step 3: Create Tellus API client
api = create_client_from_config(tellus_config)

# Step 4: Load your fingerprint data
fingerprint_path = f'fingerprints/{expid}/fingerprint.yaml'
try:
    with open(fingerprint_path) as f:
        fingerprint_data = yaml.safe_load(f)
except FileNotFoundError:
    print(f"Error: Fingerprint not found at {fingerprint_path}")
    print(f"Available fingerprints:")
    import os
    for exp_dir in os.listdir('fingerprints'):
        print(f"  - {exp_dir}")
    sys.exit(1)

# Step 5: Upload to Tellus
print(f"Uploading fingerprint for {expid}...")
result = upload_fingerprint_to_tellus(
    client=api,
    expid=expid,
    fingerprint_data=fingerprint_data,
    compress=True  # Automatically compress large fingerprints
)

# Step 6: Display results
print("Upload complete!")
print(f"  Simulation ID: {result['simulation_id']}")
print(f"  Status: {result['status']}")
print(f"  Size: {result['fingerprint_size']} bytes")
print(f"  Compressed: {result['compressed']}")
print(f"  Metrics uploaded: {result['metrics_uploaded']}")
```

### Step 4: Run the Upload

> **Warning: REQUIRES RUNNING TELLUS SERVER**

```bash
# Make script executable
chmod +x upload_fingerprint.py

# Upload a fingerprint (replace PI_2284_r1 with your experiment ID)
python upload_fingerprint.py PI_2284_r1
```

**Expected output** (example; actual output may vary):
```
Uploading fingerprint for PI_2284_r1...
Upload complete!
  Simulation ID: PI_2284_r1
  Status: uploaded
  Size: 524288 bytes
  Compressed: True
  Metrics uploaded: 7
```

### Step 5: Verify Success

Check that your fingerprint is in Tellus:

> **Warning: REQUIRES RUNNING TELLUS SERVER**

```python
# Quick verification script
python -c "
from workflow.scripts.tellus_client import TellusClient, TellusSimulationAPI

with TellusClient(base_url='http://localhost:1968/api/v0a3') as client:
    api = TellusSimulationAPI(client)
    sim = api.find_simulation_by_expid('PI_2284_r1')
    if sim:
        print(f'Success! Found simulation: {sim[\"simulation_id\"]}')
        print(f'Unique ID: {sim[\"uid\"]}')
    else:
        print('Not found - check upload script output for errors')
"
```

**Congratulations!** You've uploaded your first fingerprint to Tellus. The fingerprint is now stored as attributes on your simulation and can be accessed through the Tellus web interface or API.

## Step-by-Step First Upload

Now let's break down what happened in that quick example and explain each piece in detail.

### Understanding the Configuration

The minimal configuration has just two settings:

```yaml
tellus:
  enabled: true              # Turn on Tellus integration
  server_url: "http://..."   # Where to find the Tellus API
```

The `server_url` tells the client where to send API requests. It must include:
- The protocol (`http://` or `https://`)
- The hostname or IP address (`localhost` or `tellus.example.com`)
- The port (`:1968` is the default)
- The API version path (`/api/v0a3`)

> **Note:** Environment variables override config file settings. If you set `TELLUS_SERVER_URL` in your environment, it will be used instead of `config.yaml`. This is useful for different environments (dev, staging, production).

### Configuration Precedence

The Tellus client checks multiple places for configuration, in this order:

1. **Environment variables** (highest priority)
   - `TELLUS_SERVER_URL` or `TELLUS_API_URL`
   - `TELLUS_API_KEY`
   - `TELLUS_ENABLED`

2. **Structured config** (recommended)
   - `config['tellus']['server_url']`
   - `config['tellus']['authentication']['api_key']`

3. **Default values** (lowest priority)
   - `http://localhost:1968/api/v0a3`

This means you can temporarily override settings without editing files:

```bash
# Override server URL for one run
export TELLUS_SERVER_URL="http://production-tellus.example.com/api/v0a3"
python upload_fingerprint.py PI_2284_r1
```

> **Tip:** For more details on configuration precedence, see [Tellus Usage Guide](tellus_usage.md#configuration-precedence).

### Understanding the Upload Process

When you call `upload_fingerprint_to_tellus()`, here's what happens:

**Step 1: Prepare Metadata**
The function extracts key information from your fingerprint:
- Experiment ID (expid)
- Model ID (from `workflow_config`)
- Workflow system (usually "snakemake")
- Git commit hash and branch (if available)
- Start/end times

**Step 2: Find or Create Simulation**
The client searches Tellus for a simulation with your experiment ID. If found, it uses the existing simulation. If not, it creates a new one. This is idempotent - safe to run multiple times.

**Step 3: Serialize Fingerprint**
Your fingerprint data (a Python dict) is converted to a JSON string. This is the format Tellus stores.

**Step 4: Compress (If Needed)**
If the JSON is larger than 1 MB (by default), it's compressed with gzip and encoded with base64. This reduces upload time and server storage. The compressed string is prefixed with `gzip:` so Tellus knows to decompress it.

**Step 5: Upload 'fingerprint_latest'**
The fingerprint is stored as an attribute named `fingerprint_latest`. This always contains your most recent fingerprint for this experiment.

**Step 6: Upload Timestamped Snapshot**
A copy is stored with a timestamp: `fingerprint_20251007_120000`. This preserves history - you can see how your fingerprint changed over time.

**Step 7: Upload Metrics**
Key metrics are extracted and stored as separate attributes for easy querying:
- `fingerprint_file_count` - Number of files tracked
- `fingerprint_error_count` - Number of errors detected
- `fingerprint_total_size_bytes` - Total size of tracked files
- `fingerprint_workflow_status` - Status (running, completed, failed)
- `fingerprint_timestamp` - When this upload occurred
- `fingerprint_compressed` - Whether compression was applied
- `fingerprint_duration_seconds` - Workflow execution time (if available)

> **Note:** For a visual diagram of this process, see [API Reference](../api/tellus_client.md#upload-process).

### Authentication Deep Dive

If your Tellus server requires authentication, the client looks for an API key in two places:

1. **Environment variable** (recommended):
   ```bash
   export TELLUS_API_KEY="your-key-here"
   ```

2. **Config file** (not recommended for security):
   ```yaml
   tellus:
     authentication:
       api_key: "your-key-here"  # DO NOT commit this to git!
   ```

> **Warning:** Never commit API keys to version control. Always use environment variables for sensitive credentials.

If no API key is found, the client sends requests without authentication. This is fine for local development servers that don't require authentication.

**How to get an API key:**
Contact your Tellus server administrator to:
- Generate a new API key
- Verify the key has `write` permissions (needed for uploads)
- Check if the key has an expiration date

### Error Handling

The upload function provides clear error messages if something goes wrong. All errors are raised as specific exception types:

> **Warning: REQUIRES RUNNING TELLUS SERVER**

```python
from workflow.scripts.tellus_client import (
    TellusConnectionError,
    TellusAuthenticationError,
    TellusUploadError,
    upload_fingerprint_to_tellus
)

try:
    result = upload_fingerprint_to_tellus(api, expid, fingerprint_data)
    print(f"Success: {result['status']}")
except TellusConnectionError:
    print("Cannot reach Tellus server - is it running?")
    print("Check: curl http://localhost:1968/api/v0a3/health")
except TellusAuthenticationError:
    print("Authentication failed - check your API key")
    print("Check: echo $TELLUS_API_KEY")
except TellusUploadError as e:
    print(f"Upload failed: {e}")
    print("Enable debug logging: set tellus.error_handling.log_level: DEBUG")
```

Each exception type indicates a specific problem:
- `TellusConnectionError` - Cannot reach server (wrong URL, server down, firewall)
- `TellusAuthenticationError` - API key missing, invalid, or lacks permissions
- `TellusTimeoutError` - Request took too long (large fingerprint, slow network)
- `TellusValidationError` - Fingerprint data structure is invalid
- `TellusUploadError` - General upload failure (catch-all)

> **Tip:** For detailed troubleshooting steps, see [Troubleshooting Guide](tellus_troubleshooting.md).

## Common Pitfalls

Here are the most common issues new users encounter, with solutions:

### 1. "Cannot connect to Tellus server"

**Symptom:**
```
TellusConnectionError: Cannot connect to Tellus API server at http://localhost:1968/api/v0a3
```

**Common causes:**
- Tellus server is not running
- Wrong server URL in configuration
- Firewall blocking connection

**Solutions:**

Test if server is running:
```bash
curl http://localhost:1968/api/v0a3/health
```

If that fails, check if server process exists:
```bash
ps aux | grep tellus
docker ps | grep tellus
```

Start the server if it's not running:
```bash
# Docker method
docker-compose up -d tellus

# Direct Python method
python -m tellus.server --port 1968
```

> **Tip:** Enable auto-discovery if your server runs on a non-standard port:
> ```yaml
> tellus:
>   discovery:
>     auto_discover: true
>     port_range: [1968, 2000]
> ```

### 2. "Authentication failed"

**Symptom:**
```
TellusAuthenticationError: Authentication failed (HTTP 401)
```

**Common causes:**
- API key not set in environment
- API key is invalid or expired
- Server requires authentication but no key provided

**Solutions:**

Check if API key is set:
```bash
echo $TELLUS_API_KEY
# Should print your key, not empty
```

Set the API key:
```bash
export TELLUS_API_KEY="your-api-key-here"
```

Try without authentication (if server doesn't require it):
```bash
unset TELLUS_API_KEY
python upload_fingerprint.py PI_2284_r1
```

Contact administrator for a new key if expired.

### 3. "Timeout on large files"

**Symptom:**
```
TellusTimeoutError: Request to Tellus API timed out after 30 seconds
```

**Common causes:**
- Fingerprint is very large (>10 MB uncompressed)
- Network is slow
- Server is overloaded

**Solutions:**

Enable compression in configuration:
```yaml
tellus:
  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 1  # Compress anything > 1 MB
```

Increase timeout for slow networks:
```yaml
tellus:
  connection:
    timeout: 120  # 2 minutes instead of 30 seconds
```

Check your fingerprint size:
```bash
ls -lh fingerprints/PI_2284_r1/fingerprint.yaml
```

If it's very large (>50 MB), consider filtering out unnecessary data.

### 4. "Wrong simulation_id field"

**Symptom:**
Your upload succeeds but you can't find the simulation in Tellus.

**Cause:**
Confusion between terminology - the workflow uses "experiment_id" or "expid", but Tellus API uses "simulation_id" internally.

**Solution:**
The client handles this mapping automatically! Just use your workflow's experiment ID:

```python
# Use your workflow's terminology
expid = "PI_2284_r1"

# Client translates to API's terminology internally
result = upload_fingerprint_to_tellus(client, expid, fingerprint_data)

# Tellus stores it as simulation_id = "PI_2284_r1"
```

When searching in Tellus, use your experiment ID:
```python
sim = api.find_simulation_by_expid("PI_2284_r1")
```

> **Note:** The client code explicitly handles this mapping in `create_simulation()` - see line 1092 of `tellus_client.py`.

### 5. "Works in tests, fails in workflow"

**Symptom:**
Uploads work when you run `upload_fingerprint.py` manually, but fail when called from your Snakemake workflow.

**Common causes:**
- Environment variables not available in Snakemake environment
- Different Python interpreter or virtual environment
- Relative paths don't resolve correctly

**Solutions:**

Pass environment variables to Snakemake:
```bash
snakemake --cores 1 --envvars TELLUS_SERVER_URL TELLUS_API_KEY
```

Use absolute paths in your rule:
```python
rule upload_to_tellus:
    input:
        fingerprint="fingerprints/{expid}/fingerprint.yaml",
        config="config/config.yaml"
    output:
        "telus_uploads/{expid}.done"
    script:
        "scripts/upload_to_tellus.py"
```

Check which Python is running:
```python
# Add to your script
import sys
print(f"Python: {sys.executable}")
print(f"Path: {sys.path}")
```

### 6. "Fingerprint not found"

**Symptom:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'fingerprints/PI_2284_r1/fingerprint.yaml'
```

**Cause:**
You're trying to upload a fingerprint that doesn't exist yet.

**Solution:**

List available fingerprints:
```bash
ls fingerprints/
```

Generate a fingerprint first:
```bash
# Run your workflow's discovery step
snakemake discover_all --cores 1

# Or target a specific experiment
snakemake fingerprints/PI_2284_r1/fingerprint.yaml --cores 1
```

Check the correct path structure:
```
fingerprints/
  PI_2284_r1/
    fingerprint.yaml
    metadata.yaml
```

## Next Steps

Now that you've uploaded your first fingerprint, here's where to go next:

### Learn More About Configuration

The [Tellus Usage Guide](tellus_usage.md) covers:
- Advanced configuration options (timeouts, retries, compression)
- Environment variable overrides
- Auto-discovery settings
- Error handling modes
- Production deployment patterns

**Read this if:** You need to configure Tellus for different environments (dev, staging, production) or customize timeout/retry behavior.

### Understand the Architecture

The [Tellus Integration Guide](tellus_integration.md) explains:
- How the Tellus client is structured
- What data structures are used (DTOs)
- How authentication works
- Configuration precedence rules
- API client design patterns

**Read this if:** You want to understand how the integration works internally or need to extend the client with custom functionality.

### Troubleshoot Issues

The [Troubleshooting Guide](tellus_troubleshooting.md) provides:
- Diagnostic procedures for common errors
- Connection and authentication troubleshooting
- Timeout and performance optimization
- Configuration validation steps
- Debug logging instructions

**Read this if:** You're encountering errors and need detailed debugging steps.

### API Reference

The [API Documentation](../api/tellus_client.md) contains:
- Complete method signatures and parameters
- All available configuration options
- Exception types and handling
- Code examples for each API operation
- Type hints and return values

**Read this if:** You're writing custom scripts or integrating Tellus into other tools.

## Summary

You've learned:
- How to configure the Tellus client with minimal settings
- How to upload a fingerprint in 5 simple steps
- What happens during the upload process (7 internal steps)
- How to handle common errors and pitfalls
- Where to learn more about advanced features

**Key takeaways:**
1. Minimal config needs just 2 lines: `enabled: true` and `server_url`
2. Environment variables override config files (useful for CI/CD)
3. Uploads are idempotent - safe to run multiple times
4. Large fingerprints are automatically compressed
5. Errors provide actionable troubleshooting steps

**Quick reference:**

Minimal configuration:
```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

Minimal upload script:
```python
from workflow.scripts.tellus_client import (
    load_tellus_config, create_client_from_config, upload_fingerprint_to_tellus
)
config = load_tellus_config(snakemake_config)
api = create_client_from_config(config)
result = upload_fingerprint_to_tellus(api, expid, fingerprint_data)
```

Test connectivity:
```bash
curl http://localhost:1968/api/v0a3/health
```

**Need help?** Check the [Troubleshooting Guide](tellus_troubleshooting.md) or open an issue on GitHub with your error message and configuration (redact sensitive info).

## Related Documentation

- **Configuration:** [Tellus Usage Guide](tellus_usage.md) - Advanced settings and environment variables
- **Architecture:** [Tellus Integration Guide](tellus_integration.md) - How Tellus integrates with the workflow
- **Troubleshooting:** [Troubleshooting Guide](tellus_troubleshooting.md) - Error solutions and debugging
- **API Details:** [API Reference](../api/tellus_client.md) - Complete method documentation
