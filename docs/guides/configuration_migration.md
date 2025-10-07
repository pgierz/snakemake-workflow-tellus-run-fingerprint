# Configuration Migration Guide

This guide helps you migrate from legacy configuration formats to the new structured Tellus configuration schema.

## Overview

The Tellus fingerprinting workflow has evolved from a flat configuration structure to a more organized, nested structure. This guide covers:

1. Understanding the schema changes
2. Automatic migration (backward compatibility)
3. Manual migration steps
4. Validation and testing

## Schema Evolution

### Version 1.0 (Legacy - Deprecated)

The original configuration used flat keys:

```yaml
# Legacy configuration (v1.0)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."

output_dir: "fingerprints"
enable_remote_deployment: false

# Tellus configuration (flat)
tellus_api_url: "http://localhost:8000"
tellus_enabled: false
```

**Problems with v1.0:**
- No organized structure for Tellus settings
- Limited configurability
- Hard to add new features
- Inconsistent with other tools

### Version 2.0 (Current - Recommended)

The new configuration uses a structured approach:

```yaml
# Modern configuration (v2.0)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."

output_dir: "fingerprints"
enable_remote_deployment: false

# Tellus configuration (structured)
tellus:
  enabled: false
  server_url: "http://localhost:8000"
  connection:
    timeout: 30
    retry_attempts: 3
  error_handling:
    fail_on_error: false
```

**Benefits of v2.0:**
- Organized configuration by category
- Comprehensive settings for all features
- Clear defaults
- Extensible design

## Automatic Migration

**Good news**: The system automatically handles legacy configurations!

### How It Works

1. You keep using old keys (e.g., `tellus_api_url`)
2. System detects legacy keys
3. System converts to new structure internally
4. System shows deprecation warnings

### Example

Your old config:
```yaml
tellus_api_url: "http://localhost:8000"
tellus_enabled: true
```

When you run the workflow:
```
WARNING: 'tellus_api_url' is deprecated. Use 'tellus.server_url' instead.
WARNING: 'tellus_enabled' is deprecated. Use 'tellus.enabled' instead.
```

The workflow continues working with converted configuration.

### Legacy Key Mapping

| Legacy Key | New Key | Auto-Converted? |
|------------|---------|-----------------|
| `tellus_api_url` | `tellus.server_url` | ✅ Yes |
| `tellus_enabled` | `tellus.enabled` | ✅ Yes |

## Manual Migration (Recommended)

While automatic migration works, manually updating is recommended for:
- Cleaner configuration
- Access to new features
- No deprecation warnings
- Future-proofing

### Migration Steps

#### Step 1: Backup Current Config

```bash
cp config/config.yaml config/config.yaml.backup
```

#### Step 2: Use Migration Template

Choose a template based on your environment:

```bash
# Local development
cp config/config.yaml.local-dev config/config.yaml

# HPC production
cp config/config.yaml.hpc-production config/config.yaml

# General example
cp config/config.yaml.example config/config.yaml
```

#### Step 3: Transfer Your Settings

Copy your experiment definitions and paths:

**From** (old config):
```yaml
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: "/work/experiments/PI_2284_r1"

tellus_api_url: "http://localhost:8000"
tellus_enabled: true
```

**To** (new config):
```yaml
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: "/work/experiments/PI_2284_r1"

tellus:
  enabled: true
  server_url: "http://localhost:8000"
```

#### Step 4: Add New Features (Optional)

Take advantage of new configuration options:

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:8000"

  # NEW: Authentication configuration
  authentication:
    api_key_env_var: "TELLUS_API_KEY"

  # NEW: Connection tuning
  connection:
    timeout: 30
    retry_attempts: 5
    verify_ssl: true

  # NEW: Upload optimization
  upload:
    compress_large_fingerprints: true
    upload_mode: "incremental"

  # NEW: Error handling
  error_handling:
    fail_on_error: false
    log_level: "WARNING"
    fallback_to_local: true
```

#### Step 5: Validate Configuration

Test your new configuration:

```bash
# Dry-run to check syntax
snakemake -n discover_all

# Actual test
snakemake discover_all
```

### Migration Checklist

Use this checklist to ensure complete migration:

- [ ] Backed up original config
- [ ] Copied appropriate template
- [ ] Transferred experiment definitions
- [ ] Migrated `tellus_api_url` → `tellus.server_url`
- [ ] Migrated `tellus_enabled` → `tellus.enabled`
- [ ] Set up authentication (API key environment variable)
- [ ] Configured connection settings (timeout, retries)
- [ ] Configured upload settings (compression, mode)
- [ ] Configured error handling (fail behavior, logging)
- [ ] Validated configuration
- [ ] Tested with actual workflow run

## Configuration Precedence

Understanding precedence is crucial for correct configuration:

### Precedence Order (Highest to Lowest)

```
1. Environment Variables (TELLUS_*)
   ↓
2. tellus.server_url (structured config - preferred)
   ↓
3. tellus.api_url (alternative structured key)
   ↓
4. tellus_api_url (legacy flat key)
   ↓
5. Default values
```

### Practical Examples

#### Example 1: Environment Override

Config file:
```yaml
tellus:
  enabled: false
  server_url: "http://localhost:8000"
```

Environment:
```bash
export TELLUS_ENABLED=true
export TELLUS_SERVER_URL="https://tellus.production.com/api/v1"
```

**Result**: Tellus enabled with production URL (env vars win)

#### Example 2: Multiple URL Keys

Config file:
```yaml
tellus_api_url: "http://old-server:8000"  # Legacy key
tellus:
  api_url: "http://new-server:8001"       # Alternative key
  server_url: "http://preferred:8002"      # Preferred key
```

**Result**: Uses `http://preferred:8002` (server_url has highest priority)

#### Example 3: Partial Override

Config file:
```yaml
tellus:
  enabled: true
  server_url: "http://localhost:8000"
  connection:
    timeout: 10
```

Environment:
```bash
export TELLUS_TIMEOUT=60
```

**Result**: Uses timeout=60, all other settings from config

## Validation

### Pre-Migration Validation

Check your current config before migrating:

```bash
# View current effective configuration
snakemake --configfile config/config.yaml --config | grep -A20 tellus
```

### Post-Migration Validation

Verify the migrated configuration:

```bash
# Syntax check
snakemake -n discover_all

# Check for warnings
snakemake discover_all 2>&1 | grep WARNING

# Validate Tellus connection (when implemented)
# snakemake validate_tellus_connection
```

### Validation Errors

Common errors and solutions:

#### Error: "Missing required field: server_url"

```yaml
# WRONG: Enabled but no URL
tellus:
  enabled: true

# CORRECT: Provide URL when enabled
tellus:
  enabled: true
  server_url: "http://localhost:8000"
```

#### Error: "enable_remote_deployment must be false"

```yaml
# WRONG
enable_remote_deployment: true

# CORRECT
enable_remote_deployment: false  # Feature not implemented
```

#### Warning: "Experiment path does not exist"

```yaml
# Check path is correct
experiments:
  my_exp:
    path: "/correct/path/to/experiment"  # Fix path
```

## Environment-Specific Migration

### Local Development

For local development, migrate to:

```yaml
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
  connection:
    verify_ssl: false  # Self-signed certs OK
    timeout: 10        # Fast timeout
  discovery:
    auto_discover: true  # Find local server
  error_handling:
    fail_on_error: true  # Fail fast
    log_level: "DEBUG"   # Verbose
```

### HPC Production

For HPC systems, migrate to:

```yaml
tellus:
  enabled: true
  server_url: "https://tellus.dkrz.de/api/v1"  # Production URL
  authentication:
    api_key_env_var: "TELLUS_API_KEY"
  connection:
    verify_ssl: true     # Always verify
    timeout: 30
    retry_attempts: 5
  upload:
    compress_large_fingerprints: true
    upload_mode: "incremental"
  error_handling:
    fail_on_error: false  # Don't halt workflow
    log_level: "WARNING"
    fallback_to_local: true
```

## Automated Migration Tool

A migration script is available to automate the process:

```bash
# Run migration tool (when implemented)
python -m workflow.scripts.migrate_config \
  --input config/config.yaml \
  --output config/config_v2.yaml \
  --backup

# Review changes
diff config/config.yaml config/config_v2.yaml

# Apply migration
mv config/config_v2.yaml config/config.yaml
```

### Tool Features

- ✅ Backs up original configuration
- ✅ Converts legacy keys to new structure
- ✅ Preserves comments where possible
- ✅ Adds default values for new settings
- ✅ Validates migrated configuration
- ✅ Shows summary of changes

## Rollback Plan

If migration causes issues:

### Immediate Rollback

```bash
# Restore backup
cp config/config.yaml.backup config/config.yaml

# Verify restoration
snakemake discover_all
```

### Gradual Migration

Migrate incrementally:

1. **Phase 1**: Keep legacy keys, add new structure
   ```yaml
   # Both work during transition
   tellus_api_url: "http://localhost:8000"
   tellus:
     enabled: false
     server_url: "http://localhost:8000"
   ```

2. **Phase 2**: Remove legacy keys once validated
   ```yaml
   # Legacy keys removed
   tellus:
     enabled: false
     server_url: "http://localhost:8000"
   ```

## Deprecation Timeline

| Version | Legacy Support | Status |
|---------|---------------|--------|
| v1.0-v1.5 | Full support | Legacy keys work without warnings |
| v1.6-v1.9 | Deprecated | Legacy keys work with warnings |
| v2.0-v2.5 | Deprecated | Legacy keys work with warnings |
| v3.0+ | Removed | Legacy keys cause errors |

**Current Version**: v1.0 (Full backward compatibility)

## Troubleshooting

### Issue: Configuration loads but Tellus doesn't work

**Check precedence**: Environment variables might override config

```bash
# Check environment
env | grep TELLUS

# Unset if needed
unset TELLUS_ENABLED
unset TELLUS_SERVER_URL
```

### Issue: Warnings even after migration

**Cause**: Leftover legacy keys

```yaml
# Remove these entirely
# tellus_api_url: ...  # DELETE
# tellus_enabled: ...  # DELETE

# Keep only new structure
tellus:
  enabled: true
  server_url: "..."
```

### Issue: Config works locally but fails on HPC

**Cause**: Different environment defaults

```yaml
# Explicitly set all critical values (don't rely on defaults)
tellus:
  enabled: true
  server_url: "https://tellus.dkrz.de/api/v1"  # Explicit
  connection:
    verify_ssl: true  # Explicit for HPC
  authentication:
    api_key_env_var: "TELLUS_API_KEY"  # Explicit
```

## Getting Help

If you encounter issues during migration:

1. **Check warnings**: Read deprecation warnings carefully
2. **Consult examples**: Use provided templates as reference
3. **Validate early**: Test configuration before production use
4. **Check precedence**: Understand environment variable overrides
5. **Review docs**: See [Configuration Schema Design](../../CONFIGURATION_SCHEMA_DESIGN.md)

## Summary

**Quick Migration Steps**:
1. Backup: `cp config/config.yaml config/config.yaml.backup`
2. Choose template: `cp config/config.yaml.hpc-production config/config.yaml`
3. Edit: Transfer your settings to new structure
4. Validate: `snakemake -n discover_all`
5. Test: `snakemake discover_all`

**Key Changes**:
- `tellus_api_url` → `tellus.server_url`
- `tellus_enabled` → `tellus.enabled`
- New organized structure with categories
- More configuration options

**Remember**:
- Legacy configs still work (with warnings)
- Environment variables override everything
- Validate after migration
- Use templates for best practices

## See Also

- [CONFIGURATION_SCHEMA_DESIGN.md](../../CONFIGURATION_SCHEMA_DESIGN.md) - Complete specification
- [CONFIG_QUICK_REFERENCE.md](../../CONFIG_QUICK_REFERENCE.md) - Quick lookup
- [config.yaml.example](../../config/config.yaml.example) - Example configuration
- [config.yaml.hpc-production](../../config/config.yaml.hpc-production) - HPC template
- [config.yaml.local-dev](../../config/config.yaml.local-dev) - Development template
