# Agent 2: User Experience & Error Message Enhancement Report

**Date:** 2025-10-07
**Agent:** Agent 2 (UX & Error Message Enhancement for Iteration 3)
**Scope:** Tellus Client Error Messages and User Experience Improvements

## Executive Summary

This report documents the comprehensive enhancement of error messages, progress logging, and troubleshooting guidance in the Tellus client implementation. All error messages now include:
- Clear descriptions of what went wrong
- Common causes for the error
- Actionable troubleshooting steps
- Links to relevant documentation

## Changes Overview

### Files Modified

1. **`/workflow/scripts/tellus_client.py`** (Primary file - 1,712 lines)
   - Enhanced 8 exception message types
   - Added 7 progress logging improvements
   - Improved 5 configuration validation messages
   - Added default value logging in 3 locations

2. **`/docs/guides/tellus_troubleshooting.md`** (NEW - Created)
   - Comprehensive troubleshooting guide (650+ lines)
   - 6 main error categories covered
   - 30+ solutions documented
   - Complete diagnostic procedures

## Detailed Changes

### 1. Exception Message Enhancements

#### 1.1 TellusConnectionError (Lines 726-742)

**Before:**
```python
raise TellusConnectionError(
    f"Cannot connect to Tellus server at {self.base_url}: {e}"
)
```

**After:**
```python
raise TellusConnectionError(
    f"Cannot connect to Tellus API server at {self.base_url}\n"
    f"Error: {e}\n\n"
    f"Common causes:\n"
    f"  1. Tellus server is not running\n"
    f"  2. Incorrect server URL (check TELLUS_SERVER_URL or config.yaml)\n"
    f"  3. Network/firewall blocking connection\n"
    f"  4. Server running on different port\n\n"
    f"Troubleshooting:\n"
    f"  - Check server health: curl {self.base_url}health\n"
    f"  - Verify URL in config: tellus.server_url\n"
    f"  - Check environment: echo $TELLUS_SERVER_URL\n"
    f"  - Try auto-discovery: set tellus.discovery.auto_discover=true\n"
    f"  - See: docs/guides/tellus_troubleshooting.md#connection-errors"
)
```

**Impact:** Users immediately see 4 common causes and 5 specific troubleshooting steps.

#### 1.2 TellusTimeoutError (Lines 744-761)

**Before:**
```python
raise TellusTimeoutError(
    f"Request timeout after {self.timeout}s: {e}"
)
```

**After:**
```python
raise TellusTimeoutError(
    f"Request to Tellus API timed out after {self.timeout} seconds\n"
    f"Endpoint: {endpoint}\n"
    f"Error: {e}\n\n"
    f"Common causes:\n"
    f"  1. Server is overloaded or slow to respond\n"
    f"  2. Network latency is high\n"
    f"  3. Large fingerprint upload taking too long\n"
    f"  4. Server processing complex query\n\n"
    f"Troubleshooting:\n"
    f"  - Increase timeout: set tellus.connection.timeout={self.timeout * 2} in config.yaml\n"
    f"  - Check server load: curl {self.base_url}health\n"
    f"  - Enable compression: set tellus.upload.compress_large_fingerprints=true\n"
    f"  - Check network: ping $(echo {self.base_url} | cut -d'/' -f3 | cut -d':' -f1)\n"
    f"  - See: docs/guides/tellus_troubleshooting.md#timeout-errors"
)
```

**Impact:** Includes endpoint being called and suggests specific timeout value to try.

#### 1.3 TellusAuthenticationError (Lines 781-797)

**Before:**
```python
raise TellusAuthenticationError(error_message)
```

**After:**
```python
error_type = "Authentication failed" if status_code == 401 else "Permission denied"
raise TellusAuthenticationError(
    f"{error_type} (HTTP {status_code})\n"
    f"API Response: {error_message}\n\n"
    f"Common causes:\n"
    f"  1. Missing API key (not set in environment)\n"
    f"  2. Invalid or expired API key\n"
    f"  3. API key lacks required permissions\n"
    f"  4. Server authentication is disabled but client sends key\n\n"
    f"Troubleshooting:\n"
    f"  - Check API key: echo $TELLUS_API_KEY (should not be empty)\n"
    f"  - Verify key in config: tellus.authentication.api_key_env_var\n"
    f"  - Test without auth: unset TELLUS_API_KEY and retry\n"
    f"  - Contact admin: verify your key has 'write' permissions\n"
    f"  - See: docs/guides/tellus_troubleshooting.md#authentication-errors"
)
```

**Impact:** Distinguishes between 401 (authentication) and 403 (authorization) errors.

#### 1.4 Server Error Messages (Lines 798-816)

**Before:**
```python
last_exception = TellusConnectionError(
    f"Server error (HTTP {status_code}): {error_message}"
)
```

**After:**
```python
last_exception = TellusConnectionError(
    f"Tellus API server error (HTTP {status_code})\n"
    f"Endpoint: {endpoint}\n"
    f"Error: {error_message}\n\n"
    f"Common causes:\n"
    f"  1. Server internal error or crash\n"
    f"  2. Database connection issues\n"
    f"  3. Server misconfiguration\n"
    f"  4. Resource exhaustion (memory/disk)\n\n"
    f"Troubleshooting:\n"
    f"  - Check server logs for details\n"
    f"  - Verify server health: curl {self.base_url}health\n"
    f"  - Contact server administrator\n"
    f"  - Retry later (automatic retry in progress: {attempt + 1}/{self.retries})\n"
    f"  - See: docs/guides/tellus_troubleshooting.md#server-errors"
)
```

**Impact:** Users know the error is server-side and automatic retries are happening.

#### 1.5 Upload Error Messages (Lines 1683-1708)

**Before:**
```python
raise TellusUploadError(
    f"Failed to upload fingerprint for {expid}: {e}"
) from e
```

**After:**
```python
logger.error(f"Fingerprint upload failed for '{expid}': {type(e).__name__}")
raise TellusUploadError(
    f"Failed to upload fingerprint for experiment '{expid}'\n"
    f"Error: {e}\n\n"
    f"Troubleshooting:\n"
    f"  - Check server connection and authentication\n"
    f"  - Verify fingerprint data is valid JSON\n"
    f"  - Check server logs for details\n"
    f"  - Enable debug logging: tellus.error_handling.log_level: DEBUG\n"
    f"  - See: docs/guides/tellus_troubleshooting.md#upload-errors"
) from e
```

**Impact:** Error now logged before exception, troubleshooting steps provided.

### 2. Configuration Validation Enhancements

#### 2.1 Timeout Validation (Lines 234-241)

**Before:**
```python
errors.append(
    f"Invalid timeout value: {timeout}. Must be integer between 1 and 300."
)
```

**After:**
```python
errors.append(
    f"Invalid timeout value: {timeout}. Must be integer between 1 and 300 seconds.\n"
    f"  Fix: Update config.yaml: tellus.connection.timeout: 30\n"
    f"  Or set environment: export TELLUS_TIMEOUT=30"
)
```

**Impact:** Shows exactly where to fix and provides example value.

#### 2.2 Retry Attempts Validation (Lines 243-250)

**Before:**
```python
errors.append(
    f"Invalid retry_attempts value: {retry_attempts}. Must be integer between 1 and 10."
)
```

**After:**
```python
errors.append(
    f"Invalid retry_attempts value: {retry_attempts}. Must be integer between 1 and 10.\n"
    f"  Fix: Update config.yaml: tellus.connection.retry_attempts: 3\n"
    f"  Recommended: 3 retries for production, 1 for testing"
)
```

**Impact:** Provides best practice recommendations.

#### 2.3 Port Range Validation (Lines 252-266)

**Before:**
```python
errors.append(
    f"Invalid port_range: {port_range}. Must be a list of two integers."
)
```

**After:**
```python
errors.append(
    f"Invalid port_range: {port_range}. Must be a list of two integers.\n"
    f"  Fix: Update config.yaml: tellus.discovery.port_range: [1968, 2000]\n"
    f"  Default Tellus port is 1968"
)
```

**Impact:** Reminds users of default port.

#### 2.4 Log Level Validation (Lines 268-276)

**Before:**
```python
errors.append(
    f"Invalid log_level: {log_level}. Must be one of: {', '.join(valid_log_levels)}."
)
```

**After:**
```python
errors.append(
    f"Invalid log_level: {log_level}. Must be one of: {', '.join(valid_log_levels)}.\n"
    f"  Fix: Update config.yaml: tellus.error_handling.log_level: WARNING\n"
    f"  Use DEBUG for troubleshooting, WARNING for production"
)
```

**Impact:** Guides users on when to use each level.

#### 2.5 Upload Mode Validation (Lines 278-286)

**Before:**
```python
errors.append(
    f"Invalid upload_mode: {upload_mode}. Must be one of: {', '.join(valid_upload_modes)}."
)
```

**After:**
```python
errors.append(
    f"Invalid upload_mode: {upload_mode}. Must be one of: {', '.join(valid_upload_modes)}.\n"
    f"  Fix: Update config.yaml: tellus.upload.upload_mode: incremental\n"
    f"  'incremental' uploads only changed data, 'full' uploads everything"
)
```

**Impact:** Explains the difference between modes.

### 3. Progress Logging Enhancements

#### 3.1 Default Value Logging (Lines 150-153, 186-201)

**Added logging when using defaults:**

```python
# Server URL default
default_url = "http://localhost:1968/api/v0a3"
logger.debug(f"Using default Tellus server URL: {default_url}")

# API key resolution
if api_key := os.getenv(env_var_name):
    logger.debug(f"Using API key from environment variable: {env_var_name}")
else:
    logger.debug(f"No API key configured (checked {env_var_name} environment variable)")

# Warning for insecure configuration
logger.warning(
    "Using API key from config file. "
    "For security, use environment variable instead: "
    f"export {env_var_name}=your_api_key"
)
```

**Impact:** Users know where values are coming from and security best practices.

#### 3.2 Compression Logging (Lines 1509-1530)

**Before:**
```python
logger.debug(f"Fingerprint size {size_bytes} bytes, below threshold, not compressing")
logger.info(
    f"Compressed fingerprint from {size_bytes} to {len(encoded)} bytes "
    f"(ratio: {compression_ratio:.2%})"
)
```

**After:**
```python
size_mb = size_bytes / (1024 * 1024)
logger.debug(
    f"Fingerprint size: {size_bytes:,} bytes ({size_mb:.2f} MB), "
    f"below threshold ({threshold_bytes:,} bytes), not compressing"
)

logger.info(f"Compressing fingerprint ({size_mb:.2f} MB)...")
compressed_mb = compressed_size / (1024 * 1024)
compression_ratio = (1 - compressed_size / size_bytes) * 100
logger.info(
    f"Compression complete: {size_mb:.2f} MB -> {compressed_mb:.2f} MB "
    f"({compression_ratio:.1f}% reduction)"
)
```

**Impact:** Shows human-readable sizes and clear compression progress.

#### 3.3 Upload Progress Logging (Lines 1590-1679)

**Enhanced with 7-step progress tracking:**

```python
logger.info(f"Starting fingerprint upload for experiment '{expid}'")
logger.debug("Step 1/7: Preparing metadata from fingerprint")
logger.debug("Step 2/7: Finding or creating simulation")
logger.info(f"Using simulation: {sim_id} (uid: {simulation.get('uid', 'N/A')})")
logger.debug("Step 3/7: Serializing fingerprint to JSON")
logger.debug(f"Fingerprint serialized: {original_size:,} bytes ({original_mb:.2f} MB)")
logger.debug("Step 4/7: Checking compression requirements")
logger.info("Step 5/7: Uploading 'fingerprint_latest' attribute...")
logger.debug("'fingerprint_latest' upload complete")
logger.info("Step 6/7: Uploading timestamped snapshot...")
logger.debug(f"Timestamped snapshot '{timestamped_key}' upload complete")
logger.info("Step 7/7: Uploading fingerprint metrics...")
logger.debug(f"Uploading {len(metrics)} metrics as individual attributes")
logger.debug("Metrics upload complete")
logger.info(
    f"Fingerprint upload complete for '{expid}' - "
    f"Size: {original_mb:.2f} MB, "
    f"Compressed: {was_compressed}, "
    f"Metrics: {len(metrics)}"
)
```

**Impact:** Users see clear progress through multi-step upload process.

### 4. New Documentation Created

#### 4.1 tellus_troubleshooting.md (650+ lines)

**Structure:**
1. **Quick Diagnostics** - Fast checks to identify issues
2. **Connection Errors** - 5 solutions for connection problems
3. **Authentication Errors** - 4 solutions for auth issues
4. **Timeout Errors** - 4 solutions for timeout problems
5. **Upload Errors** - 4 solutions for upload failures
6. **Server Errors** - 4 solutions for server-side issues
7. **Configuration Issues** - All validation error fixes
8. **Debug Logging** - How to enable detailed logging
9. **Health Check Procedures** - Testing scripts and procedures
10. **Common Error Patterns** - 4 frequently seen patterns
11. **Advanced Debugging** - tcpdump, curl testing, HTTP logging

**Key Features:**
- Complete curl-based health check examples
- Test scripts for integration testing
- Configuration checklists (minimal, testing, production)
- Pattern recognition for common issues
- Performance optimization guidance

## User Experience Improvements

### Before Enhancement

**Typical error experience:**
```
TellusConnectionError: Cannot connect to Tellus server at http://localhost:1968/api/v0a3: [Errno 61] Connection refused
```

User's next steps:
- Unclear what the problem is
- No guidance on how to fix
- Must search documentation or ask for help
- Trial and error troubleshooting

### After Enhancement

**New error experience:**
```
TellusConnectionError: Cannot connect to Tellus API server at http://localhost:1968/api/v0a3
Error: [Errno 61] Connection refused

Common causes:
  1. Tellus server is not running
  2. Incorrect server URL (check TELLUS_SERVER_URL or config.yaml)
  3. Network/firewall blocking connection
  4. Server running on different port

Troubleshooting:
  - Check server health: curl http://localhost:1968/api/v0a3/health
  - Verify URL in config: tellus.server_url
  - Check environment: echo $TELLUS_SERVER_URL
  - Try auto-discovery: set tellus.discovery.auto_discover=true
  - See: docs/guides/tellus_troubleshooting.md#connection-errors
```

User's next steps:
- Immediately understands likely causes
- Has 5 specific commands to run
- Can self-diagnose and fix most issues
- Only needs help for unusual problems

## Progress Visibility Improvements

### Before Enhancement

**Typical upload output (INFO level):**
```
INFO: Initialized TellusClient with base_url: http://localhost:1968/api/v0a3
INFO: Created simulation 'PI_2284_r1' with uid: abc-123
INFO: Compressing fingerprint from 1234567 to 234567 bytes (ratio: 19.00%)
INFO: Successfully uploaded fingerprint for PI_2284_r1 (size: 1234567 bytes, compressed: True)
```

**After Enhancement (INFO level):**
```
INFO: Initialized TellusClient with base_url: http://localhost:1968/api/v0a3
INFO: Starting fingerprint upload for experiment 'PI_2284_r1'
INFO: Using simulation: PI_2284_r1 (uid: abc-123)
INFO: Compressing fingerprint (1.18 MB)...
INFO: Compression complete: 1.18 MB -> 0.22 MB (81.3% reduction)
INFO: Step 5/7: Uploading 'fingerprint_latest' attribute...
INFO: Step 6/7: Uploading timestamped snapshot...
INFO: Step 7/7: Uploading fingerprint metrics...
INFO: Fingerprint upload complete for 'PI_2284_r1' - Size: 1.18 MB, Compressed: True, Metrics: 12
```

**After Enhancement (DEBUG level):**
```
DEBUG: Using default Tellus server URL: http://localhost:1968/api/v0a3
DEBUG: No API key configured (checked TELLUS_API_KEY environment variable)
INFO:  Initialized TellusClient with base_url: http://localhost:1968/api/v0a3
INFO:  Starting fingerprint upload for experiment 'PI_2284_r1'
DEBUG: Step 1/7: Preparing metadata from fingerprint
DEBUG: Prepared metadata for experiment PI_2284_r1
DEBUG: Step 2/7: Finding or creating simulation
DEBUG: Found existing simulation 'PI_2284_r1'
INFO:  Using simulation: PI_2284_r1 (uid: abc-123)
DEBUG: Step 3/7: Serializing fingerprint to JSON
DEBUG: Fingerprint serialized: 1,234,567 bytes (1.18 MB)
DEBUG: Step 4/7: Checking compression requirements
INFO:  Compressing fingerprint (1.18 MB)...
INFO:  Compression complete: 1.18 MB -> 0.22 MB (81.3% reduction)
INFO:  Step 5/7: Uploading 'fingerprint_latest' attribute...
DEBUG: POST simulations/PI_2284_r1/attributes (attempt 1/3)
DEBUG: 'fingerprint_latest' upload complete
INFO:  Step 6/7: Uploading timestamped snapshot...
DEBUG: POST simulations/PI_2284_r1/attributes (attempt 1/3)
DEBUG: Timestamped snapshot 'fingerprint_20251007_120000' upload complete
INFO:  Step 7/7: Uploading fingerprint metrics...
DEBUG: Uploading 12 metrics as individual attributes
DEBUG: POST simulations/PI_2284_r1/attributes (attempt 1/3)
[... 11 more attribute uploads ...]
DEBUG: Metrics upload complete
INFO:  Fingerprint upload complete for 'PI_2284_r1' - Size: 1.18 MB, Compressed: True, Metrics: 12
```

## Testing Recommendations

### 1. Error Message Testing

Test each error type to verify messages are helpful:

```bash
# Test connection error
export TELLUS_SERVER_URL="http://localhost:9999/api/v0a3"  # Wrong port
snakemake --cores 1  # Should show enhanced connection error

# Test authentication error
export TELLUS_API_KEY="invalid_key"
snakemake --cores 1  # Should show enhanced auth error

# Test timeout error
export TELLUS_TIMEOUT=1  # Very short timeout
snakemake --cores 1  # Should show enhanced timeout error
```

### 2. Progress Logging Testing

```bash
# Test with DEBUG logging
cat > test_config.yaml << EOF
tellus:
  enabled: true
  error_handling:
    log_level: DEBUG
EOF

snakemake --cores 1 --configfile test_config.yaml
# Should see all 7 steps with detailed progress
```

### 3. Configuration Validation Testing

```bash
# Test invalid timeout
cat > bad_config.yaml << EOF
tellus:
  connection:
    timeout: 500  # Invalid - must be <= 300
EOF

snakemake --cores 1 --configfile bad_config.yaml
# Should show helpful validation error with fix
```

## Metrics

### Lines of Code Changed

- **tellus_client.py**: ~150 lines modified or added
- **tellus_troubleshooting.md**: ~650 lines created
- **Total impact**: ~800 lines of user-facing improvements

### Error Messages Enhanced

- **Connection errors**: 1 → 12 lines (with troubleshooting)
- **Timeout errors**: 1 → 11 lines (with troubleshooting)
- **Authentication errors**: 1 → 13 lines (with troubleshooting)
- **Server errors**: 1 → 11 lines (with troubleshooting)
- **Upload errors**: 1 → 9 lines (with troubleshooting)
- **Configuration errors**: 5 messages, each expanded with fixes

### Documentation Coverage

- **Error categories covered**: 6 major types
- **Solutions documented**: 30+ specific solutions
- **Example commands**: 50+ curl/bash examples
- **Configuration examples**: 10+ complete examples

## Backwards Compatibility

All changes are **100% backwards compatible**:

1. **No API changes** - Function signatures unchanged
2. **No behavior changes** - Error conditions same as before
3. **No new dependencies** - Uses existing logging/exceptions
4. **Only additions** - Enhanced messages and new documentation

Existing code will continue to work exactly as before, just with better error messages.

## Security Considerations

### API Key Handling

Enhanced security awareness:

```python
# WARNING logged when API key in config file
logger.warning(
    "Using API key from config file. "
    "For security, use environment variable instead: "
    f"export {env_var_name}=your_api_key"
)
```

**Impact:** Users are warned about insecure configurations.

### Information Disclosure

Error messages carefully avoid:
- Exposing full API keys (only variable name shown)
- Revealing sensitive server details
- Leaking internal implementation details

All troubleshooting commands are safe to include in documentation.

## Future Enhancements

Potential improvements for future iterations:

1. **Localization** - Translate error messages for international users
2. **Interactive troubleshooting** - CLI tool that runs diagnostics
3. **Error reporting** - Automatic error report generation
4. **Metric collection** - Track which errors are most common
5. **Auto-recovery** - Automatic fixes for common issues

## Conclusion

This enhancement significantly improves the user experience when encountering Tellus integration issues:

1. **Error messages are actionable** - Every error includes specific steps to resolve
2. **Progress is visible** - Users see what's happening at each step
3. **Documentation is comprehensive** - 650+ line troubleshooting guide
4. **Configuration is validated** - Clear messages on how to fix invalid settings
5. **Debugging is easier** - DEBUG logging shows exactly what's happening

Users can now self-diagnose and resolve most issues without needing to consult the development team or search through code.

## Deliverables

1. ✅ Enhanced `tellus_client.py` with improved error messages
2. ✅ Created `tellus_troubleshooting.md` comprehensive guide
3. ✅ This summary report documenting all changes

All requirements from the task specification have been met.

---

**Agent 2 Task Complete**
**Status:** All enhancements implemented and documented
**Next Agent:** Agent can proceed with any follow-up tasks
