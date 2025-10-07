# Tellus Configuration Usage Examples

This document provides practical examples of using the Tellus configuration loading and validation functions implemented in `workflow/scripts/tellus_client.py`.

## Table of Contents

1. [Basic Usage](#basic-usage)
2. [Configuration Loading](#configuration-loading)
3. [URL Resolution](#url-resolution)
4. [API Key Resolution](#api-key-resolution)
5. [Configuration Validation](#configuration-validation)
6. [Complete Workflow Example](#complete-workflow-example)

---

## Basic Usage

### Loading Minimal Configuration

```python
from workflow.scripts.tellus_client import load_tellus_config, validate_tellus_config

# Minimal Snakemake config (Tellus disabled by default)
config = {}

# Load with defaults
tellus_config = load_tellus_config(config)

# Validate
errors = validate_tellus_config(tellus_config)
if errors:
    for error in errors:
        print(f"ERROR: {error}")
else:
    print("Configuration is valid!")

# Access configuration values
print(f"Enabled: {tellus_config['enabled']}")  # False
print(f"Server URL: {tellus_config['server_url']}")  # http://localhost:1968/api/v0a3
print(f"Timeout: {tellus_config['connection']['timeout']}")  # 30
```

### Loading Structured Configuration

```python
from workflow.scripts.tellus_client import load_tellus_config

# Structured Snakemake config (preferred format)
config = {
    "tellus": {
        "enabled": True,
        "server_url": "https://tellus.example.com/api/v1",
        "connection": {
            "timeout": 60,
            "retry_attempts": 5
        },
        "error_handling": {
            "log_level": "DEBUG",
            "fail_on_error": False
        }
    }
}

tellus_config = load_tellus_config(config)
print(f"Server URL: {tellus_config['server_url']}")
print(f"Timeout: {tellus_config['connection']['timeout']}")
print(f"Log Level: {tellus_config['error_handling']['log_level']}")
```

---

## Configuration Loading

### Example 1: Legacy Flat Configuration

```python
from workflow.scripts.tellus_client import load_tellus_config

# Legacy flat configuration (still supported)
config = {
    "tellus_api_url": "http://legacy.example.com/api",
    "tellus_enabled": True
}

tellus_config = load_tellus_config(config)

# Automatically normalized to structured format
assert tellus_config["enabled"] == True
assert tellus_config["server_url"] == "http://legacy.example.com/api"
```

### Example 2: Partial Configuration with Defaults

```python
from workflow.scripts.tellus_client import load_tellus_config

# Only specify what you need to override
config = {
    "tellus": {
        "enabled": True,
        "server_url": "https://my-server.com/api"
    }
}

tellus_config = load_tellus_config(config)

# All other values use defaults
assert tellus_config["connection"]["timeout"] == 30
assert tellus_config["connection"]["retry_attempts"] == 3
assert tellus_config["upload"]["compress_large_fingerprints"] == True
```

### Example 3: Deep Merge Behavior

```python
from workflow.scripts.tellus_client import load_tellus_config

# Override only specific nested values
config = {
    "tellus": {
        "enabled": True,
        "server_url": "https://example.com/api",
        "connection": {
            "timeout": 90  # Override only timeout
            # retry_attempts will use default (3)
        }
    }
}

tellus_config = load_tellus_config(config)

assert tellus_config["connection"]["timeout"] == 90  # Overridden
assert tellus_config["connection"]["retry_attempts"] == 3  # Default
assert tellus_config["connection"]["verify_ssl"] == True  # Default
```

---

## URL Resolution

### Example 1: Precedence Order

```python
from workflow.scripts.tellus_client import resolve_server_url
import os

# Level 1: Environment variable (highest priority)
os.environ["TELLUS_SERVER_URL"] = "https://env.example.com/api"
config = {
    "tellus": {
        "server_url": "https://config.example.com/api"
    }
}
url = resolve_server_url(config)
assert url == "https://env.example.com/api"  # ENV wins
del os.environ["TELLUS_SERVER_URL"]

# Level 2: Preferred structured key
config = {
    "tellus": {
        "server_url": "https://preferred.example.com/api",
        "api_url": "https://alternative.example.com/api"
    }
}
url = resolve_server_url(config)
assert url == "https://preferred.example.com/api"  # server_url wins

# Level 3: Alternative structured key
config = {
    "tellus": {
        "api_url": "https://alternative.example.com/api"
    }
}
url = resolve_server_url(config)
assert url == "https://alternative.example.com/api"

# Level 4: Legacy flat key
config = {
    "tellus_api_url": "https://legacy.example.com/api"
}
url = resolve_server_url(config)
assert url == "https://legacy.example.com/api"

# Level 5: Default
config = {}
url = resolve_server_url(config)
assert url == "http://localhost:1968/api/v0a3"
```

### Example 2: Environment Variable Override

```python
from workflow.scripts.tellus_client import load_tellus_config
import os

# Set environment variable
os.environ["TELLUS_SERVER_URL"] = "https://production.example.com/api/v1"

# Config specifies different URL
config = {
    "tellus": {
        "enabled": True,
        "server_url": "https://staging.example.com/api/v1"
    }
}

tellus_config = load_tellus_config(config)

# Environment variable takes precedence
assert tellus_config["server_url"] == "https://production.example.com/api/v1"

# Clean up
del os.environ["TELLUS_SERVER_URL"]
```

---

## API Key Resolution

### Example 1: Default Environment Variable

```python
from workflow.scripts.tellus_client import resolve_api_key
import os

# Set API key in default environment variable
os.environ["TELLUS_API_KEY"] = "sk-prod-1234567890"

# Config uses default env var name
config = {
    "authentication": {
        "api_key_env_var": "TELLUS_API_KEY"
    }
}

api_key = resolve_api_key(config)
assert api_key == "sk-prod-1234567890"

# Clean up
del os.environ["TELLUS_API_KEY"]
```

### Example 2: Custom Environment Variable

```python
from workflow.scripts.tellus_client import resolve_api_key
import os

# Use custom environment variable name
os.environ["MY_CUSTOM_TELLUS_KEY"] = "sk-custom-key"

config = {
    "authentication": {
        "api_key_env_var": "MY_CUSTOM_TELLUS_KEY"
    }
}

api_key = resolve_api_key(config)
assert api_key == "sk-custom-key"

# Clean up
del os.environ["MY_CUSTOM_TELLUS_KEY"]
```

### Example 3: Direct API Key (Not Recommended)

```python
from workflow.scripts.tellus_client import resolve_api_key

# Direct API key in config (not recommended for production)
config = {
    "authentication": {
        "api_key": "sk-hardcoded-key"
    }
}

api_key = resolve_api_key(config)
assert api_key == "sk-hardcoded-key"

# NOTE: This is NOT recommended for production!
# Always use environment variables for secrets.
```

### Example 4: No API Key Available

```python
from workflow.scripts.tellus_client import resolve_api_key

# No API key configured or in environment
config = {
    "authentication": {
        "api_key_env_var": "TELLUS_API_KEY"
    }
}

api_key = resolve_api_key(config)
assert api_key is None
```

---

## Configuration Validation

### Example 1: Valid Configuration

```python
from workflow.scripts.tellus_client import validate_tellus_config

config = {
    "enabled": True,
    "server_url": "https://example.com/api",
    "connection": {
        "timeout": 30,
        "retry_attempts": 3
    },
    "error_handling": {
        "log_level": "INFO"
    },
    "upload": {
        "upload_mode": "incremental"
    }
}

errors = validate_tellus_config(config)
assert len(errors) == 0  # No errors
```

### Example 2: Enabled Without URL

```python
from workflow.scripts.tellus_client import validate_tellus_config

config = {
    "enabled": True,  # Enabled but no URL
    "server_url": None
}

errors = validate_tellus_config(config)
assert len(errors) > 0
print(errors[0])
# Output: "Tellus is enabled but no server_url is configured. ..."
```

### Example 3: Invalid Timeout

```python
from workflow.scripts.tellus_client import validate_tellus_config

config = {
    "enabled": False,
    "connection": {
        "timeout": 999  # Out of range (max 300)
    }
}

errors = validate_tellus_config(config)
assert len(errors) > 0
print(errors[0])
# Output: "Invalid timeout value: 999. Must be integer between 1 and 300."
```

### Example 4: Invalid Log Level

```python
from workflow.scripts.tellus_client import validate_tellus_config

config = {
    "enabled": False,
    "connection": {"timeout": 30},
    "error_handling": {
        "log_level": "TRACE"  # Invalid level
    }
}

errors = validate_tellus_config(config)
assert len(errors) > 0
print(errors[0])
# Output: "Invalid log_level: TRACE. Must be one of: DEBUG, INFO, WARNING, ERROR."
```

### Example 5: Multiple Validation Errors

```python
from workflow.scripts.tellus_client import validate_tellus_config

config = {
    "enabled": True,
    "server_url": None,  # Error 1: enabled without URL
    "connection": {
        "timeout": 500  # Error 2: timeout out of range
    },
    "error_handling": {
        "log_level": "INVALID"  # Error 3: invalid log level
    }
}

errors = validate_tellus_config(config)
print(f"Found {len(errors)} errors:")
for error in errors:
    print(f"  - {error}")

# Output:
# Found 3 errors:
#   - Tellus is enabled but no server_url is configured. ...
#   - Invalid timeout value: 500. Must be integer between 1 and 300.
#   - Invalid log_level: INVALID. Must be one of: DEBUG, INFO, WARNING, ERROR.
```

---

## Complete Workflow Example

### Example: Snakemake Integration

```python
# In workflow/Snakefile or a rule script
from workflow.scripts.tellus_client import (
    load_tellus_config,
    validate_tellus_config,
    resolve_api_key
)
import sys

# Load Snakemake config
snakemake_config = {
    "experiments": {
        "PI_2284_r1": {
            "workflow_system": "esm-tools",
            "path": ".."
        }
    },
    "output_dir": "fingerprints",
    "enable_remote_deployment": False,
    "tellus": {
        "enabled": True,
        "server_url": "https://tellus.dkrz.de/api/v1",
        "connection": {
            "timeout": 60,
            "retry_attempts": 5
        },
        "error_handling": {
            "fail_on_error": False,
            "log_level": "INFO"
        }
    }
}

# 1. Load Tellus configuration
tellus_config = load_tellus_config(snakemake_config)

# 2. Validate configuration
errors = validate_tellus_config(tellus_config)
if errors:
    print("Configuration validation failed:")
    for error in errors:
        print(f"  ERROR: {error}")
    sys.exit(1)

# 3. Check if Tellus is enabled
if not tellus_config["enabled"]:
    print("Tellus integration is disabled, skipping upload")
    sys.exit(0)

# 4. Get API key
api_key = resolve_api_key(tellus_config)
if not api_key:
    env_var = tellus_config["authentication"]["api_key_env_var"]
    print(f"WARNING: No API key found in environment variable {env_var}")
    if tellus_config["error_handling"]["fail_on_error"]:
        sys.exit(1)

# 5. Initialize Tellus client (from Agent 1's implementation)
from workflow.scripts.tellus_client import TellusClient

with TellusClient(
    base_url=tellus_config["server_url"],
    api_key=api_key,
    timeout=tellus_config["connection"]["timeout"],
    verify_ssl=tellus_config["connection"]["verify_ssl"]
) as client:
    # Use client for API calls
    print(f"Connected to Tellus at {tellus_config['server_url']}")
    # ... perform operations ...
```

### Example: Environment-Based Configuration

```bash
#!/bin/bash
# Production deployment script

# Set environment-specific configuration
export TELLUS_ENABLED=true
export TELLUS_SERVER_URL="https://tellus.production.com/api/v1"
export TELLUS_API_KEY="sk-prod-secret-key"
export TELLUS_TIMEOUT=90
export TELLUS_VERIFY_SSL=true

# Run Snakemake workflow
# Environment variables will override config file values
snakemake --configfile config/config.yaml --cores 4
```

```python
# In your Snakemake workflow
from workflow.scripts.tellus_client import load_tellus_config

# Config file specifies staging values
config_from_file = {
    "tellus": {
        "enabled": False,  # Will be overridden by TELLUS_ENABLED=true
        "server_url": "https://staging.com/api",  # Will be overridden
        "connection": {
            "timeout": 30  # Will be overridden by TELLUS_TIMEOUT=90
        }
    }
}

# Load with environment overrides
tellus_config = load_tellus_config(config_from_file)

# Environment variables have taken precedence
assert tellus_config["enabled"] == True
assert tellus_config["server_url"] == "https://tellus.production.com/api/v1"
assert tellus_config["connection"]["timeout"] == 90
```

---

## Best Practices

1. **Use Environment Variables for Secrets**
   - Never hardcode API keys in configuration files
   - Always use environment variables (e.g., `TELLUS_API_KEY`)

2. **Validate Early**
   - Validate configuration at workflow startup
   - Fail fast if configuration is invalid

3. **Use Structured Configuration**
   - Prefer `tellus.server_url` over legacy `tellus_api_url`
   - Use nested dictionaries for organization

4. **Environment-Specific Overrides**
   - Use environment variables to override config for different environments
   - Keep base config in files, override via environment

5. **Handle Errors Gracefully**
   - Check validation errors before using configuration
   - Provide clear error messages to users

6. **Document Your Configuration**
   - Comment your config files
   - Reference this document for available options

---

## Environment Variables Reference

| Variable | Type | Maps To | Description |
|----------|------|---------|-------------|
| `TELLUS_ENABLED` | bool | `tellus.enabled` | Enable/disable Tellus integration |
| `TELLUS_SERVER_URL` | str | `tellus.server_url` | API server URL (highest priority) |
| `TELLUS_API_URL` | str | `tellus.api_url` | Alternative API URL |
| `TELLUS_API_KEY` | str | Used for auth | API authentication key |
| `TELLUS_TIMEOUT` | int | `tellus.connection.timeout` | Request timeout (seconds) |
| `TELLUS_VERIFY_SSL` | bool | `tellus.connection.verify_ssl` | SSL certificate verification |
| `TELLUS_AUTO_DISCOVER` | bool | `tellus.discovery.auto_discover` | Auto-discover server |
| `TELLUS_FAIL_ON_ERROR` | bool | `tellus.error_handling.fail_on_error` | Fail workflow on errors |

---

## See Also

- `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/CONFIGURATION_SCHEMA_DESIGN.md` - Complete configuration schema
- `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/workflow/scripts/tellus_client.py` - Implementation source code
