# Tellus Integration Troubleshooting Guide

This guide helps you diagnose and resolve common issues when integrating with the Tellus fingerprinting API.

## Table of Contents

- [Quick Diagnostics](#quick-diagnostics)
- [Connection Errors](#connection-errors)
- [Authentication Errors](#authentication-errors)
- [Timeout Errors](#timeout-errors)
- [Upload Errors](#upload-errors)
- [Server Errors](#server-errors)
- [Configuration Issues](#configuration-issues)
- [Enabling Debug Logging](#enabling-debug-logging)
- [Health Check Procedures](#health-check-procedures)

## Quick Diagnostics

### Error Diagnosis Flowchart

Use this decision tree to quickly diagnose and resolve Tellus integration errors. Start with the error type (exception class name), follow the diagnostic questions, and apply the recommended solution. Each path leads to specific fixes or documentation references. Enable DEBUG logging (`log_level: DEBUG`) before following the tree to see detailed error context.

```{mermaid}
flowchart TD
    Start([Error Occurred<br/>Check exception type]) --> Check1

    Check1{What error type?}

    Check1 -->|TellusConnectionError| Connect[Connection Error<br/>Cannot reach server]
    Check1 -->|TellusAuthenticationError| Auth[Authentication Error<br/>Invalid or missing credentials]
    Check1 -->|TellusTimeoutError| Timeout[Timeout Error<br/>Request exceeded time limit]
    Check1 -->|TellusValidationError| Validate[Validation Error<br/>Invalid data format]
    Check1 -->|TellusUploadError| Upload[Upload Error<br/>Fingerprint upload failed]
    Check1 -->|Other| Other[Other Error<br/>Unexpected exception]

    Connect --> ConnectCheck1{Is Tellus<br/>server running?}
    ConnectCheck1 -->|No| ConnectFix1[Fix: Start Tellus server<br/>tellus server start --port 1968<br/>or docker start tellus-server]
    ConnectCheck1 -->|Yes| ConnectCheck2{Is server URL<br/>correct in config?}
    ConnectCheck2 -->|No| ConnectFix2[Fix: Correct server_url<br/>config file or TELLUS_SERVER_URL<br/>See: Configuration Precedence]
    ConnectCheck2 -->|Yes| ConnectFix3[Fix: Check network/firewall<br/>Test: curl http://SERVER/health<br/>See: Connection Errors section]

    Auth --> AuthCheck1{Is TELLUS_API_KEY<br/>environment var set?}
    AuthCheck1 -->|No| AuthSet[Fix: Set API key<br/>export TELLUS_API_KEY=your-key<br/>See: Authentication Errors]
    AuthCheck1 -->|Yes| AuthValid[Fix: Verify key is valid<br/>Contact admin for new key]

    Timeout --> TimeoutCheck1{Is network<br/>slow or unstable?}
    TimeoutCheck1 -->|Yes| TimeoutFix1[Fix: Increase timeout<br/>config: connection.timeout: 60<br/>or TELLUS_TIMEOUT=60]
    TimeoutCheck1 -->|No| TimeoutCheck2{Is fingerprint<br/>very large? >5MB?}
    TimeoutCheck2 -->|Yes| TimeoutFix2[Fix: Enable compression<br/>config: upload.compress: true<br/>compression_threshold_mb: 1]
    TimeoutCheck2 -->|No| TimeoutFix3[Fix: Check server load<br/>Monitor server resources<br/>See: Timeout Errors section]

    Validate --> ValidateFix1[Fix: Check fingerprint structure<br/>Verify required fields present<br/>Enable DEBUG logging<br/>See: API Reference for schema]

    Upload --> UploadFix1[Fix: Enable debug logging<br/>config: log_level: DEBUG<br/>Check detailed upload steps<br/>See: Upload Errors section]

    Other --> OtherFix1[Fix: Enable debug logging<br/>Check server logs<br/>Collect error traceback<br/>Open GitHub issue with details]

    ConnectFix1 --> EndCheck[Problem<br/>Resolved?]
    ConnectFix2 --> EndCheck
    ConnectFix3 --> EndCheck
    AuthSet --> EndCheck
    AuthValid --> EndCheck
    TimeoutFix1 --> EndCheck
    TimeoutFix2 --> EndCheck
    TimeoutFix3 --> EndCheck
    ValidateFix1 --> EndCheck
    UploadFix1 --> EndCheck
    OtherFix1 --> EndCheck

    EndCheck{Fixed?}
    EndCheck -->|Yes| Success([Success!<br/>Upload works now])
    EndCheck -->|No| Escalate[Escalate to support<br/>Provide DEBUG logs<br/>Configuration details<br/>Error traceback]
    Escalate --> SupportDocs[See: Getting Help section]

    style Check1 fill:#fff3cd,stroke:#ffc107,stroke-width:3px
    style Connect fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Auth fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Timeout fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    style Validate fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    style Upload fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    style Other fill:#f8d7da,stroke:#dc3545,stroke-width:2px
    style Success fill:#d4edda,stroke:#28a745,stroke-width:3px
    style Escalate fill:#cfe2ff,stroke:#0d6efd,stroke-width:2px
```

**How to use this decision tree:**

1. **Identify error type**: Look at the exception class name in your traceback (e.g., `TellusConnectionError`, `TellusAuthenticationError`).

2. **Follow the path**: Answer yes/no questions based on your environment and configuration.

3. **Apply the fix**: Each solution box includes:
   - Specific configuration change or command to run
   - Environment variable to set (if applicable)
   - Documentation reference for more details

4. **Verify resolution**: After applying a fix, re-run the upload. If it succeeds, you're done. If not, enable DEBUG logging and check the detailed output.

5. **Escalate if needed**: If all solutions fail, collect DEBUG logs, configuration details, and error tracebacks, then consult the [Getting Help](#getting-help) section.

**Common patterns:**
- **Red nodes** (Connection, Auth, Other): Severe errors requiring immediate attention
- **Yellow nodes** (Timeout, Validation, Upload): Issues that might resolve with configuration changes
- **Green node** (Success): Upload working correctly
- **Blue node** (Escalate): Need additional support

Most issues fall into Connection or Authentication categories and can be resolved in under 5 minutes using the Quick Diagnostics tests.

Before diving into specific issues, run these quick checks:

### 1. Verify Server is Running

```bash
# Check if Tellus server is accessible
curl http://localhost:1968/api/v0a3/health

# Expected response:
# {"status": "ok", "version": "0.3.0"}
```

### 2. Check Configuration

```bash
# View your Tellus configuration
cat config/config.yaml | grep -A 20 "tellus:"

# Check environment variables
echo $TELLUS_SERVER_URL
echo $TELLUS_API_KEY
```

### 3. Test Basic Connectivity

```bash
# Ping the server host
ping localhost

# Check port accessibility
nc -zv localhost 1968
```

## Connection Errors

### Symptom

```
TellusConnectionError: Cannot connect to Tellus API server at http://localhost:1968/api/v0a3
```

### Common Causes

1. **Tellus server is not running**
2. **Incorrect server URL**
3. **Network/firewall blocking connection**
4. **Server running on different port**

### Solutions

#### Solution 1: Start the Tellus Server

```bash
# Check if server is running
ps aux | grep tellus

# Start the server (example - adjust for your setup)
tellus server start --port 1968

# Or using Docker
docker start tellus-server
```

#### Solution 2: Verify Server URL

Check your configuration matches the actual server location:

**In config.yaml:**
```yaml
tellus:
  server_url: "http://localhost:1968/api/v0a3"  # Must match server
```

**Or via environment:**
```bash
export TELLUS_SERVER_URL="http://localhost:1968/api/v0a3"
```

#### Solution 3: Use Auto-Discovery

If the server is running on a non-standard port:

```yaml
tellus:
  discovery:
    auto_discover: true
    port_range: [1968, 2000]  # Scan this range
```

#### Solution 4: Check Firewall

```bash
# On Linux
sudo iptables -L | grep 1968

# On macOS
sudo pfctl -s rules | grep 1968

# Temporarily disable firewall for testing (macOS)
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate off
```

#### Solution 5: Test Remote Server

If connecting to a remote Tellus server:

```bash
# Test connectivity
telnet your-server.com 1968

# Or with curl
curl http://your-server.com:1968/api/v0a3/health
```

## Authentication Errors

### Symptom

```
TellusAuthenticationError: Authentication failed (HTTP 401)
```

or

```
TellusAuthenticationError: Permission denied (HTTP 403)
```

### Common Causes

1. **Missing API key** (not set in environment)
2. **Invalid or expired API key**
3. **API key lacks required permissions**
4. **Server authentication disabled but client sends key**

### Solutions

#### Solution 1: Set API Key

```bash
# Set the environment variable
export TELLUS_API_KEY="your-api-key-here"

# Verify it's set
echo $TELLUS_API_KEY

# Run your workflow
snakemake --cores 1
```

#### Solution 2: Generate New API Key

Contact your Tellus server administrator to:
- Generate a new API key
- Verify the key has 'write' permissions
- Check the key hasn't expired

#### Solution 3: Test Without Authentication

If your server doesn't require authentication:

```bash
# Temporarily unset the API key
unset TELLUS_API_KEY

# Run workflow
snakemake --cores 1
```

#### Solution 4: Verify Key Configuration

Check the environment variable name matches your config:

```yaml
tellus:
  authentication:
    api_key_env_var: "TELLUS_API_KEY"  # Must match your export
```

## Timeout Errors

### Symptom

```
TellusTimeoutError: Request to Tellus API timed out after 30 seconds
```

### Common Causes

1. **Server is overloaded or slow to respond**
2. **Network latency is high**
3. **Large fingerprint upload taking too long**
4. **Server processing complex query**

### Solutions

#### Solution 1: Increase Timeout

In `config.yaml`:

```yaml
tellus:
  connection:
    timeout: 60  # Increase from default 30 seconds
```

Or via environment:

```bash
export TELLUS_TIMEOUT=60
```

#### Solution 2: Enable Compression

For large fingerprints:

```yaml
tellus:
  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 1  # Compress if > 1 MB
```

#### Solution 3: Check Server Load

```bash
# Check server health
curl http://localhost:1968/api/v0a3/health

# Monitor server logs
tail -f /var/log/tellus/server.log

# Check system resources
top  # Look for tellus process CPU/memory usage
```

#### Solution 4: Test Network Latency

```bash
# Ping server
ping -c 10 localhost

# For remote servers
ping -c 10 your-server.com

# Check network route
traceroute your-server.com
```

## Upload Errors

### Symptom

```
TellusUploadError: Failed to upload fingerprint for experiment 'PI_2284_r1'
```

### Common Causes

1. **Connection issues** (see Connection Errors)
2. **Authentication issues** (see Authentication Errors)
3. **Invalid fingerprint data**
4. **Server validation errors**

### Solutions

#### Solution 1: Verify Fingerprint Data

Check that the fingerprint file is valid JSON:

```bash
# Validate JSON syntax
python -c "import json; json.load(open('fingerprint.json'))"

# Check file size
ls -lh fingerprint.json
```

#### Solution 2: Enable Debug Logging

In `config.yaml`:

```yaml
tellus:
  error_handling:
    log_level: "DEBUG"  # Show detailed upload progress
```

This will show each step of the upload process:
- Step 1/7: Preparing metadata
- Step 2/7: Finding/creating simulation
- Step 3/7: Serializing fingerprint
- Step 4/7: Compressing (if enabled)
- Step 5/7: Uploading 'fingerprint_latest'
- Step 6/7: Uploading timestamped snapshot
- Step 7/7: Uploading metrics

#### Solution 3: Check Server Validation

Look for validation errors in the error message:

```
HTTP 422: Unprocessable Entity
Detail: {"field": "simulation_id", "error": "required"}
```

Fix by ensuring required fields are present in your fingerprint data.

#### Solution 4: Test with Minimal Fingerprint

Create a minimal test fingerprint:

```python
import json

minimal_fp = {
    "experiment_id": "TEST_001",
    "workflow_config": {"model": "test"},
    "files": [],
    "status": "completed"
}

with open('test_fingerprint.json', 'w') as f:
    json.dump(minimal_fp, f)
```

Try uploading this to isolate the issue.

## Server Errors

### Symptom

```
TellusConnectionError: Tellus API server error (HTTP 500)
```

### Common Causes

1. **Server internal error or crash**
2. **Database connection issues**
3. **Server misconfiguration**
4. **Resource exhaustion (memory/disk)**

### Solutions

#### Solution 1: Check Server Logs

```bash
# View server logs
tail -100 /var/log/tellus/server.log

# Or if running in Docker
docker logs tellus-server --tail 100

# Look for Python tracebacks or database errors
```

#### Solution 2: Verify Database Connection

```bash
# If using PostgreSQL
psql -h localhost -U tellus -d tellus_db -c "SELECT version();"

# If using SQLite
sqlite3 /path/to/tellus.db ".tables"
```

#### Solution 3: Check Server Resources

```bash
# Check disk space
df -h

# Check memory
free -h

# Check if server process is running
ps aux | grep tellus

# Restart server if needed
sudo systemctl restart tellus
# or
docker restart tellus-server
```

#### Solution 4: Contact Administrator

For persistent server errors:
1. Collect error logs
2. Note the exact timestamp of error
3. Document what operation was being performed
4. Contact your Tellus server administrator

## Configuration Issues

### Invalid Timeout Value

**Error:**
```
Invalid timeout value: 500. Must be integer between 1 and 300 seconds.
```

**Fix:**
```yaml
tellus:
  connection:
    timeout: 30  # Must be 1-300
```

### Invalid Retry Attempts

**Error:**
```
Invalid retry_attempts value: 20. Must be integer between 1 and 10.
```

**Fix:**
```yaml
tellus:
  connection:
    retry_attempts: 3  # Must be 1-10
```

### Invalid Port Range

**Error:**
```
Invalid port_range: [2000, 1968]. Must be [start, end] where 1 <= start < end <= 65535.
```

**Fix:**
```yaml
tellus:
  discovery:
    port_range: [1968, 2000]  # start < end
```

### Invalid Log Level

**Error:**
```
Invalid log_level: TRACE. Must be one of: DEBUG, INFO, WARNING, ERROR.
```

**Fix:**
```yaml
tellus:
  error_handling:
    log_level: "DEBUG"  # Must be DEBUG/INFO/WARNING/ERROR
```

### Invalid Upload Mode

**Error:**
```
Invalid upload_mode: delta. Must be one of: incremental, full.
```

**Fix:**
```yaml
tellus:
  upload:
    upload_mode: "incremental"  # or "full"
```

## Enabling Debug Logging

To get detailed information about what's happening:

### Method 1: Configuration File

In `config/config.yaml`:

```yaml
tellus:
  error_handling:
    log_level: "DEBUG"
```

### Method 2: Environment Variable

```bash
export TELLUS_LOG_LEVEL=DEBUG
snakemake --cores 1
```

### What You'll See

With DEBUG logging enabled, you'll see:

```
DEBUG: Using default Tellus server URL: http://localhost:1968/api/v0a3
DEBUG: Using API key from environment variable: TELLUS_API_KEY
DEBUG: Step 1/7: Preparing metadata from fingerprint
DEBUG: Step 2/7: Finding or creating simulation
DEBUG: Found existing simulation 'PI_2284_r1'
DEBUG: Step 3/7: Serializing fingerprint to JSON
DEBUG: Fingerprint serialized: 1,234,567 bytes (1.18 MB)
DEBUG: Step 4/7: Checking compression requirements
INFO:  Compressing fingerprint (1.18 MB)...
INFO:  Compression complete: 1.18 MB -> 0.23 MB (80.5% reduction)
INFO:  Step 5/7: Uploading 'fingerprint_latest' attribute...
DEBUG: 'fingerprint_latest' upload complete
INFO:  Step 6/7: Uploading timestamped snapshot...
DEBUG: Timestamped snapshot 'fingerprint_20251007_120000' upload complete
INFO:  Step 7/7: Uploading fingerprint metrics...
DEBUG: Uploading 12 metrics as individual attributes
DEBUG: Metrics upload complete
INFO:  Fingerprint upload complete for 'PI_2284_r1' - Size: 1.18 MB, Compressed: True, Metrics: 12
```

## Health Check Procedures

### Basic Health Check

```bash
curl http://localhost:1968/api/v0a3/health
```

Expected response:
```json
{
  "status": "ok",
  "version": "0.3.0",
  "database": "connected"
}
```

### Full Integration Test

Create a test script `test_tellus_integration.sh`:

```bash
#!/bin/bash
set -e

echo "=== Tellus Integration Test ==="

# 1. Check server health
echo "1. Checking server health..."
curl -f http://localhost:1968/api/v0a3/health || {
    echo "ERROR: Server health check failed"
    exit 1
}
echo "OK"

# 2. Check authentication (if enabled)
if [ -n "$TELLUS_API_KEY" ]; then
    echo "2. Testing authentication..."
    curl -f -H "Authorization: Bearer $TELLUS_API_KEY" \
         http://localhost:1968/api/v0a3/simulations/?page=1&page_size=1 || {
        echo "ERROR: Authentication failed"
        exit 1
    }
    echo "OK"
fi

# 3. Test simulation creation
echo "3. Testing simulation creation..."
curl -f -X POST \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TELLUS_API_KEY" \
     -d '{"simulation_id":"TEST_001","model_id":"test"}' \
     http://localhost:1968/api/v0a3/simulations/ || {
    echo "ERROR: Simulation creation failed"
    exit 1
}
echo "OK"

echo "=== All tests passed ==="
```

Run with:
```bash
chmod +x test_tellus_integration.sh
./test_tellus_integration.sh
```

## Configuration Checklist

Use this checklist to verify your Tellus configuration:

- [ ] Server URL is correct and accessible
- [ ] API key is set (if required)
- [ ] Timeout is appropriate for your network (30-60s typical)
- [ ] Retry attempts are reasonable (3 is recommended)
- [ ] Compression is enabled for large fingerprints
- [ ] Log level is set appropriately (WARNING for production, DEBUG for troubleshooting)
- [ ] Error handling mode matches your needs (fail_on_error: false for graceful degradation)

### Minimal Working Configuration

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"

  connection:
    timeout: 30
    retry_attempts: 3
    verify_ssl: true

  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 1

  error_handling:
    fail_on_error: false  # Don't break workflow on Tellus errors
    log_level: "WARNING"
```

### Testing Configuration

For testing and development:

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"

  connection:
    timeout: 10  # Fail fast
    retry_attempts: 1  # Don't waste time retrying
    verify_ssl: false  # If using self-signed certs

  discovery:
    auto_discover: true  # Find server automatically
    port_range: [1968, 2000]

  error_handling:
    fail_on_error: true  # Fail immediately on errors
    log_level: "DEBUG"  # Show all details
```

## Getting Help

If you've tried these troubleshooting steps and still have issues:

### 1. Gather Information

Collect:
- Full error message and traceback
- Your `config.yaml` Tellus section
- Server URL and version
- Network environment (local/remote, VPN, etc.)
- Recent changes to configuration

### 2. Check Documentation

- [Tellus Integration Guide](tellus_integration.md)
- [Tellus Usage Examples](tellus_usage.md)
- [Configuration Reference](../design/tellus_error_handling_architecture.md)

### 3. Report Issues

Open an issue with:
- Description of the problem
- Steps to reproduce
- Error messages (with DEBUG logging)
- Configuration (redact sensitive info)
- Expected vs. actual behavior

See: [Contributing Guide](contributing.md#reporting-bugs)

## Common Error Patterns

### Pattern 1: Intermittent Connection Failures

**Symptoms:** Sometimes works, sometimes fails

**Likely cause:** Network instability or server load

**Solution:** Increase retry attempts and retry delay:
```yaml
tellus:
  connection:
    retry_attempts: 5
    retry_delay: 2.0
    retry_backoff: 2.0
```

### Pattern 2: First Upload Succeeds, Subsequent Fail

**Symptoms:** Initial upload works, then failures

**Likely cause:** Resource leak or session timeout

**Solution:** Ensure proper client cleanup, check server logs

### Pattern 3: Large Fingerprints Timeout

**Symptoms:** Small fingerprints upload fine, large ones timeout

**Likely cause:** Upload size exceeds timeout window

**Solution:** Enable compression and increase timeout:
```yaml
tellus:
  upload:
    compress_large_fingerprints: true
    compression_threshold_mb: 0.5  # Compress anything > 500KB
  connection:
    timeout: 120  # 2 minutes for large uploads
```

### Pattern 4: Works Locally, Fails in CI/HPC

**Symptoms:** Development environment works, production fails

**Likely cause:** Firewall, network policies, or environment variables

**Solution:**
- Check network connectivity from production environment
- Verify environment variables are set in production
- Test with `curl` from production environment
- Check for HTTP proxy requirements

## Advanced Debugging

### Enable HTTP Request Logging

To see all HTTP requests/responses:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpx").setLevel(logging.DEBUG)
```

### Use tcpdump to Inspect Traffic

```bash
# Capture traffic to port 1968
sudo tcpdump -i any -nn -X port 1968

# Save to file for analysis
sudo tcpdump -i any -nn -X port 1968 -w tellus_traffic.pcap
```

### Test with curl

Replicate the client's requests manually:

```bash
# Health check
curl -v http://localhost:1968/api/v0a3/health

# Create simulation
curl -v -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TELLUS_API_KEY" \
  -d '{"simulation_id":"TEST","model_id":"test"}' \
  http://localhost:1968/api/v0a3/simulations/

# Search for simulation
curl -v "http://localhost:1968/api/v0a3/simulations/?search=TEST"
```

## Performance Optimization

If uploads are slow but working:

1. **Enable compression** for large fingerprints
2. **Increase timeout** to avoid false timeouts
3. **Reduce retry attempts** to fail faster
4. **Use incremental mode** to upload only changes
5. **Check network bandwidth** between client and server
6. **Monitor server resources** (CPU, memory, disk I/O)

## Summary

Most Tellus integration issues fall into these categories:

1. **Connection** - Server not running or unreachable
2. **Authentication** - Missing or invalid API key
3. **Configuration** - Invalid settings in config.yaml
4. **Network** - Firewall, proxy, or latency issues
5. **Server** - Server errors or resource exhaustion

Follow the diagnostic steps in order, and enable DEBUG logging for detailed insight into what's happening.

For persistent issues, gather logs and configuration details, then consult the documentation or open an issue.

## Related Documentation

- [Quick Start Guide](tellus_quickstart.md) - Get started in 5 minutes
- [Integration Guide](tellus_integration.md) - Architecture and concepts
- [Usage Guide](tellus_usage.md) - Advanced configuration options
- [API Reference](../api/tellus_client.md) - Complete method documentation
