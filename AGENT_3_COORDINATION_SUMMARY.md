# Agent 3: Configuration Schema Design - Coordination Summary

**Agent**: Configuration Schema Design (Agent 3)
**Iteration**: 1 (Foundation & Architecture)
**Date**: 2025-10-07
**Status**: ✅ DESIGN COMPLETE

---

## Executive Summary

Agent 3 has completed the configuration schema design for Tellus API integration. This design resolves the critical configuration issues identified by Agent 0 and provides a comprehensive, backward-compatible configuration system.

**Key Deliverables**:
1. ✅ Complete configuration schema specification
2. ✅ Validation rules and precedence system
3. ✅ Environment variable integration
4. ✅ Migration guide from legacy keys
5. ✅ Example configurations for all use cases
6. ✅ Integration specifications for Agents 1 & 2

---

## Design Overview

### Schema Architecture

```
Configuration Sources (Precedence Order):
┌─────────────────────────────────────────┐
│  1. Environment Variables (TELLUS_*)    │  ← Highest Priority
├─────────────────────────────────────────┤
│  2. tellus.server_url (structured)      │
├─────────────────────────────────────────┤
│  3. tellus.api_url (alternative)        │
├─────────────────────────────────────────┤
│  4. tellus_api_url (legacy flat)        │
├─────────────────────────────────────────┤
│  5. Default values (environment-based)  │  ← Lowest Priority
└─────────────────────────────────────────┘
```

### Configuration Structure

```yaml
config.yaml
├── experiments              # Experiment registry (REQUIRED)
├── output_dir              # Output location (REQUIRED)
├── enable_remote_deployment # Must be false (REQUIRED)
├── poll_interval_seconds   # Polling interval (optional)
│
└── tellus                  # Tellus integration (structured)
    ├── enabled             # Master switch
    ├── server_url          # API endpoint (preferred key)
    ├── authentication      # API key configuration
    │   ├── api_key_env_var
    │   └── api_key
    ├── connection          # Connection behavior
    │   ├── timeout
    │   ├── retry_attempts
    │   ├── retry_delay
    │   ├── retry_backoff
    │   └── verify_ssl
    ├── discovery           # Auto-discovery settings
    │   ├── auto_discover
    │   ├── port_range
    │   └── discovery_timeout
    ├── upload              # Upload behavior
    │   ├── compress_large_fingerprints
    │   ├── compression_threshold_mb
    │   ├── fingerprint_history_limit
    │   └── upload_mode
    └── error_handling      # Error handling policy
        ├── fail_on_error
        ├── log_level
        ├── retry_on_network_error
        └── fallback_to_local
```

---

## Critical Design Decisions

### Decision 1: Backward Compatibility

**Problem**: Existing configs use flat keys (`tellus_api_url`, `tellus_enabled`)

**Solution**:
- Support both old and new schemas
- Auto-migrate legacy keys with warnings
- Provide clear migration path

**Rationale**: Ensures smooth transition without breaking existing deployments

### Decision 2: Configuration Precedence

**Problem**: Multiple sources for same configuration (config file, environment, legacy keys)

**Solution**: Clear precedence hierarchy:
1. Environment variables (highest)
2. Structured config keys
3. Legacy flat keys
4. Defaults (lowest)

**Rationale**: Allows environment-specific overrides while maintaining config file as primary source

### Decision 3: Environment-Specific Defaults

**Problem**: Local dev and HPC production have different requirements

**Solution**: Detect environment and apply appropriate defaults:
- **Local Dev**: `verify_ssl=false`, `auto_discover=true`, `fail_on_error=true`
- **HPC Production**: `verify_ssl=true`, `auto_discover=false`, `fail_on_error=false`

**Rationale**: Optimizes user experience for each environment without manual configuration

### Decision 4: Validation Strategy

**Problem**: Invalid configurations cause runtime failures

**Solution**: Three-tier validation:
1. **Structural**: Required fields, correct types
2. **Semantic**: Value ranges, mutual exclusivity
3. **Business Rules**: Tellus enabled requires URL, etc.

**Rationale**: Fail fast with clear error messages before workflow execution

---

## Integration Points

### Agent 1 (API Client Implementation)

**What Agent 1 Needs**:

```python
class TellusClientConfig:
    """Configuration subset for API client."""

    # Connection settings
    server_url: str              # From resolve_server_url(config)
    api_key: str                 # From environment or config
    timeout: int                 # config['tellus']['connection']['timeout']
    verify_ssl: bool             # config['tellus']['connection']['verify_ssl']

    # Retry behavior
    retry_attempts: int          # config['tellus']['connection']['retry_attempts']
    retry_delay: float           # config['tellus']['connection']['retry_delay']
    retry_backoff: float         # config['tellus']['connection']['retry_backoff']
```

**Configuration Resolution Function**:
```python
def resolve_server_url(config: dict) -> str:
    """
    Resolve Tellus server URL following precedence rules.

    Precedence:
    1. TELLUS_SERVER_URL or TELLUS_API_URL env var
    2. config['tellus']['server_url']
    3. config['tellus']['api_url']
    4. config['tellus_api_url'] (legacy)
    5. Default: "http://localhost:1968/api/v0a3"
    """
```

**API Key Resolution**:
```python
def resolve_api_key(config: dict) -> Optional[str]:
    """
    Get API key from environment variable.

    1. Read env_var name from config (default: TELLUS_API_KEY)
    2. Get key from environment
    3. Fall back to config['tellus']['authentication']['api_key'] (not recommended)
    """
```

### Agent 2 (Error Handling Implementation)

**What Agent 2 Needs**:

```python
class TellusErrorHandlingConfig:
    """Configuration subset for error handling."""

    # Error behavior
    fail_on_error: bool          # config['tellus']['error_handling']['fail_on_error']
    log_level: str               # config['tellus']['error_handling']['log_level']
    retry_on_network_error: bool # config['tellus']['error_handling']['retry_on_network_error']
    fallback_to_local: bool      # config['tellus']['error_handling']['fallback_to_local']
```

**Error Handling Logic**:
```python
def should_fail_workflow(error: Exception, config: dict) -> bool:
    """
    Determine if error should halt workflow.

    Logic:
    1. If fail_on_error=false, never fail
    2. If retry_on_network_error=true and error is network error, retry instead
    3. Otherwise, fail based on fail_on_error setting
    """
```

**Fallback Strategy**:
```python
def handle_upload_failure(fingerprint: dict, config: dict) -> None:
    """
    Handle failed Tellus upload.

    If fallback_to_local=true:
    1. Save fingerprint to local directory
    2. Log warning with location
    3. Continue workflow

    If fallback_to_local=false:
    1. Log error
    2. Fail or warn based on fail_on_error
    """
```

---

## Configuration Examples

### Minimal Configuration

```yaml
# Minimal valid config
experiments:
  my_experiment:
    workflow_system: "esm-tools"
    path: ".."

output_dir: "fingerprints"
enable_remote_deployment: false
```

### Local Development

```yaml
experiments:
  test:
    workflow_system: "esm-tools"
    path: "../test_experiment"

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

## Environment Variables

**Supported Overrides**:

| Variable | Overrides | Example |
|----------|-----------|---------|
| `TELLUS_ENABLED` | `tellus.enabled` | `export TELLUS_ENABLED=true` |
| `TELLUS_SERVER_URL` | `tellus.server_url` | `export TELLUS_SERVER_URL="https://..."` |
| `TELLUS_API_KEY` | Used for auth | `export TELLUS_API_KEY="sk-123"` |
| `TELLUS_TIMEOUT` | `tellus.connection.timeout` | `export TELLUS_TIMEOUT=60` |
| `TELLUS_VERIFY_SSL` | `tellus.connection.verify_ssl` | `export TELLUS_VERIFY_SSL=false` |
| `TELLUS_FAIL_ON_ERROR` | `tellus.error_handling.fail_on_error` | `export TELLUS_FAIL_ON_ERROR=true` |

**Usage Pattern**:
```bash
# Override config for this run only
export TELLUS_SERVER_URL="https://tellus.production.com/api/v1"
export TELLUS_API_KEY="prod-key-123"
snakemake discover_all

# Or set in job script
#!/bin/bash
#SBATCH ...
export TELLUS_API_KEY="${TELLUS_PROD_KEY}"
snakemake discover_all
```

---

## Validation Rules

### Structural Validation

```python
REQUIRED_FIELDS = [
    "experiments",
    "output_dir",
    "enable_remote_deployment"
]

REQUIRED_EXPERIMENT_FIELDS = [
    "workflow_system",
    "path"
]

VALID_WORKFLOW_SYSTEMS = [
    "esm-tools",
    "autosubmit"
]
```

### Conditional Validation

```python
# When tellus.enabled=true
if config['tellus']['enabled']:
    # MUST have server_url or api_url
    assert (config['tellus'].get('server_url') or
            config['tellus'].get('api_url'))

# enable_remote_deployment must be false
assert config['enable_remote_deployment'] is False
```

### Range Validation

```python
RANGE_VALIDATORS = {
    'timeout': (1, 300),
    'retry_attempts': (1, 10),
    'retry_delay': (0.1, 60.0),
    'retry_backoff': (1.0, 10.0),
    'poll_interval_seconds': (1, 86400),
}
```

---

## Migration Strategy

### Legacy Key Support

**Automatic Migration**:
```python
# System automatically converts:
config['tellus_api_url']  →  config['tellus']['server_url']
config['tellus_enabled']  →  config['tellus']['enabled']

# Shows deprecation warnings
WARNING: 'tellus_api_url' is deprecated. Use 'tellus.server_url' instead.
```

**Migration Timeline**:
- **v1.0-v1.5**: Legacy keys supported, no warnings
- **v1.6-v2.5**: Legacy keys supported with warnings
- **v3.0+**: Legacy keys removed (breaking change)

### Migration Tool

```bash
# Automated migration (when implemented)
python -m workflow.scripts.migrate_config \
  --input config/config.yaml \
  --output config/config_v2.yaml \
  --backup
```

---

## Deliverables Summary

### Documentation Files

1. ✅ **CONFIGURATION_SCHEMA_DESIGN.md** (Main Design Document)
   - Complete schema specification
   - Parameter descriptions
   - Validation rules
   - Environment variable integration
   - Configuration loading strategy
   - Example configurations

2. ✅ **CONFIG_QUICK_REFERENCE.md** (Quick Reference Card)
   - Key parameters lookup
   - Quick configs by use case
   - Environment variable list
   - Common issues and solutions

3. ✅ **docs/guides/configuration_migration.md** (Migration Guide)
   - Schema evolution explanation
   - Automatic vs manual migration
   - Step-by-step migration process
   - Troubleshooting guide

### Configuration Templates

4. ✅ **config/config.yaml.example** (Fully Annotated Example)
   - Complete schema with comments
   - All parameters documented
   - Default values shown

5. ✅ **config/config.yaml.local-dev** (Local Development Template)
   - Optimized for local testing
   - Auto-discovery enabled
   - Fail-fast error handling
   - Verbose logging

6. ✅ **config/config.yaml.hpc-production** (HPC Production Template)
   - Optimized for HPC environments
   - Robust retry logic
   - Compression enabled
   - Conservative error handling

---

## Implementation Checklist for Other Agents

### For Agent 1 (API Client)

- [ ] Implement `TellusClientConfig` class to extract config subset
- [ ] Use `resolve_server_url(config)` for URL precedence
- [ ] Use `resolve_api_key(config)` for authentication
- [ ] Read connection params: `timeout`, `verify_ssl`, `retry_*`
- [ ] Respect retry configuration in HTTP client
- [ ] Handle SSL verification flag correctly

### For Agent 2 (Error Handling)

- [ ] Implement `TellusErrorHandlingConfig` class
- [ ] Use `fail_on_error` to determine workflow halt behavior
- [ ] Implement `fallback_to_local` for failed uploads
- [ ] Configure logging based on `log_level`
- [ ] Implement network error retry logic
- [ ] Differentiate between network errors and other errors

### For Configuration Loader (Foundation)

- [ ] Implement `ConfigLoader` class with validation
- [ ] Implement environment variable parsing
- [ ] Implement configuration precedence resolution
- [ ] Implement legacy key normalization
- [ ] Implement three-tier validation (structural, semantic, business)
- [ ] Implement environment detection (local dev vs HPC)
- [ ] Apply environment-specific defaults
- [ ] Return validated config with warnings list

---

## Open Questions for Coordination

### Question 1: Pydantic vs Dict?

**Question**: Should the configuration be returned as a Pydantic model or dict?

**Options**:
- **Dict**: Simple, no dependencies, flexible
- **Pydantic**: Type-safe, automatic validation, better IDE support

**Recommendation**: Start with dict, migrate to Pydantic in Phase 2

### Question 2: Validation Timing?

**Question**: When should configuration be validated?

**Options**:
- **Snakemake startup**: Fail before any work starts
- **Per-script**: Validate when script needs config
- **Both**: Validate early, re-validate in scripts

**Recommendation**: Validate at Snakemake startup, scripts assume valid config

### Question 3: Auto-Discovery Scope?

**Question**: Should auto-discovery be enabled by default?

**Analysis**:
- **Pro**: Easier for local development
- **Con**: Security risk on shared systems
- **Con**: Slower startup

**Decision**: Default to `false`, explicitly enable for local dev

### Question 4: Migration Script Priority?

**Question**: When should migration script be implemented?

**Options**:
- **Phase 1**: Before other implementation (blocks workflow)
- **Phase 2**: After basic features work (nice-to-have)

**Recommendation**: Phase 2 - automatic migration works, manual migration documented

---

## Testing Requirements

### Unit Tests Needed

```python
# Configuration loading tests
def test_load_minimal_config()
def test_load_full_config()
def test_legacy_key_conversion()
def test_environment_variable_override()

# Validation tests
def test_validate_required_fields()
def test_validate_tellus_enabled_requires_url()
def test_validate_remote_deployment_false()
def test_validate_parameter_ranges()

# Precedence tests
def test_env_var_precedence()
def test_structured_key_precedence()
def test_legacy_key_fallback()

# Environment detection tests
def test_detect_hpc_environment()
def test_detect_local_dev_environment()
def test_apply_environment_defaults()
```

### Integration Tests Needed

```python
# End-to-end configuration loading
def test_load_and_validate_example_config()
def test_load_and_validate_hpc_config()
def test_load_and_validate_local_dev_config()

# Migration testing
def test_migrate_legacy_config()
def test_backward_compatibility()
```

---

## Next Steps

### Immediate (Phase 1)

1. **Agent 1**: Use configuration specs to implement API client
2. **Agent 2**: Use configuration specs to implement error handling
3. **Foundation**: Implement `ConfigLoader` class
4. **Foundation**: Write unit tests for configuration loading

### Near-Term (Phase 2)

1. Implement configuration migration script
2. Add configuration validation to Snakemake workflow
3. Write integration tests
4. Update documentation with validation examples

### Future (Phase 3)

1. Consider Pydantic models for type safety
2. Add JSON Schema validation support
3. Create configuration validation pre-commit hook
4. Add configuration change detection in CI/CD

---

## Summary

**Design Status**: ✅ COMPLETE

**Key Achievements**:
- ✅ Comprehensive configuration schema addressing all Agent 0 issues
- ✅ Backward compatibility with legacy keys
- ✅ Clear precedence rules for configuration sources
- ✅ Environment-specific defaults (local dev vs HPC)
- ✅ Complete validation strategy
- ✅ Migration guide and tools specification
- ✅ Example configurations for all use cases
- ✅ Integration specifications for Agents 1 & 2

**Files Created**:
1. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/CONFIGURATION_SCHEMA_DESIGN.md`
2. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/CONFIG_QUICK_REFERENCE.md`
3. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/config/config.yaml.example`
4. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/config/config.yaml.local-dev`
5. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/config/config.yaml.hpc-production`
6. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/guides/configuration_migration.md`
7. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/AGENT_3_COORDINATION_SUMMARY.md` (this file)

**Ready for**: Agent 1 (API Client), Agent 2 (Error Handling), Foundation Implementation

---

**END OF AGENT 3 COORDINATION SUMMARY**
