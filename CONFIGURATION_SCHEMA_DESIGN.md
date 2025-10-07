# Configuration Schema Design Document

**Project**: Snakemake Workflow: Tellus Run Fingerprinting
**Document Type**: Architecture Design
**Version**: 1.0
**Date**: 2025-10-07
**Author**: Agent 3 (Configuration Schema Design)

---

## Executive Summary

This document defines the complete configuration schema for Tellus API integration in the fingerprinting workflow. It addresses critical configuration issues identified in Agent 0's coordination report, including:

- **Schema mismatch**: Current `config/config.yaml` uses HSM archival schema instead of fingerprinting schema
- **Legacy key support**: Multiple configuration patterns exist (`tellus_api_url`, `tellus.api_url`, `tellus.server_url`)
- **Environment precedence**: Clear configuration precedence rules needed
- **HPC-specific defaults**: Different defaults for local dev vs HPC production

The design provides backward compatibility while establishing a clear path toward standardized configuration.

---

## Table of Contents

1. [Schema Overview](#schema-overview)
2. [Complete YAML Schema](#complete-yaml-schema)
3. [Parameter Specifications](#parameter-specifications)
4. [Validation Rules](#validation-rules)
5. [Environment Variable Integration](#environment-variable-integration)
6. [Configuration Precedence](#configuration-precedence)
7. [Environment-Specific Defaults](#environment-specific-defaults)
8. [Configuration Loading Strategy](#configuration-loading-strategy)
9. [Legacy Key Migration](#legacy-key-migration)
10. [Example Configurations](#example-configurations)
11. [Integration Points](#integration-points)
12. [Implementation Checklist](#implementation-checklist)

---

## 1. Schema Overview

### 1.1 Design Principles

1. **Backward Compatibility**: Support all legacy configuration patterns
2. **Clear Defaults**: Sensible defaults for both local dev and HPC environments
3. **Environment Flexibility**: Override via environment variables
4. **Fail-Fast Validation**: Catch configuration errors before workflow execution
5. **Explicit Over Implicit**: Required fields must be explicit when features are enabled

### 1.2 Schema Hierarchy

```
config.yaml
├── experiments              # Experiment registry (REQUIRED)
├── output_dir              # Fingerprint output location (REQUIRED)
├── state_dir               # Watcher state directory (optional)
├── log_dir                 # Log directory (optional)
├── enable_remote_deployment # Remote deployment flag (REQUIRED, must be false)
├── poll_interval_seconds   # Polling interval (optional)
├── tellus_api_url          # LEGACY: Direct Tellus URL (deprecated)
├── tellus_enabled          # LEGACY: Enable flag (deprecated)
└── tellus                  # PREFERRED: Structured Tellus config (new)
    ├── enabled             # Master enable switch
    ├── server_url          # Preferred key for API endpoint
    ├── api_url             # Alternative key (legacy support)
    ├── authentication      # Authentication configuration
    ├── connection          # Connection behavior
    ├── discovery           # Auto-discovery settings
    ├── upload              # Upload behavior
    └── error_handling      # Error handling policy
```

---

## 2. Complete YAML Schema

### 2.1 Recommended Schema (Version 2.0)

```yaml
# ============================================================================
# Experiment Configuration (REQUIRED)
# ============================================================================
experiments:
  experiment_name:
    workflow_system: "esm-tools"  # Type: str, Values: "esm-tools" | "autosubmit"
    path: ".."                    # Type: str, Path to experiment directory
    description: "Optional description"  # Type: str, optional

# ============================================================================
# Core Workflow Settings (REQUIRED)
# ============================================================================
output_dir: "fingerprints"              # Where to save fingerprint files
enable_remote_deployment: false         # MUST be false (deployment.smk removed)

# ============================================================================
# Optional Workflow Settings
# ============================================================================
state_dir: ".watcher_state"             # Internal state tracking (optional)
log_dir: "logs"                         # Log file location (optional)
poll_interval_seconds: 300              # Default: 300 (5 minutes)

# ============================================================================
# Tellus Integration (PREFERRED SCHEMA)
# ============================================================================
tellus:
  # --- Core Settings ---
  enabled: false                        # Master switch (default: false)
  server_url: "http://localhost:1968/api/v0a3"  # Preferred URL key

  # --- Authentication ---
  authentication:
    api_key_env_var: "TELLUS_API_KEY"   # Environment variable name (default)
    api_key: null                       # Direct key (NOT recommended, use env var)

  # --- Connection Behavior ---
  connection:
    timeout: 30                         # Request timeout in seconds (default: 30)
    retry_attempts: 3                   # Max retry attempts (default: 3, range: 1-10)
    retry_delay: 1.0                    # Initial retry delay in seconds (default: 1.0)
    retry_backoff: 2.0                  # Backoff multiplier (default: 2.0)
    verify_ssl: true                    # SSL certificate validation (default: true)

  # --- Auto-Discovery ---
  discovery:
    auto_discover: false                # Scan for Tellus server (default: false)
    port_range: [1968, 2000]           # Port scan range (default: [1968, 2000])
    discovery_timeout: 5                # Timeout per port in seconds (default: 5)

  # --- Upload Settings ---
  upload:
    compress_large_fingerprints: true   # Compress if >1MB (default: true)
    compression_threshold_mb: 1         # Threshold in MB (default: 1)
    fingerprint_history_limit: 10       # Keep last N fingerprints (default: 10, 0=unlimited)
    upload_mode: "incremental"          # Values: "incremental" | "full" (default: "incremental")

  # --- Error Handling ---
  error_handling:
    fail_on_error: false                # Halt workflow on Tellus errors (default: false)
    log_level: "WARNING"                # Logging level: DEBUG|INFO|WARNING|ERROR
    retry_on_network_error: true        # Retry on network errors (default: true)
    fallback_to_local: true             # Save locally if upload fails (default: true)
```

### 2.2 Legacy Schema Support (Version 1.0)

The system must also support the legacy flat schema:

```yaml
# Legacy flat configuration (DEPRECATED but supported)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."
    description: "My experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

# Legacy Tellus keys (DEPRECATED)
tellus_api_url: "http://localhost:8000"  # Maps to tellus.server_url
tellus_enabled: false                    # Maps to tellus.enabled
```

### 2.3 Minimal Valid Configuration

The absolute minimum configuration required to run:

```yaml
# Minimal configuration - all other fields use defaults
experiments:
  my_experiment:
    workflow_system: "esm-tools"
    path: ".."

output_dir: "fingerprints"
enable_remote_deployment: false
```

---

## 3. Parameter Specifications

### 3.1 Core Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `experiments` | dict | YES | - | - | Dictionary of experiments to monitor |
| `experiments.<name>.workflow_system` | str | YES | - | `"esm-tools"`, `"autosubmit"` | Workflow system type |
| `experiments.<name>.path` | str | YES | - | Valid directory path | Path to experiment directory |
| `experiments.<name>.description` | str | NO | `""` | Any string | Human-readable description |
| `output_dir` | str | YES | - | Valid directory path | Fingerprint output directory |
| `enable_remote_deployment` | bool | YES | - | `false` | Must be false (feature removed) |
| `state_dir` | str | NO | `".watcher_state"` | Valid directory path | State tracking directory |
| `log_dir` | str | NO | `"logs"` | Valid directory path | Log file directory |
| `poll_interval_seconds` | int | NO | `300` | > 0 | Polling interval in seconds |

### 3.2 Tellus Core Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.enabled` | bool | NO | `false` | `true`, `false` | Master enable switch |
| `tellus.server_url` | str | YES* | `"http://localhost:1968/api/v0a3"` | Valid URL | Tellus API endpoint (preferred key) |
| `tellus.api_url` | str | NO | - | Valid URL | Alternative to server_url (legacy) |

*Required when `tellus.enabled: true`

### 3.3 Tellus Authentication Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.authentication.api_key_env_var` | str | NO | `"TELLUS_API_KEY"` | Valid env var name | Environment variable for API key |
| `tellus.authentication.api_key` | str | NO | `null` | Any string | Direct API key (NOT recommended) |

### 3.4 Tellus Connection Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.connection.timeout` | int | NO | `30` | 1-300 | Request timeout (seconds) |
| `tellus.connection.retry_attempts` | int | NO | `3` | 1-10 | Maximum retry attempts |
| `tellus.connection.retry_delay` | float | NO | `1.0` | 0.1-60.0 | Initial retry delay (seconds) |
| `tellus.connection.retry_backoff` | float | NO | `2.0` | 1.0-10.0 | Exponential backoff multiplier |
| `tellus.connection.verify_ssl` | bool | NO | `true` | `true`, `false` | Verify SSL certificates |

### 3.5 Tellus Discovery Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.discovery.auto_discover` | bool | NO | `false` | `true`, `false` | Enable port scanning |
| `tellus.discovery.port_range` | list[int, int] | NO | `[1968, 2000]` | Valid port range | Ports to scan |
| `tellus.discovery.discovery_timeout` | int | NO | `5` | 1-30 | Timeout per port (seconds) |

### 3.6 Tellus Upload Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.upload.compress_large_fingerprints` | bool | NO | `true` | `true`, `false` | Compress large fingerprints |
| `tellus.upload.compression_threshold_mb` | int | NO | `1` | 1-100 | Compression threshold (MB) |
| `tellus.upload.fingerprint_history_limit` | int | NO | `10` | 0-1000 | Keep last N (0=unlimited) |
| `tellus.upload.upload_mode` | str | NO | `"incremental"` | `"incremental"`, `"full"` | Upload strategy |

### 3.7 Tellus Error Handling Parameters

| Parameter | Type | Required | Default | Valid Values | Description |
|-----------|------|----------|---------|--------------|-------------|
| `tellus.error_handling.fail_on_error` | bool | NO | `false` | `true`, `false` | Halt workflow on errors |
| `tellus.error_handling.log_level` | str | NO | `"WARNING"` | `"DEBUG"`, `"INFO"`, `"WARNING"`, `"ERROR"` | Logging verbosity |
| `tellus.error_handling.retry_on_network_error` | bool | NO | `true` | `true`, `false` | Retry network errors |
| `tellus.error_handling.fallback_to_local` | bool | NO | `true` | `true`, `false` | Save locally on failure |

---

## 4. Validation Rules

### 4.1 Structural Validation

```python
class ConfigValidationRules:
    """Configuration validation rules."""

    # Rule 1: Required top-level fields
    REQUIRED_FIELDS = ["experiments", "output_dir", "enable_remote_deployment"]

    # Rule 2: Required experiment fields
    REQUIRED_EXPERIMENT_FIELDS = ["workflow_system", "path"]

    # Rule 3: Valid workflow systems
    VALID_WORKFLOW_SYSTEMS = ["esm-tools", "autosubmit"]

    # Rule 4: Remote deployment must be false
    def validate_remote_deployment(self, value: bool) -> bool:
        """Rule: enable_remote_deployment must be false."""
        if value is not False:
            raise ValueError(
                "enable_remote_deployment must be false "
                "(remote deployment not implemented)"
            )
        return True

    # Rule 5: Tellus enabled requires server_url
    def validate_tellus_enabled(self, tellus_config: dict) -> bool:
        """Rule: When tellus.enabled=true, server_url or api_url required."""
        if tellus_config.get("enabled", False):
            if not (tellus_config.get("server_url") or tellus_config.get("api_url")):
                raise ValueError(
                    "When tellus.enabled=true, must provide "
                    "tellus.server_url or tellus.api_url"
                )
        return True
```

### 4.2 Type Validation

```python
TYPE_VALIDATORS = {
    # String validation
    "server_url": lambda v: validate_url(v),
    "api_url": lambda v: validate_url(v),
    "path": lambda v: validate_path(v),

    # Integer range validation
    "timeout": lambda v: validate_int_range(v, 1, 300),
    "retry_attempts": lambda v: validate_int_range(v, 1, 10),
    "retry_delay": lambda v: validate_float_range(v, 0.1, 60.0),
    "retry_backoff": lambda v: validate_float_range(v, 1.0, 10.0),
    "poll_interval_seconds": lambda v: validate_int_range(v, 1, 86400),

    # Enum validation
    "workflow_system": lambda v: validate_enum(v, ["esm-tools", "autosubmit"]),
    "upload_mode": lambda v: validate_enum(v, ["incremental", "full"]),
    "log_level": lambda v: validate_enum(v, ["DEBUG", "INFO", "WARNING", "ERROR"]),
}
```

### 4.3 Semantic Validation

```python
SEMANTIC_VALIDATORS = {
    # Port range validation
    "port_range": lambda v: (
        isinstance(v, list) and
        len(v) == 2 and
        1 <= v[0] < v[1] <= 65535
    ),

    # Path existence validation (warning only, not error)
    "experiment_path": lambda v: (
        os.path.exists(v) or
        warn(f"Experiment path does not exist: {v}")
    ),

    # Mutual exclusivity
    "api_key_sources": lambda config: (
        not (config.get("authentication", {}).get("api_key") and
             config.get("authentication", {}).get("api_key_env_var"))
        or warn("Both api_key and api_key_env_var specified; env_var takes precedence")
    ),
}
```

### 4.4 Validation Error Messages

```python
ERROR_MESSAGES = {
    "missing_required_field": "Required field '{field}' is missing",
    "invalid_type": "Field '{field}' has invalid type. Expected {expected}, got {actual}",
    "invalid_value": "Field '{field}' has invalid value '{value}'. Must be one of: {valid_values}",
    "invalid_range": "Field '{field}' value {value} is out of range [{min}, {max}]",
    "invalid_url": "Field '{field}' is not a valid URL: {value}",
    "path_not_found": "WARNING: Path '{path}' does not exist",
    "remote_deployment_error": "enable_remote_deployment must be false (feature not implemented)",
    "tellus_config_incomplete": "When tellus.enabled=true, must provide tellus.server_url",
}
```

---

## 5. Environment Variable Integration

### 5.1 Supported Environment Variables

| Environment Variable | Maps to Config Key | Type | Description |
|---------------------|-------------------|------|-------------|
| `TELLUS_ENABLED` | `tellus.enabled` | bool | Override enable flag |
| `TELLUS_SERVER_URL` | `tellus.server_url` | str | Override server URL |
| `TELLUS_API_URL` | `tellus.api_url` | str | Override API URL (legacy) |
| `TELLUS_API_KEY` | Used for auth | str | API key (default name) |
| `TELLUS_TIMEOUT` | `tellus.connection.timeout` | int | Override timeout |
| `TELLUS_VERIFY_SSL` | `tellus.connection.verify_ssl` | bool | Override SSL verification |
| `TELLUS_AUTO_DISCOVER` | `tellus.discovery.auto_discover` | bool | Override auto-discovery |
| `TELLUS_FAIL_ON_ERROR` | `tellus.error_handling.fail_on_error` | bool | Override error handling |

### 5.2 Environment Variable Parsing

```python
def parse_env_var(var_name: str, var_type: type, default: Any = None) -> Any:
    """Parse environment variable with type conversion."""
    value = os.environ.get(var_name)
    if value is None:
        return default

    if var_type == bool:
        # Boolean parsing
        return value.lower() in ("true", "1", "yes", "on")
    elif var_type == int:
        return int(value)
    elif var_type == float:
        return float(value)
    else:
        return value

# Example usage
env_config = {
    "enabled": parse_env_var("TELLUS_ENABLED", bool),
    "server_url": parse_env_var("TELLUS_SERVER_URL", str),
    "timeout": parse_env_var("TELLUS_TIMEOUT", int),
}
```

### 5.3 Environment Variable Examples

```bash
# Enable Tellus via environment
export TELLUS_ENABLED=true
export TELLUS_SERVER_URL="https://tellus.example.com/api/v1"
export TELLUS_API_KEY="sk-1234567890abcdef"

# Connection tuning
export TELLUS_TIMEOUT=60
export TELLUS_VERIFY_SSL=false  # For local dev only

# Auto-discovery
export TELLUS_AUTO_DISCOVER=true
```

---

## 6. Configuration Precedence

### 6.1 Precedence Order (Highest to Lowest)

```
1. Environment Variables (TELLUS_*)
   └─> Highest priority, overrides everything

2. Structured Config (tellus.server_url)
   └─> Preferred configuration method

3. Structured Config Alternative (tellus.api_url)
   └─> Legacy support within structured config

4. Legacy Flat Config (tellus_api_url)
   └─> Deprecated but supported for backward compatibility

5. Default Values
   └─> Lowest priority, used when nothing else specified
```

### 6.2 Precedence Implementation

```python
def resolve_server_url(config: dict) -> str:
    """
    Resolve Tellus server URL following precedence rules.

    Precedence (highest to lowest):
    1. Environment variable TELLUS_SERVER_URL or TELLUS_API_URL
    2. config['tellus']['server_url']
    3. config['tellus']['api_url']
    4. config['tellus_api_url']  (legacy)
    5. Default: "http://localhost:1968/api/v0a3"
    """
    # 1. Check environment variables
    if url := os.environ.get("TELLUS_SERVER_URL"):
        return url
    if url := os.environ.get("TELLUS_API_URL"):
        return url

    # 2. Check structured config - preferred key
    if tellus := config.get("tellus", {}):
        if url := tellus.get("server_url"):
            return url

        # 3. Check structured config - alternative key
        if url := tellus.get("api_url"):
            return url

    # 4. Check legacy flat config
    if url := config.get("tellus_api_url"):
        return url

    # 5. Default value
    return "http://localhost:1968/api/v0a3"


def resolve_enabled_flag(config: dict) -> bool:
    """
    Resolve whether Tellus is enabled.

    Precedence:
    1. TELLUS_ENABLED environment variable
    2. config['tellus']['enabled']
    3. config['tellus_enabled']  (legacy)
    4. Default: false
    """
    # 1. Environment variable
    if env_enabled := os.environ.get("TELLUS_ENABLED"):
        return env_enabled.lower() in ("true", "1", "yes", "on")

    # 2. Structured config
    if tellus := config.get("tellus", {}):
        if "enabled" in tellus:
            return bool(tellus["enabled"])

    # 3. Legacy flat config
    if "tellus_enabled" in config:
        return bool(config["tellus_enabled"])

    # 4. Default
    return False
```

### 6.3 Precedence Flowchart

```
                     ┌─────────────────────────┐
                     │  Load config.yaml       │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Check ENV variables    │
                     │  (TELLUS_SERVER_URL,    │
                     │   TELLUS_ENABLED, etc)  │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Check structured config│
                     │  (tellus.server_url)    │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Check alternative keys │
                     │  (tellus.api_url)       │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Check legacy flat keys │
                     │  (tellus_api_url)       │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Apply defaults         │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌─────────────────────────┐
                     │  Return resolved config │
                     └─────────────────────────┘
```

---

## 7. Environment-Specific Defaults

### 7.1 Local Development Defaults

For local development and testing environments:

```python
LOCAL_DEV_DEFAULTS = {
    "tellus": {
        "enabled": False,  # Disabled by default
        "server_url": "http://localhost:1968/api/v0a3",
        "authentication": {
            "api_key_env_var": "TELLUS_API_KEY",
            "api_key": None,
        },
        "connection": {
            "timeout": 10,  # Short timeout for fast feedback
            "retry_attempts": 2,  # Fewer retries
            "retry_delay": 0.5,
            "retry_backoff": 2.0,
            "verify_ssl": False,  # Allow self-signed certs
        },
        "discovery": {
            "auto_discover": True,  # Try to find local server
            "port_range": [1968, 2000],
            "discovery_timeout": 2,  # Quick discovery
        },
        "upload": {
            "compress_large_fingerprints": False,  # Don't compress for debugging
            "compression_threshold_mb": 10,
            "fingerprint_history_limit": 5,  # Keep fewer for testing
            "upload_mode": "full",  # Always upload everything
        },
        "error_handling": {
            "fail_on_error": True,  # Fail fast during development
            "log_level": "DEBUG",  # Verbose logging
            "retry_on_network_error": False,  # Don't retry, show errors
            "fallback_to_local": True,
        },
    },
    "poll_interval_seconds": 60,  # Poll every minute
    "log_dir": "logs",
}
```

### 7.2 HPC Production Defaults

For HPC production environments:

```python
HPC_PRODUCTION_DEFAULTS = {
    "tellus": {
        "enabled": False,  # Must be explicitly enabled
        "server_url": None,  # MUST be configured explicitly
        "authentication": {
            "api_key_env_var": "TELLUS_API_KEY",
            "api_key": None,  # Never use direct key
        },
        "connection": {
            "timeout": 30,  # Longer timeout for busy systems
            "retry_attempts": 5,  # More retries for reliability
            "retry_delay": 2.0,  # Longer initial delay
            "retry_backoff": 2.0,
            "verify_ssl": True,  # Always verify in production
        },
        "discovery": {
            "auto_discover": False,  # Never auto-discover in production
            "port_range": [1968, 2000],
            "discovery_timeout": 5,
        },
        "upload": {
            "compress_large_fingerprints": True,  # Save bandwidth
            "compression_threshold_mb": 1,
            "fingerprint_history_limit": 50,  # Keep more history
            "upload_mode": "incremental",  # Only upload changes
        },
        "error_handling": {
            "fail_on_error": False,  # Log warnings, don't halt
            "log_level": "WARNING",  # Less verbose
            "retry_on_network_error": True,  # Retry network issues
            "fallback_to_local": True,  # Always save locally
        },
    },
    "poll_interval_seconds": 300,  # Poll every 5 minutes
    "log_dir": "/work/logs/tellus",  # Centralized logging
}
```

### 7.3 Environment Detection

```python
def detect_environment() -> str:
    """
    Detect current environment based on system characteristics.

    Returns:
        "local_dev", "hpc_production", or "unknown"
    """
    # Check for HPC indicators
    hpc_indicators = [
        os.environ.get("SLURM_CLUSTER_NAME"),  # SLURM
        os.environ.get("PBS_ENVIRONMENT"),      # PBS
        os.path.exists("/etc/cluster-release"),  # Generic cluster
        socket.gethostname().startswith(("levante", "mistral")),  # DKRZ systems
    ]

    if any(hpc_indicators):
        return "hpc_production"

    # Check for local development indicators
    if os.environ.get("DEVELOPMENT") or os.environ.get("USER") in ["developer", "test"]:
        return "local_dev"

    return "unknown"


def get_environment_defaults(environment: str = None) -> dict:
    """Get default configuration for detected or specified environment."""
    if environment is None:
        environment = detect_environment()

    if environment == "local_dev":
        return LOCAL_DEV_DEFAULTS
    elif environment == "hpc_production":
        return HPC_PRODUCTION_DEFAULTS
    else:
        # Conservative defaults for unknown environments
        return HPC_PRODUCTION_DEFAULTS
```

---

## 8. Configuration Loading Strategy

### 8.1 Loading Pipeline

```python
from pathlib import Path
from typing import Dict, Any, Tuple, List
import yaml
import os

class ConfigLoader:
    """Configuration loading with validation and precedence handling."""

    def load_and_validate(
        self,
        config_path: Path,
        environment: str = None
    ) -> Tuple[Dict[str, Any], List[str]]:
        """
        Load configuration with full validation and precedence resolution.

        Args:
            config_path: Path to config.yaml
            environment: Environment type ("local_dev", "hpc_production", or None for auto-detect)

        Returns:
            Tuple of (validated_config, list_of_warnings)

        Raises:
            ConfigurationError: If configuration is invalid
        """
        warnings = []

        # Step 1: Load YAML file
        with open(config_path) as f:
            raw_config = yaml.safe_load(f)

        # Step 2: Detect environment and apply defaults
        if environment is None:
            environment = detect_environment()
        defaults = get_environment_defaults(environment)

        # Step 3: Merge defaults with config (config overrides defaults)
        config = deep_merge(defaults, raw_config)

        # Step 4: Apply environment variable overrides
        config = self._apply_env_overrides(config)

        # Step 5: Normalize legacy keys
        config, legacy_warnings = self._normalize_legacy_keys(config)
        warnings.extend(legacy_warnings)

        # Step 6: Validate configuration
        is_valid, errors = self._validate(config)
        if not is_valid:
            raise ConfigurationError(
                "Configuration validation failed:\n" + "\n".join(errors)
            )

        # Step 7: Return validated config with warnings
        return config, warnings

    def _apply_env_overrides(self, config: dict) -> dict:
        """Apply environment variable overrides."""
        if "tellus" not in config:
            config["tellus"] = {}

        # Override Tellus settings from environment
        env_overrides = {
            "TELLUS_ENABLED": ("tellus", "enabled", bool),
            "TELLUS_SERVER_URL": ("tellus", "server_url", str),
            "TELLUS_API_URL": ("tellus", "api_url", str),
            "TELLUS_TIMEOUT": ("tellus", "connection", "timeout", int),
            "TELLUS_VERIFY_SSL": ("tellus", "connection", "verify_ssl", bool),
            "TELLUS_AUTO_DISCOVER": ("tellus", "discovery", "auto_discover", bool),
            "TELLUS_FAIL_ON_ERROR": ("tellus", "error_handling", "fail_on_error", bool),
        }

        for env_var, (*path, var_type) in env_overrides.items():
            if value := os.environ.get(env_var):
                parsed_value = parse_env_var(env_var, var_type)
                set_nested_value(config, path, parsed_value)

        return config

    def _normalize_legacy_keys(self, config: dict) -> Tuple[dict, List[str]]:
        """Normalize legacy configuration keys."""
        warnings = []

        # Handle legacy tellus_api_url
        if "tellus_api_url" in config and "tellus" not in config:
            config["tellus"] = {"server_url": config["tellus_api_url"]}
            warnings.append(
                "DEPRECATED: 'tellus_api_url' is deprecated. "
                "Use 'tellus.server_url' instead."
            )

        # Handle legacy tellus_enabled
        if "tellus_enabled" in config and "tellus" in config:
            if "enabled" not in config["tellus"]:
                config["tellus"]["enabled"] = config["tellus_enabled"]
                warnings.append(
                    "DEPRECATED: 'tellus_enabled' is deprecated. "
                    "Use 'tellus.enabled' instead."
                )

        return config, warnings

    def _validate(self, config: dict) -> Tuple[bool, List[str]]:
        """Validate configuration structure and values."""
        errors = []

        # Validate required fields
        for field in REQUIRED_FIELDS:
            if field not in config:
                errors.append(f"Missing required field: '{field}'")

        # Validate experiments
        if "experiments" in config:
            for exp_name, exp_config in config["experiments"].items():
                for field in REQUIRED_EXPERIMENT_FIELDS:
                    if field not in exp_config:
                        errors.append(
                            f"Missing required field '{field}' in experiment '{exp_name}'"
                        )

        # Validate Tellus configuration
        if config.get("tellus", {}).get("enabled", False):
            tellus = config["tellus"]
            if not (tellus.get("server_url") or tellus.get("api_url")):
                errors.append(
                    "When tellus.enabled=true, must provide tellus.server_url or tellus.api_url"
                )

        # Validate remote deployment flag
        if config.get("enable_remote_deployment") is not False:
            errors.append(
                "enable_remote_deployment must be false (feature not implemented)"
            )

        return (len(errors) == 0, errors)
```

### 8.2 Helper Functions

```python
def deep_merge(base: dict, override: dict) -> dict:
    """Deep merge two dictionaries (override takes precedence)."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def set_nested_value(config: dict, path: List[str], value: Any) -> None:
    """Set a value in nested dictionary using path."""
    for key in path[:-1]:
        if key not in config:
            config[key] = {}
        config = config[key]
    config[path[-1]] = value


class ConfigurationError(Exception):
    """Raised when configuration is invalid."""
    pass
```

---

## 9. Legacy Key Migration

### 9.1 Migration Mapping

| Legacy Key | New Key | Status | Migration Strategy |
|------------|---------|--------|-------------------|
| `tellus_api_url` | `tellus.server_url` | Deprecated | Auto-migrate with warning |
| `tellus_enabled` | `tellus.enabled` | Deprecated | Auto-migrate with warning |
| `tellus.api_url` | `tellus.server_url` | Supported | Alternative key, no warning |

### 9.2 Migration Tool

```python
def migrate_config(old_config_path: Path, new_config_path: Path) -> None:
    """
    Migrate legacy configuration to new schema.

    Args:
        old_config_path: Path to legacy config.yaml
        new_config_path: Path to write migrated config.yaml
    """
    with open(old_config_path) as f:
        config = yaml.safe_load(f)

    # Create new structure
    migrated = {}

    # Copy core fields
    for field in ["experiments", "output_dir", "enable_remote_deployment",
                  "state_dir", "log_dir", "poll_interval_seconds"]:
        if field in config:
            migrated[field] = config[field]

    # Migrate Tellus configuration
    migrated["tellus"] = {}

    if "tellus_api_url" in config:
        migrated["tellus"]["server_url"] = config["tellus_api_url"]
        print(f"Migrated: tellus_api_url -> tellus.server_url")

    if "tellus_enabled" in config:
        migrated["tellus"]["enabled"] = config["tellus_enabled"]
        print(f"Migrated: tellus_enabled -> tellus.enabled")

    # Write migrated config
    with open(new_config_path, 'w') as f:
        yaml.safe_dump(migrated, f, default_flow_style=False, sort_keys=False)

    print(f"Migration complete: {old_config_path} -> {new_config_path}")
```

### 9.3 Migration Guide for Users

```markdown
## Migrating from Legacy Configuration

### Automatic Migration

The system automatically handles legacy keys with deprecation warnings:

```yaml
# Old configuration (still works, shows warning)
tellus_api_url: "http://localhost:8000"
tellus_enabled: true
```

### Manual Migration (Recommended)

Update your config to use the new structured format:

```yaml
# New configuration (preferred)
tellus:
  enabled: true
  server_url: "http://localhost:8000"
```

### Migration Script

Use the provided migration tool:

```bash
python -m workflow.scripts.migrate_config \
  --input config/config.yaml \
  --output config/config_v2.yaml
```

### Deprecation Timeline

- **v1.0-v1.5**: Legacy keys supported with warnings
- **v2.0**: Legacy keys deprecated but still functional
- **v3.0**: Legacy keys removed (breaking change)
```

---

## 10. Example Configurations

### 10.1 Minimal Local Development

```yaml
# config/config.yaml - Minimal local development
experiments:
  test_exp:
    workflow_system: "esm-tools"
    path: "../test_experiment"
    description: "Local test experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

# Tellus disabled by default
```

### 10.2 Local Development with Tellus

```yaml
# config/config.yaml - Local development with Tellus
experiments:
  test_exp:
    workflow_system: "esm-tools"
    path: "../test_experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
  connection:
    verify_ssl: false  # Self-signed cert OK for local
    timeout: 10
  discovery:
    auto_discover: true  # Find local server automatically
  error_handling:
    fail_on_error: true  # Fail fast during development
    log_level: "DEBUG"
```

### 10.3 HPC Production Single Experiment

```yaml
# config/config.yaml - HPC production (single experiment)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."
    description: "Pre-industrial control run"

output_dir: "fingerprints"
state_dir: ".watcher_state"
log_dir: "logs"
enable_remote_deployment: false

tellus:
  enabled: true
  server_url: "https://tellus.dkrz.de/api/v1"
  authentication:
    api_key_env_var: "TELLUS_API_KEY"  # Read from environment
  connection:
    timeout: 30
    retry_attempts: 5
    verify_ssl: true
  upload:
    compress_large_fingerprints: true
    fingerprint_history_limit: 50
  error_handling:
    fail_on_error: false  # Don't halt workflow
    log_level: "WARNING"
    fallback_to_local: true
```

### 10.4 HPC Production Multiple Experiments

```yaml
# config/config.yaml - HPC production (multiple experiments)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: "/work/ab0246/a270077/experiments/PI_2284_r1"
    description: "Pre-industrial control"

  CMIP6_historical:
    workflow_system: "esm-tools"
    path: "/work/ab0246/a270077/experiments/CMIP6_historical"
    description: "CMIP6 historical run"

  sensitivity_test:
    workflow_system: "autosubmit"
    path: "/work/ab0246/a270077/autosubmit/a001"
    description: "Sensitivity test"

output_dir: "/work/ab0246/a270077/.tellus-fingerprints"
state_dir: "/work/ab0246/a270077/.watcher_state"
log_dir: "/work/ab0246/a270077/logs/fingerprinting"
enable_remote_deployment: false

poll_interval_seconds: 600  # Poll every 10 minutes

tellus:
  enabled: true
  server_url: "https://tellus.dkrz.de/api/v1"
  authentication:
    api_key_env_var: "TELLUS_API_KEY"
  connection:
    timeout: 45
    retry_attempts: 5
    retry_delay: 2.0
    verify_ssl: true
  upload:
    compress_large_fingerprints: true
    upload_mode: "incremental"
  error_handling:
    fail_on_error: false
    log_level: "INFO"
```

### 10.5 Auto-Discovery Configuration

```yaml
# config/config.yaml - Auto-discovery enabled
experiments:
  local_test:
    workflow_system: "esm-tools"
    path: "../experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

tellus:
  enabled: true
  # No server_url - will auto-discover
  discovery:
    auto_discover: true
    port_range: [1968, 2000]
    discovery_timeout: 5
  connection:
    verify_ssl: false  # Likely self-signed
  error_handling:
    fail_on_error: false  # Discovery might fail
    log_level: "INFO"
```

### 10.6 Environment Variable Override

```yaml
# config/config.yaml - Base configuration
experiments:
  production_run:
    workflow_system: "esm-tools"
    path: "/work/experiments/prod"

output_dir: "fingerprints"
enable_remote_deployment: false

tellus:
  enabled: false  # Will be overridden by TELLUS_ENABLED
  # server_url will come from TELLUS_SERVER_URL
```

```bash
# Environment variables override config
export TELLUS_ENABLED=true
export TELLUS_SERVER_URL="https://tellus.production.com/api/v1"
export TELLUS_API_KEY="sk-prod-key-123"
export TELLUS_TIMEOUT=60
```

---

## 11. Integration Points

### 11.1 Agent 1 (API Client) Requirements

The API client implementation (Agent 1) will need access to the following configuration parameters:

**Essential Parameters**:
- `tellus.server_url` or `tellus.api_url` - API endpoint
- `tellus.authentication.api_key_env_var` - Where to find API key
- `tellus.authentication.api_key` - Direct API key (if provided)
- `tellus.connection.timeout` - Request timeout
- `tellus.connection.verify_ssl` - SSL verification flag

**Connection Behavior**:
- `tellus.connection.retry_attempts` - Max retries
- `tellus.connection.retry_delay` - Initial retry delay
- `tellus.connection.retry_backoff` - Backoff multiplier

**Interface Specification**:
```python
class TellusClientConfig:
    """Configuration for Tellus API client."""

    def __init__(self, config: dict):
        self.server_url = resolve_server_url(config)
        self.api_key = self._get_api_key(config)
        self.timeout = config.get("tellus", {}).get("connection", {}).get("timeout", 30)
        self.verify_ssl = config.get("tellus", {}).get("connection", {}).get("verify_ssl", True)
        self.retry_attempts = config.get("tellus", {}).get("connection", {}).get("retry_attempts", 3)
        self.retry_delay = config.get("tellus", {}).get("connection", {}).get("retry_delay", 1.0)
        self.retry_backoff = config.get("tellus", {}).get("connection", {}).get("retry_backoff", 2.0)

    def _get_api_key(self, config: dict) -> str:
        """Resolve API key from environment or config."""
        auth = config.get("tellus", {}).get("authentication", {})

        # Try environment variable first
        env_var = auth.get("api_key_env_var", "TELLUS_API_KEY")
        if api_key := os.environ.get(env_var):
            return api_key

        # Fall back to direct key (not recommended)
        if api_key := auth.get("api_key"):
            return api_key

        return None
```

### 11.2 Agent 2 (Error Handling) Requirements

The error handling implementation (Agent 2) will need:

**Error Behavior Parameters**:
- `tellus.error_handling.fail_on_error` - Whether to halt workflow
- `tellus.error_handling.log_level` - Logging verbosity
- `tellus.error_handling.retry_on_network_error` - Retry network errors
- `tellus.error_handling.fallback_to_local` - Save locally on failure

**Interface Specification**:
```python
class TellusErrorHandlingConfig:
    """Configuration for Tellus error handling."""

    def __init__(self, config: dict):
        error_config = config.get("tellus", {}).get("error_handling", {})

        self.fail_on_error = error_config.get("fail_on_error", False)
        self.log_level = error_config.get("log_level", "WARNING")
        self.retry_on_network_error = error_config.get("retry_on_network_error", True)
        self.fallback_to_local = error_config.get("fallback_to_local", True)

    def should_fail_workflow(self, error: Exception) -> bool:
        """Determine if error should halt workflow."""
        if not self.fail_on_error:
            return False

        # Network errors might be retried instead
        if self.retry_on_network_error and isinstance(error, NetworkError):
            return False

        return True
```

### 11.3 Snakemake Workflow Integration

The Snakemake workflow will access configuration through:

```python
# In workflow/Snakefile
from workflow.scripts.config_loader import ConfigLoader

# Load and validate configuration
loader = ConfigLoader()
validated_config, warnings = loader.load_and_validate(
    config_path=Path("config/config.yaml"),
    environment=None  # Auto-detect
)

# Display warnings
for warning in warnings:
    print(f"WARNING: {warning}")

# Pass to scripts
rule upload_to_tellus:
    input:
        fingerprint=FINGERPRINT_DIR / "{experiment_id}" / "fingerprint.yaml",
    params:
        tellus_config=validated_config["tellus"],
        experiment_id="{experiment_id}",
    script:
        "scripts/upload_to_tellus.py"
```

### 11.4 Configuration Access Patterns

**From Python Scripts**:
```python
# In workflow scripts (e.g., upload_to_tellus.py)
from workflow.scripts.config_loader import ConfigLoader

# Access Snakemake config
tellus_config = snakemake.params.tellus_config
experiment_id = snakemake.params.experiment_id

# Create client
from tellus_client import TellusClient
client = TellusClient(
    server_url=tellus_config["server_url"],
    api_key=os.environ.get(tellus_config["authentication"]["api_key_env_var"]),
    timeout=tellus_config["connection"]["timeout"],
    verify_ssl=tellus_config["connection"]["verify_ssl"],
)
```

**From Polling Daemon**:
```python
# In polling-daemon/poll.py
daemon_config = config["daemon"]
tellus_url = daemon_config.get("tellus_api_url")
auto_register = daemon_config.get("tellus_auto_register", False)
```

---

## 12. Implementation Checklist

### 12.1 Phase 1: Core Configuration Loading

- [ ] Implement `ConfigLoader` class with validation
- [ ] Implement environment variable parsing
- [ ] Implement configuration precedence resolution
- [ ] Implement legacy key normalization
- [ ] Write unit tests for configuration loading

### 12.2 Phase 2: Validation Framework

- [ ] Implement structural validation (required fields)
- [ ] Implement type validation (URL, path, range checks)
- [ ] Implement semantic validation (port ranges, mutual exclusivity)
- [ ] Write validation error messages
- [ ] Write unit tests for validation

### 12.3 Phase 3: Environment Detection

- [ ] Implement environment detection logic
- [ ] Define environment-specific defaults
- [ ] Implement default merging strategy
- [ ] Write unit tests for environment detection

### 12.4 Phase 4: Integration

- [ ] Integrate `ConfigLoader` into Snakemake workflow
- [ ] Update `workflow/Snakefile` to use validated config
- [ ] Update all scripts to access config through standard interface
- [ ] Create configuration examples for documentation

### 12.5 Phase 5: Migration Tools

- [ ] Implement configuration migration script
- [ ] Write migration guide documentation
- [ ] Create migration test cases
- [ ] Plan deprecation timeline

### 12.6 Phase 6: Documentation

- [ ] Document all configuration parameters
- [ ] Create configuration examples
- [ ] Write migration guide
- [ ] Update quick start guide with new schema

---

## Appendix A: Configuration Validation Pseudo-code

```python
class ConfigValidator:
    """Comprehensive configuration validator."""

    def validate(self, config: dict) -> ValidationResult:
        """Run all validation checks."""
        result = ValidationResult()

        # Structural validation
        result.merge(self.validate_structure(config))

        # Type validation
        result.merge(self.validate_types(config))

        # Semantic validation
        result.merge(self.validate_semantics(config))

        # Business rules
        result.merge(self.validate_business_rules(config))

        return result

    def validate_structure(self, config: dict) -> ValidationResult:
        """Check required fields and structure."""
        errors = []
        warnings = []

        # Check top-level required fields
        for field in REQUIRED_FIELDS:
            if field not in config:
                errors.append(f"Missing required field: {field}")

        # Check experiments structure
        if "experiments" in config:
            if not isinstance(config["experiments"], dict):
                errors.append("'experiments' must be a dictionary")
            else:
                for exp_name, exp_config in config["experiments"].items():
                    if not isinstance(exp_config, dict):
                        errors.append(f"Experiment '{exp_name}' must be a dictionary")
                        continue

                    for field in REQUIRED_EXPERIMENT_FIELDS:
                        if field not in exp_config:
                            errors.append(f"Missing '{field}' in experiment '{exp_name}'")

        return ValidationResult(errors=errors, warnings=warnings)

    def validate_types(self, config: dict) -> ValidationResult:
        """Check parameter types."""
        errors = []

        # Type checking with path navigation
        type_checks = {
            "poll_interval_seconds": (int, lambda v: v > 0),
            "enable_remote_deployment": (bool, lambda v: v is False),
            ("tellus", "enabled"): (bool, None),
            ("tellus", "server_url"): (str, self.is_valid_url),
            ("tellus", "connection", "timeout"): (int, lambda v: 1 <= v <= 300),
        }

        for path, (expected_type, validator) in type_checks.items():
            value = get_nested_value(config, path)
            if value is not None:
                if not isinstance(value, expected_type):
                    errors.append(
                        f"Field '{path}' has wrong type. "
                        f"Expected {expected_type.__name__}, got {type(value).__name__}"
                    )
                elif validator and not validator(value):
                    errors.append(f"Field '{path}' has invalid value: {value}")

        return ValidationResult(errors=errors)

    def validate_semantics(self, config: dict) -> ValidationResult:
        """Check semantic constraints."""
        errors = []
        warnings = []

        # Tellus enabled requires server URL
        if config.get("tellus", {}).get("enabled", False):
            tellus = config["tellus"]
            if not (tellus.get("server_url") or tellus.get("api_url")):
                errors.append(
                    "When tellus.enabled=true, must provide server_url or api_url"
                )

        # Port range validation
        if port_range := get_nested_value(config, ["tellus", "discovery", "port_range"]):
            if not (isinstance(port_range, list) and len(port_range) == 2):
                errors.append("port_range must be a list of two integers")
            elif not (1 <= port_range[0] < port_range[1] <= 65535):
                errors.append(f"Invalid port range: {port_range}")

        # Path existence warnings
        for exp_name, exp_config in config.get("experiments", {}).items():
            if path := exp_config.get("path"):
                if not os.path.exists(path):
                    warnings.append(
                        f"Experiment path does not exist: {path} (experiment: {exp_name})"
                    )

        return ValidationResult(errors=errors, warnings=warnings)


class ValidationResult:
    """Container for validation results."""

    def __init__(self, errors: List[str] = None, warnings: List[str] = None):
        self.errors = errors or []
        self.warnings = warnings or []

    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def merge(self, other: "ValidationResult") -> "ValidationResult":
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        return self
```

---

## Appendix B: Configuration Schema JSON Schema

For tools that support JSON Schema validation:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Tellus Fingerprinting Configuration",
  "type": "object",
  "required": ["experiments", "output_dir", "enable_remote_deployment"],
  "properties": {
    "experiments": {
      "type": "object",
      "patternProperties": {
        "^[a-zA-Z0-9_-]+$": {
          "type": "object",
          "required": ["workflow_system", "path"],
          "properties": {
            "workflow_system": {
              "type": "string",
              "enum": ["esm-tools", "autosubmit"]
            },
            "path": {
              "type": "string"
            },
            "description": {
              "type": "string"
            }
          }
        }
      }
    },
    "output_dir": {
      "type": "string"
    },
    "enable_remote_deployment": {
      "type": "boolean",
      "const": false
    },
    "state_dir": {
      "type": "string"
    },
    "log_dir": {
      "type": "string"
    },
    "poll_interval_seconds": {
      "type": "integer",
      "minimum": 1
    },
    "tellus": {
      "type": "object",
      "properties": {
        "enabled": {
          "type": "boolean"
        },
        "server_url": {
          "type": "string",
          "format": "uri"
        },
        "api_url": {
          "type": "string",
          "format": "uri"
        },
        "authentication": {
          "type": "object",
          "properties": {
            "api_key_env_var": {
              "type": "string"
            },
            "api_key": {
              "type": ["string", "null"]
            }
          }
        },
        "connection": {
          "type": "object",
          "properties": {
            "timeout": {
              "type": "integer",
              "minimum": 1,
              "maximum": 300
            },
            "retry_attempts": {
              "type": "integer",
              "minimum": 1,
              "maximum": 10
            },
            "retry_delay": {
              "type": "number",
              "minimum": 0.1,
              "maximum": 60.0
            },
            "retry_backoff": {
              "type": "number",
              "minimum": 1.0,
              "maximum": 10.0
            },
            "verify_ssl": {
              "type": "boolean"
            }
          }
        }
      }
    }
  }
}
```

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-07 | Agent 3 | Initial design document |

---

## References

- Agent 0 Coordination Report: Configuration precedence rules
- ARCHITECTURAL_GAP_ANALYSIS.md: Tellus client requirements
- docs/guides/quick_start.md: Legacy configuration examples
- docs/guides/tellus_integration.md: Tellus API patterns
- docs/deployment/per_simulation.md: Daemon configuration

---

**END OF CONFIGURATION SCHEMA DESIGN DOCUMENT**
