# Configuration Quick Reference Card

**Quick reference for Tellus fingerprinting configuration**
**See CONFIGURATION_SCHEMA_DESIGN.md for full details**

---

## Minimal Configuration

```yaml
# Absolute minimum to run
experiments:
  my_experiment:
    workflow_system: "esm-tools"
    path: ".."

output_dir: "fingerprints"
enable_remote_deployment: false
```

---

## Configuration Precedence (Highest to Lowest)

```
1. Environment Variables (TELLUS_*)
2. tellus.server_url (structured config)
3. tellus.api_url (alternative key)
4. tellus_api_url (legacy flat key)
5. Default values
```

---

## Environment Variables

| Variable | Overrides | Type | Example |
|----------|-----------|------|---------|
| `TELLUS_ENABLED` | `tellus.enabled` | bool | `export TELLUS_ENABLED=true` |
| `TELLUS_SERVER_URL` | `tellus.server_url` | str | `export TELLUS_SERVER_URL="https://tellus.example.com/api/v1"` |
| `TELLUS_API_KEY` | Used for auth | str | `export TELLUS_API_KEY="sk-123"` |
| `TELLUS_TIMEOUT` | `tellus.connection.timeout` | int | `export TELLUS_TIMEOUT=60` |
| `TELLUS_VERIFY_SSL` | `tellus.connection.verify_ssl` | bool | `export TELLUS_VERIFY_SSL=false` |

---

## Quick Configs by Use Case

### Local Development

```yaml
experiments:
  test:
    workflow_system: "esm-tools"
    path: "../experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
  connection:
    verify_ssl: false
    timeout: 10
  discovery:
    auto_discover: true
  error_handling:
    fail_on_error: true
    log_level: "DEBUG"
```

### HPC Production

```yaml
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."
    description: "Production run"

output_dir: "fingerprints"
enable_remote_deployment: false

tellus:
  enabled: true
  server_url: "https://tellus.dkrz.de/api/v1"
  authentication:
    api_key_env_var: "TELLUS_API_KEY"
  connection:
    timeout: 30
    retry_attempts: 5
    verify_ssl: true
  upload:
    compress_large_fingerprints: true
    upload_mode: "incremental"
  error_handling:
    fail_on_error: false
    log_level: "WARNING"
    fallback_to_local: true
```

---

## Key Parameters Quick Lookup

### Core Settings

| Parameter | Required | Default | Notes |
|-----------|----------|---------|-------|
| `experiments` | YES | - | Dictionary of experiments |
| `output_dir` | YES | - | Where to save fingerprints |
| `enable_remote_deployment` | YES | - | MUST be `false` |
| `tellus.enabled` | NO | `false` | Master switch |
| `tellus.server_url` | YES* | `"http://localhost:1968/api/v0a3"` | *When enabled=true |

### Connection Tuning

| Parameter | Default | Range | Use When |
|-----------|---------|-------|----------|
| `timeout` | `30` | 1-300 | Adjust for slow networks |
| `retry_attempts` | `3` | 1-10 | More for unreliable networks |
| `retry_delay` | `1.0` | 0.1-60.0 | Initial wait before retry |
| `verify_ssl` | `true` | bool | `false` only for local dev |

### Upload Behavior

| Parameter | Default | Notes |
|-----------|---------|-------|
| `compress_large_fingerprints` | `true` | Compress if > threshold |
| `compression_threshold_mb` | `1` | Size threshold in MB |
| `upload_mode` | `"incremental"` | `"incremental"` or `"full"` |
| `fingerprint_history_limit` | `10` | Keep last N (0=unlimited) |

### Error Handling

| Parameter | Default | Behavior |
|-----------|---------|----------|
| `fail_on_error` | `false` | If true, halt workflow on errors |
| `log_level` | `"WARNING"` | DEBUG/INFO/WARNING/ERROR |
| `retry_on_network_error` | `true` | Retry network failures |
| `fallback_to_local` | `true` | Save locally if upload fails |

---

## Legacy Keys (Deprecated)

| Old Key | New Key | Status |
|---------|---------|--------|
| `tellus_api_url` | `tellus.server_url` | Supported with warning |
| `tellus_enabled` | `tellus.enabled` | Supported with warning |

### Migration

```bash
# Automatic (shows warnings)
# Just use old keys - system auto-converts

# Manual (recommended)
# Update config.yaml:
tellus:
  enabled: true              # was: tellus_enabled
  server_url: "http://..."   # was: tellus_api_url
```

---

## Validation Quick Check

```python
# Python validation
from workflow.scripts.config_loader import ConfigLoader

loader = ConfigLoader()
config, warnings = loader.load_and_validate(Path("config/config.yaml"))

# Command line validation (future)
# snakemake validate_config
```

---

## Common Issues

### Issue: "Missing required field 'server_url'"

**When enabled=true, must provide server_url**

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"  # ADD THIS
```

### Issue: "enable_remote_deployment must be false"

**This feature is not implemented**

```yaml
enable_remote_deployment: false  # MUST be false
```

### Issue: "Experiment path does not exist"

**Warning only - check path is correct**

```yaml
experiments:
  my_exp:
    path: "/correct/path/to/experiment"  # Fix path
```

---

## Default Values by Environment

### Local Development

- `verify_ssl: false` (allow self-signed)
- `auto_discover: true` (find local server)
- `fail_on_error: true` (fail fast)
- `log_level: "DEBUG"` (verbose)

### HPC Production

- `verify_ssl: true` (security)
- `auto_discover: false` (explicit config)
- `fail_on_error: false` (log warnings)
- `log_level: "WARNING"` (less verbose)

---

## Integration with Other Components

### For Agent 1 (API Client)

Client needs:
- `tellus.server_url` - API endpoint
- `tellus.authentication.api_key_env_var` - Auth key location
- `tellus.connection.*` - Connection params

### For Agent 2 (Error Handling)

Error handler needs:
- `tellus.error_handling.fail_on_error` - Halt on error?
- `tellus.error_handling.log_level` - Verbosity
- `tellus.error_handling.fallback_to_local` - Save locally?

---

## See Also

- **CONFIGURATION_SCHEMA_DESIGN.md** - Complete specification
- **docs/guides/quick_start.md** - Getting started
- **docs/guides/tellus_integration.md** - Tellus integration guide
- **ARCHITECTURAL_GAP_ANALYSIS.md** - Implementation status
