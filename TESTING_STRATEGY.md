# Testing Strategy Document: Tellus API Client Implementation

**Project**: Snakemake Workflow: Tellus Run Fingerprinting
**Iteration**: 1 (Foundation & Architecture)
**Agent**: Agent 4 - Testing Strategy & Fixtures
**Last Updated**: 2025-10-07

---

## Executive Summary

This document defines a comprehensive testing strategy for the Tellus API client implementation. The strategy focuses on **design and planning** for Iteration 1, NOT actual test code implementation. Testing will cover critical areas identified in the coordination baseline:

- `experiment_id` → `expid` terminology mapping
- Configuration precedence (3 different key patterns)
- Error handling with custom exceptions
- Fingerprint YAML→JSON→Tellus roundtrip
- Integration with existing workflow patterns

**Target Coverage**: >80% overall, 100% for critical paths
**Testing Framework**: pytest + pytest-cov + httpx/respx
**Mocking Strategy**: respx for HTTP, monkeypatch for environment

---

## 1. Test File Structure

```
tests/
├── __init__.py
├── conftest.py                          # Shared fixtures and configuration
│
├── unit/                                # Unit tests (isolated components)
│   ├── __init__.py
│   ├── test_tellus_client.py            # HTTP client tests
│   ├── test_tellus_simulation_api.py    # Simulation API wrapper tests
│   ├── test_error_handling.py           # Exception and retry logic tests
│   ├── test_configuration.py            # Config loading and precedence tests
│   └── test_fingerprint_serialization.py # YAML→JSON conversion tests
│
├── integration/                         # Integration tests (component interaction)
│   ├── __init__.py
│   ├── test_tellus_upload_workflow.py   # End-to-end upload workflow
│   ├── test_configuration_precedence.py # Config override integration
│   └── test_error_scenarios.py          # Error handling integration
│
└── fixtures/                            # Test data and mock responses
    ├── __init__.py
    ├── mock_tellus_responses.json       # Canned HTTP responses
    ├── sample_fingerprints/             # Example fingerprint files
    │   ├── minimal.yaml
    │   ├── full_esm_tools.yaml
    │   ├── edge_case_empty.yaml
    │   └── edge_case_large.yaml
    └── test_configs/                    # Test configuration files
        ├── minimal_config.yaml
        ├── full_config.yaml
        ├── legacy_keys_config.yaml
        └── invalid_config.yaml
```

---

## 2. Unit Test Strategy

### 2.1 `test_tellus_client.py` - HTTP Client Tests

**Purpose**: Test low-level HTTP communication with Tellus API

**Test Cases**:

1. **Connection Initialization**
   ```python
   def test_client_init_with_base_url()
   def test_client_init_with_timeout()
   def test_client_init_with_auth_headers()
   def test_client_init_raises_on_invalid_url()
   ```

2. **Auto-Discovery (Port Scanning)**
   ```python
   def test_autodiscover_finds_tellus_on_default_port()
   def test_autodiscover_tries_alternate_ports()
   def test_autodiscover_raises_after_all_ports_fail()
   def test_autodiscover_respects_timeout()
   ```

3. **HTTP Request Methods**
   ```python
   def test_get_request_success()
   def test_post_request_with_json_payload()
   def test_put_request_updates_resource()
   def test_delete_request_removes_resource()
   def test_request_includes_custom_headers()
   ```

4. **Error Handling**
   ```python
   def test_network_error_raises_connection_exception()
   def test_timeout_raises_timeout_exception()
   def test_404_raises_not_found_exception()
   def test_500_raises_server_error_exception()
   ```

**Mocking Strategy**:
- Use `respx` to mock httpx responses
- Mock both successful and failure scenarios
- Test connection pooling and retry logic

**Example Pattern** (from `discover_experiment.py`):
```python
@respx.mock
def test_client_connects_to_tellus():
    route = respx.get("http://localhost:8000/api/health").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )

    client = TellusClient("http://localhost:8000")
    response = client.health_check()

    assert response["status"] == "ok"
    assert route.called
```

---

### 2.2 `test_tellus_simulation_api.py` - Simulation API Wrapper

**Purpose**: Test high-level Simulation API operations

**Critical Test**: `experiment_id` → `expid` Terminology Mapping
```python
def test_experiment_id_mapped_to_expid_on_create():
    """Critical: Verify experiment_id is sent as 'expid' to Tellus API"""
    client = TellusSimulationAPI("http://localhost:8000")

    # User provides 'experiment_id' (workflow terminology)
    simulation_data = {"experiment_id": "PI_2284_r1", "model": "FESOM-2.5"}

    with respx.mock:
        route = respx.post("http://localhost:8000/api/simulations/").mock(
            return_value=httpx.Response(201, json={"expid": "PI_2284_r1", "uid": "abc123"})
        )

        result = client.create_simulation(simulation_data)

        # Verify request payload used 'expid' (Tellus terminology)
        request_json = route.calls.last.request.json()
        assert "expid" in request_json
        assert request_json["expid"] == "PI_2284_r1"
        assert "experiment_id" not in request_json  # Should be mapped, not duplicated
```

**Test Cases**:

1. **Find Simulation by expid**
   ```python
   def test_find_simulation_by_expid_found()
   def test_find_simulation_by_expid_not_found()
   def test_find_simulation_handles_multiple_results()
   ```

2. **Create Simulation**
   ```python
   def test_create_simulation_success()
   def test_create_simulation_duplicate_raises_conflict()
   def test_create_simulation_validation_error_raises()
   def test_create_simulation_maps_terminology()  # CRITICAL
   ```

3. **Find-or-Create Pattern**
   ```python
   def test_find_or_create_returns_existing()
   def test_find_or_create_creates_new()
   def test_find_or_create_idempotent()
   ```

4. **Attribute Operations**
   ```python
   def test_update_simulation_attributes()
   def test_add_location_to_simulation()
   def test_register_files_bulk()
   ```

**Terminology Mapping Tests** (CRITICAL):
```python
@pytest.mark.parametrize("input_key,output_key", [
    ("experiment_id", "expid"),
    ("workflow_config", "attributes"),
    ("model_components", "components"),
])
def test_api_terminology_mapping(input_key, output_key):
    """Verify all workflow→Tellus terminology mappings"""
    # Test implementation
```

---

### 2.3 `test_error_handling.py` - Exception and Retry Logic

**Purpose**: Test custom exception hierarchy and retry mechanisms

**Test Cases**:

1. **Exception Hierarchy**
   ```python
   def test_tellus_exception_base_class()
   def test_connection_error_inherits_from_base()
   def test_api_error_includes_status_code()
   def test_not_found_error_includes_resource_id()
   def test_validation_error_includes_field_details()
   ```

2. **Retry Logic**
   ```python
   def test_retry_succeeds_on_second_attempt():
       """Simulate transient failure then success"""
       attempt_count = 0

       @respx.mock
       def mock_requests():
           nonlocal attempt_count
           attempt_count += 1
           if attempt_count == 1:
               return httpx.Response(500)
           return httpx.Response(200, json={"status": "ok"})

       client = TellusClient("http://localhost:8000", max_retries=3)
       result = client.get("/api/test")

       assert attempt_count == 2
       assert result["status"] == "ok"

   def test_retry_fails_after_max_attempts()
   def test_retry_uses_exponential_backoff()
   def test_retry_only_on_retryable_errors()  # 500, 502, 503, not 404
   ```

3. **HTTP Status → Exception Mapping**
   ```python
   @pytest.mark.parametrize("status_code,exception_class", [
       (404, TellusNotFoundError),
       (409, TellusConflictError),
       (422, TellusValidationError),
       (500, TellusServerError),
       (503, TellusServiceUnavailableError),
   ])
   def test_status_code_raises_correct_exception(status_code, exception_class)
   ```

4. **Error Message Formatting**
   ```python
   def test_error_message_includes_context()
   def test_error_message_includes_request_details()
   def test_error_message_sanitizes_sensitive_data()
   ```

---

### 2.4 `test_configuration.py` - Configuration Loading and Precedence

**Purpose**: Test configuration loading with 3 key pattern support

**Critical Test**: Configuration Precedence
```python
def test_configuration_precedence_order():
    """Critical: Test 3-level key pattern precedence

    Priority (highest to lowest):
    1. Environment variables (TELLUS_API_URL)
    2. Config file 'tellus_api_url'
    3. Config file 'api_url'
    4. Default value
    """
    # Set all three sources
    os.environ["TELLUS_API_URL"] = "http://env.example.com"
    config_data = {
        "tellus_api_url": "http://config-tellus.example.com",
        "api_url": "http://config-api.example.com"
    }

    config = TellusConfig.load(config_data)

    # Environment variable should win
    assert config.api_url == "http://env.example.com"

    # Test other precedence scenarios...
```

**Test Cases**:

1. **Configuration Loading**
   ```python
   def test_load_from_yaml_file()
   def test_load_from_dict()
   def test_load_from_environment_only()
   def test_missing_config_file_raises()
   ```

2. **Precedence Order** (CRITICAL)
   ```python
   def test_env_overrides_config_file()
   def test_tellus_prefix_overrides_generic()
   def test_fallback_to_default_value()
   def test_all_three_config_key_patterns()  # tellus_*, config specific, generic
   ```

3. **Validation**
   ```python
   def test_required_fields_validated()
   def test_url_format_validated()
   def test_port_range_validated()
   def test_timeout_value_validated()
   ```

4. **Environment Variable Support**
   ```python
   @pytest.mark.parametrize("env_var,config_key", [
       ("TELLUS_API_URL", "api_url"),
       ("TELLUS_TIMEOUT", "timeout"),
       ("TELLUS_MAX_RETRIES", "max_retries"),
   ])
   def test_environment_variable_mapping(env_var, config_key, monkeypatch)
   ```

**Key Patterns to Test**:
```yaml
# Pattern 1: Tellus-specific prefix (highest precedence in config)
tellus_api_url: "http://example.com"

# Pattern 2: Generic naming (lower precedence)
api_url: "http://example.com"

# Pattern 3: Environment override (highest precedence overall)
# TELLUS_API_URL=http://example.com
```

---

### 2.5 `test_fingerprint_serialization.py` - YAML→JSON→Tellus Roundtrip

**Purpose**: Test fingerprint format conversion and data integrity

**Critical Test**: Roundtrip Conversion
```python
def test_fingerprint_yaml_to_json_to_tellus_roundtrip():
    """Critical: Ensure no data loss in conversion chain"""
    # Load example fingerprint (from example_esm_tools_watcher.py pattern)
    original_yaml = Path("tests/fixtures/sample_fingerprints/full_esm_tools.yaml")
    fingerprint = load_fingerprint_yaml(original_yaml)

    # Convert to JSON
    json_data = fingerprint.to_json()

    # Convert to Tellus format
    tellus_payload = map_to_tellus_format(json_data)

    # Verify critical fields preserved
    assert tellus_payload["expid"] == fingerprint.experiment_id
    assert tellus_payload["workflow_system"] == fingerprint.workflow_system
    assert len(tellus_payload["locations"]) == len(fingerprint.locations)

    # Verify terminology mapping
    assert "expid" in tellus_payload  # Tellus terminology
    assert "experiment_id" not in tellus_payload  # Workflow terminology removed
```

**Test Cases**:

1. **Format Conversion**
   ```python
   def test_runfingerprint_to_dict()
   def test_runfingerprint_to_json()
   def test_runfingerprint_to_yaml()
   def test_json_to_yaml_preserves_structure()
   ```

2. **Field Mapping**
   ```python
   def test_observed_files_mapped_to_simulation_files()
   def test_phases_mapped_to_workflow_entities()
   def test_locations_mapped_to_location_entities()
   def test_temporal_info_preserved()
   ```

3. **Data Integrity**
   ```python
   def test_datetime_serialization()
   def test_path_serialization()
   def test_enum_serialization()
   def test_nested_dict_serialization()
   ```

4. **Edge Cases**
   ```python
   def test_empty_fingerprint_serialization()
   def test_minimal_fingerprint_serialization()
   def test_large_fingerprint_performance()
   def test_unicode_in_paths()
   ```

---

## 3. Integration Test Strategy

### 3.1 `test_tellus_upload_workflow.py` - End-to-End Upload

**Purpose**: Test complete fingerprint upload workflow

**Requirements**:
- Mock Tellus API server OR use test mode
- Real fingerprint files from `example_esm_tools_watcher.py`
- Snakemake integration mocking

**Test Workflow**:
```python
def test_complete_upload_workflow(tmp_path):
    """End-to-end: Read fingerprint → Upload → Verify"""

    # 1. Setup: Create test fingerprint
    fingerprint_path = tmp_path / "fingerprint.yaml"
    create_test_fingerprint(fingerprint_path, experiment_id="TEST_001")

    # 2. Mock Tellus API
    with respx.mock:
        # Mock simulation creation
        create_route = respx.post("http://localhost:8000/api/simulations/").mock(
            return_value=httpx.Response(201, json={
                "expid": "TEST_001",
                "uid": "sim_123"
            })
        )

        # Mock location creation
        loc_route = respx.post("http://localhost:8000/api/locations/").mock(
            return_value=httpx.Response(201, json={"uid": "loc_456"})
        )

        # 3. Execute upload
        uploader = TellusUploader("http://localhost:8000")
        result = uploader.upload_fingerprint(fingerprint_path)

        # 4. Verify
        assert result["simulation_id"] == "sim_123"
        assert create_route.called
        assert loc_route.called

        # Verify request used correct terminology
        sim_request = create_route.calls.last.request.json()
        assert "expid" in sim_request
```

**Test Cases**:

1. **Successful Upload**
   ```python
   def test_upload_new_simulation()
   def test_upload_updates_existing_simulation()
   def test_upload_creates_all_locations()
   def test_upload_registers_all_files()
   ```

2. **Partial Failures**
   ```python
   def test_upload_simulation_succeeds_locations_fail()
   def test_upload_retries_on_transient_failure()
   def test_upload_rollback_on_critical_error()
   ```

3. **Output Verification**
   ```python
   def test_output_files_match_snakemake_expectations()
   def test_generates_tellus_simulation_id_file()
   def test_generates_registration_log()
   ```

---

### 3.2 `test_configuration_precedence.py` - Configuration Integration

**Purpose**: Test configuration precedence in real scenarios

**Test Cases**:

1. **All Config Key Combinations**
   ```python
   @pytest.mark.parametrize("scenario", [
       {"env": {"TELLUS_API_URL": "http://env.com"}, "file": {"api_url": "http://file.com"}, "expected": "http://env.com"},
       {"env": {}, "file": {"tellus_api_url": "http://tellus.com", "api_url": "http://generic.com"}, "expected": "http://tellus.com"},
       # ... more scenarios
   ])
   def test_config_precedence_scenario(scenario, monkeypatch)
   ```

2. **Auto-Discovery Behavior**
   ```python
   def test_autodiscovery_with_config_override()
   def test_autodiscovery_disabled_when_url_explicit()
   ```

---

### 3.3 `test_error_scenarios.py` - Error Handling Integration

**Purpose**: Test error handling in realistic failure scenarios

**Test Cases**:

1. **Tellus Server Down**
   ```python
   def test_graceful_failure_when_server_unreachable()
   def test_queues_uploads_for_retry()
   ```

2. **Authentication Failure**
   ```python
   def test_unauthorized_raises_auth_error()
   def test_expired_token_refreshes()
   ```

3. **Network Timeout**
   ```python
   def test_timeout_during_large_upload()
   def test_resume_after_network_interruption()
   ```

4. **Invalid Fingerprint Data**
   ```python
   def test_validation_error_on_malformed_fingerprint()
   def test_missing_required_fields()
   ```

---

## 4. Test Fixtures Design

### 4.1 Mock Tellus API Responses (`mock_tellus_responses.json`)

```json
{
  "simulation_create_success": {
    "expid": "PI_2284_r1",
    "uid": "sim_abc123",
    "model_id": "FESOM-2.5",
    "workflow_system": "esm-tools",
    "status": "running",
    "created_at": "2025-10-07T12:00:00Z"
  },

  "simulation_find_success": {
    "results": [
      {
        "expid": "PI_2284_r1",
        "uid": "sim_abc123",
        "status": "running"
      }
    ],
    "count": 1
  },

  "simulation_not_found": {
    "detail": "Simulation with expid 'UNKNOWN' not found",
    "error_code": "SIMULATION_NOT_FOUND"
  },

  "validation_error": {
    "detail": [
      {
        "loc": ["body", "expid"],
        "msg": "field required",
        "type": "value_error.missing"
      }
    ]
  },

  "server_error": {
    "detail": "Internal server error",
    "error_code": "INTERNAL_ERROR"
  },

  "location_create_success": {
    "uid": "loc_xyz789",
    "simulation_id": "sim_abc123",
    "location_name": "experiment_local",
    "physical_path": "/work/ab0246/a270077/PI_2284_r1",
    "protocol": "file"
  },

  "file_register_success": {
    "uid": "file_def456",
    "path": "/work/ab0246/a270077/PI_2284_r1/outdata/fesom/output.nc",
    "size_bytes": 1024000,
    "content_type": "model_output"
  }
}
```

### 4.2 Sample Fingerprints

**Minimal Fingerprint** (`minimal.yaml`):
```yaml
run_id: "test_minimal"
workflow_system: "esm-tools"
experiment_id: "TEST_MINIMAL"
observation_start: "2025-10-07T10:00:00"
observation_end: "2025-10-07T11:00:00"
phases: []
observed_files: []
locations:
  - location_name: "test_local"
    protocol: "file"
    base_path: "/tmp/test"
model_components: []
workflow_config: {}
```

**Full ESM-Tools Fingerprint** (`full_esm_tools.yaml`):
Based on `example_esm_tools_watcher.py` output:
```yaml
run_id: "PI_2284_r1_abc123"
workflow_system: "esm-tools"
experiment_id: "PI_2284_r1"
observation_start: "2025-10-07T10:00:00"
observation_end: "2025-10-07T14:30:00"

phases:
  - phase_id: "prepare"
    name: "Preparation"
    status: "COMPLETED"
    start_time: "2025-10-07T10:05:00"
    end_time: "2025-10-07T10:10:00"
    dependencies: []
    log_files: ["/work/.../run_20251007/prepare.log"]

  - phase_id: "compute"
    name: "Model Computation"
    status: "RUNNING"
    start_time: "2025-10-07T10:15:00"
    dependencies: ["prepare"]
    log_files: ["/work/.../run_20251007/PI_2284_r1_compute_20251007_12345.log"]

observed_files:
  - path: "/work/.../outdata/fesom/PI_2284_r1_fesom_20250101.nc"
    classification: "OUTPUT"
    component: "fesom"
    size_bytes: 1024000
    temporal_info:
      format: "daily"
      year: 2025
      month: 1
      day: 1
      date: "2025-01-01"
    location_name: "experiment_local"

  - path: "/work/.../restart/fesom/restart_PI_2284_r1_20250101.nc"
    classification: "RESTART"
    component: "fesom"
    size_bytes: 512000
    location_name: "experiment_local"

locations:
  - location_name: "experiment_local"
    protocol: "file"
    base_path: "/work/ab0246/a270077/PI_2284_r1"
    metadata:
      type: "experiment_root"

  - location_name: "pool_directory"
    protocol: "file"
    base_path: "/pool/data"
    metadata:
      type: "input_pool"

workflow_config:
  general:
    experiment_name: "PI_2284_r1"
    esm_tools_version: "6.0.0"
  components:
    fesom:
      version: "2.5"
      resolution: "CORE2"

model_components: ["fesom", "echam6"]
code_version: "esm-tools=6.0.0, fesom=2.5, echam6=6.3"
```

**Edge Case: Empty** (`edge_case_empty.yaml`):
```yaml
run_id: "empty_test"
workflow_system: "unknown"
experiment_id: "EMPTY_TEST"
observation_start: "2025-10-07T10:00:00"
phases: []
observed_files: []
locations: []
model_components: []
workflow_config: {}
```

**Edge Case: Large** (`edge_case_large.yaml`):
Generate programmatically with 1000+ files, 50+ phases for performance testing.

### 4.3 Test Configurations

**Minimal Config** (`minimal_config.yaml`):
```yaml
tellus_api_url: "http://localhost:8000"
```

**Full Config** (`full_config.yaml`):
```yaml
# Tellus-specific keys (highest precedence)
tellus_api_url: "http://tellus.example.com:8000"
tellus_timeout: 30
tellus_max_retries: 3
tellus_auto_register: true

# Generic keys (lower precedence if tellus_* present)
api_url: "http://generic.example.com:8000"  # Ignored if tellus_api_url present
timeout: 60  # Ignored if tellus_timeout present

# Other configuration
experiments:
  - experiment_id: "PI_2284_r1"
    workflow_system: "esm-tools"
    path: "/work/ab0246/a270077/PI_2284_r1"
```

**Legacy Keys Config** (`legacy_keys_config.yaml`):
```yaml
# Old naming convention (should still work)
api_url: "http://legacy.example.com:8000"
timeout: 45
max_retries: 5

experiments:
  - experiment_id: "LEGACY_EXP"
    workflow_system: "esm-tools"
    path: "/archive/legacy_exp"
```

**Invalid Config** (`invalid_config.yaml`):
```yaml
# Missing required fields
tellus_timeout: "not_a_number"
tellus_api_url: "invalid-url-format"
max_retries: -1  # Invalid value
```

---

## 5. Mocking Strategy

### 5.1 HTTP Request Mocking

**Tool**: `respx` (for httpx) or `responses` (for requests)

**Recommendation**: Use `respx` (modern, async-compatible)

```python
import respx
import httpx

@respx.mock
def test_example():
    # Mock specific route
    route = respx.post("http://localhost:8000/api/simulations/").mock(
        return_value=httpx.Response(201, json={"expid": "TEST", "uid": "123"})
    )

    # Execute code that makes request
    client = TellusClient("http://localhost:8000")
    result = client.create_simulation({"expid": "TEST"})

    # Verify
    assert route.called
    assert result["uid"] == "123"
```

**Mock Patterns**:
- **Success responses**: Return 200/201 with JSON
- **Error responses**: Return 4xx/5xx with error details
- **Transient failures**: Use side_effect for retry testing
- **Timeout simulation**: Use side_effect to raise `httpx.TimeoutException`

### 5.2 File System Mocking

**Tool**: pytest's `tmp_path` fixture

```python
def test_load_fingerprint(tmp_path):
    # Create temporary test file
    fingerprint_file = tmp_path / "fingerprint.yaml"
    fingerprint_file.write_text("""
    run_id: "test"
    experiment_id: "TEST_001"
    workflow_system: "esm-tools"
    """)

    # Test loading
    fingerprint = load_fingerprint_yaml(fingerprint_file)
    assert fingerprint.experiment_id == "TEST_001"
```

### 5.3 Environment Variable Mocking

**Tool**: pytest's `monkeypatch` fixture

```python
def test_env_override(monkeypatch):
    # Set environment variable
    monkeypatch.setenv("TELLUS_API_URL", "http://env.example.com")

    # Load config
    config = TellusConfig.load({})

    # Verify environment variable used
    assert config.api_url == "http://env.example.com"
```

### 5.4 Snakemake Globals Mocking

**Tool**: Mock `snakemake` object (following `discover_experiment.py` pattern)

```python
from types import SimpleNamespace

def test_snakemake_script(tmp_path):
    # Create mock snakemake object
    mock_snakemake = SimpleNamespace(
        params=SimpleNamespace(
            experiment_id="TEST_001",
            experiment_config={"workflow_system": "esm-tools", "path": "/tmp/test"}
        ),
        output=SimpleNamespace(
            flag=tmp_path / "discovered.flag",
            config=tmp_path / "config.yaml"
        )
    )

    # Inject into globals
    globals()['snakemake'] = mock_snakemake

    # Run script logic
    # ...
```

---

## 6. Coverage Metrics

### 6.1 Coverage Targets

**Overall Target**: >80% code coverage

**Critical Paths - 100% Coverage Required**:
1. Configuration loading and validation
2. Exception raising and handling
3. `experiment_id` → `expid` terminology mapping
4. Fingerprint serialization (YAML→JSON→Tellus)
5. HTTP request/response handling

**Medium Priority - >90% Coverage**:
- API wrapper methods
- Retry logic
- Auto-discovery logic

**Lower Priority - >70% Coverage**:
- Utility functions
- Logging code
- CLI interface

### 6.2 Coverage Tools

**Tool**: `pytest-cov`

**Usage**:
```bash
# Run tests with coverage
pytest --cov=tellus_client --cov-report=html --cov-report=term

# Coverage for specific module
pytest tests/unit/test_tellus_client.py --cov=tellus_client.client

# Fail if coverage below threshold
pytest --cov=tellus_client --cov-fail-under=80
```

**Coverage Configuration** (`.coveragerc`):
```ini
[run]
source = tellus_client
omit =
    */tests/*
    */venv/*
    */__pycache__/*

[report]
precision = 2
show_missing = True
skip_covered = False

[html]
directory = htmlcov
```

### 6.3 Coverage Reporting

**CI Integration**: Generate coverage reports in CI/CD

```yaml
# GitHub Actions example
- name: Run tests with coverage
  run: |
    pytest --cov=tellus_client --cov-report=xml --cov-report=term

- name: Upload coverage to Codecov
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml
    fail_ci_if_error: true
```

**Local Development**:
```bash
# Generate HTML report
pytest --cov=tellus_client --cov-report=html
open htmlcov/index.html  # View in browser
```

---

## 7. Test Data Generation

### 7.1 Generate Sample Fingerprints

**Script**: `tests/fixtures/generate_fingerprints.py`

```python
#!/usr/bin/env python3
"""Generate sample fingerprints for testing using example_esm_tools_watcher.py"""

import sys
from pathlib import Path
import yaml

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from example_esm_tools_watcher import EsmToolsWatcher
from workflow_watcher_interface import PhaseStatus

def generate_minimal_fingerprint(output_path: Path):
    """Generate minimal test fingerprint"""
    from workflow_watcher_interface import RunFingerprint
    from datetime import datetime

    fingerprint = RunFingerprint(
        run_id="test_minimal",
        workflow_system="esm-tools",
        experiment_id="TEST_MINIMAL",
        observation_start=datetime.now()
    )

    with open(output_path, 'w') as f:
        yaml.dump(fingerprint.to_dict(), f)

def generate_full_fingerprint(output_path: Path, experiment_path: Path):
    """Generate full fingerprint from real experiment"""
    watcher = EsmToolsWatcher(experiment_path)
    watcher.discover_experiment()
    watcher.start_monitoring()
    watcher.poll_status()

    fingerprint = watcher.extract_fingerprint()

    with open(output_path, 'w') as f:
        yaml.dump(fingerprint.to_dict(), f)

if __name__ == "__main__":
    fixtures_dir = Path(__file__).parent / "sample_fingerprints"
    fixtures_dir.mkdir(exist_ok=True)

    # Generate minimal
    generate_minimal_fingerprint(fixtures_dir / "minimal.yaml")

    # Generate full (if experiment exists)
    # generate_full_fingerprint(
    #     fixtures_dir / "full_esm_tools.yaml",
    #     Path("/work/ab0246/a270077/PI_2284_r1")
    # )
```

### 7.2 Mock Response Generator

**Script**: `tests/fixtures/generate_mock_responses.py`

```python
#!/usr/bin/env python3
"""Generate mock Tellus API responses"""

import json
from datetime import datetime

def generate_mock_responses():
    """Generate mock_tellus_responses.json"""
    responses = {
        "simulation_create_success": {
            "expid": "PI_2284_r1",
            "uid": "sim_abc123",
            "model_id": "FESOM-2.5",
            "workflow_system": "esm-tools",
            "status": "running",
            "created_at": datetime.now().isoformat()
        },
        # ... (see section 4.1 for full structure)
    }

    output_path = Path(__file__).parent / "mock_tellus_responses.json"
    with open(output_path, 'w') as f:
        json.dump(responses, f, indent=2)

if __name__ == "__main__":
    generate_mock_responses()
```

### 7.3 Configuration Generator

**Script**: `tests/fixtures/generate_configs.py`

```python
#!/usr/bin/env python3
"""Generate test configuration files"""

import yaml
from pathlib import Path

def generate_configs():
    configs = {
        "minimal_config.yaml": {
            "tellus_api_url": "http://localhost:8000"
        },
        "full_config.yaml": {
            "tellus_api_url": "http://tellus.example.com:8000",
            "tellus_timeout": 30,
            "tellus_max_retries": 3,
            # ... (see section 4.3)
        },
        # ... more configs
    }

    output_dir = Path(__file__).parent / "test_configs"
    output_dir.mkdir(exist_ok=True)

    for filename, config_data in configs.items():
        with open(output_dir / filename, 'w') as f:
            yaml.dump(config_data, f)

if __name__ == "__main__":
    generate_configs()
```

---

## 8. Integration with Agent Designs

### 8.1 Integration with Agent 1 (API Design)

**Test Requirements**:
- Validate API client matches Agent 1's interface design
- Test all endpoint wrappers defined by Agent 1
- Verify request/response schemas align

**Coordination Points**:
```python
# Agent 1 defines:
class TellusSimulationAPI:
    def find_simulation_by_expid(self, expid: str) -> Optional[Dict]
    def create_simulation(self, data: Dict) -> Dict
    def update_simulation(self, sim_id: str, data: Dict) -> Dict

# Agent 4 tests:
def test_api_methods_match_agent1_design():
    """Verify API methods match Agent 1 specification"""
    api = TellusSimulationAPI("http://localhost:8000")

    # Test signatures match
    assert hasattr(api, 'find_simulation_by_expid')
    assert hasattr(api, 'create_simulation')
    assert hasattr(api, 'update_simulation')
```

### 8.2 Integration with Agent 2 (Error Handling)

**Test Requirements**:
- Test all exception classes defined by Agent 2
- Verify retry logic implementation
- Test error propagation

**Coordination Points**:
```python
# Agent 2 defines:
class TellusException(Exception): pass
class TellusConnectionError(TellusException): pass
class TellusAPIError(TellusException): pass

# Agent 4 tests:
def test_exception_hierarchy_from_agent2():
    """Verify exception classes match Agent 2 design"""
    assert issubclass(TellusConnectionError, TellusException)
    assert issubclass(TellusAPIError, TellusException)

def test_retry_logic_from_agent2():
    """Test retry decorator from Agent 2"""
    @retry_on_error(max_attempts=3)
    def flaky_operation():
        # ...

    # Test retry behavior
```

### 8.3 Integration with Agent 3 (Configuration)

**Test Requirements**:
- Test configuration loading as designed by Agent 3
- Verify precedence rules match Agent 3 specification
- Test validation logic

**Coordination Points**:
```python
# Agent 3 defines:
class TellusConfig:
    def load(self, config_data: Dict) -> 'TellusConfig'
    def validate(self) -> None
    # Precedence: ENV > tellus_* > generic > default

# Agent 4 tests:
def test_config_matches_agent3_spec():
    """Verify config implementation matches Agent 3 design"""
    config = TellusConfig.load({"tellus_api_url": "http://test.com"})

    # Test precedence as designed by Agent 3
    assert config.api_url == "http://test.com"
```

---

## 9. CI/CD Integration Recommendations

### 9.1 Test Execution in CI

**GitHub Actions** (`.github/workflows/test.yml`):
```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.9", "3.10", "3.11"]

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install dependencies
        run: |
          pip install -e .
          pip install pytest pytest-cov respx

      - name: Run unit tests
        run: pytest tests/unit/ -v --cov=tellus_client --cov-report=xml

      - name: Run integration tests
        run: pytest tests/integration/ -v

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

### 9.2 Test Quality Gates

**Pre-commit Hooks** (`.pre-commit-config.yaml`):
```yaml
repos:
  - repo: local
    hooks:
      - id: pytest-check
        name: pytest-check
        entry: pytest
        language: system
        pass_filenames: false
        always_run: true
        args: ["-x", "--tb=short"]
```

**Makefile**:
```makefile
.PHONY: test test-unit test-integration coverage

test: test-unit test-integration

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

coverage:
	pytest --cov=tellus_client --cov-report=html --cov-report=term
	open htmlcov/index.html
```

---

## 10. Dependencies

### 10.1 Testing Framework Dependencies

**Required** (`requirements-test.txt`):
```txt
# Core testing
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-asyncio>=0.21.0  # If async tests needed

# HTTP mocking
respx>=0.20.0  # For httpx
httpx>=0.24.0

# Fixtures and utilities
pytest-mock>=3.11.1
freezegun>=1.2.2  # For datetime mocking
faker>=19.0.0  # For test data generation

# Code quality
black>=23.7.0
flake8>=6.0.0
mypy>=1.4.0
```

**Optional** (for advanced testing):
```txt
# Performance testing
pytest-benchmark>=4.0.0

# Parallel execution
pytest-xdist>=3.3.1

# Property-based testing
hypothesis>=6.82.0
```

### 10.2 Runtime Dependencies

**From existing codebase**:
```txt
# Already used in project
pyyaml>=6.0
httpx>=0.24.0  # Or requests if chosen instead

# May be needed
pydantic>=2.0.0  # For data validation
```

### 10.3 Installation

```bash
# Install test dependencies
pip install -r requirements-test.txt

# Or with development dependencies
pip install -e ".[dev]"
```

**setup.py extras**:
```python
setup(
    # ...
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-cov>=4.1.0',
            'respx>=0.20.0',
            'pytest-mock>=3.11.1',
        ],
        'test': [  # Minimal test dependencies
            'pytest>=7.4.0',
            'respx>=0.20.0',
        ]
    }
)
```

---

## 11. Verification Checklist

### 11.1 Against Coordination Baseline

- [x] **Documented use cases covered**: Tests verify documented workflow patterns from `tellus_integration.md`
- [x] **Terminology mappings tested**: `experiment_id` → `expid` has dedicated test cases (Section 2.2)
- [x] **Project conventions followed**: Test structure follows `discover_experiment.py` patterns
- [x] **Error scenarios comprehensive**: All failure modes tested (Section 3.3)

### 11.2 Critical Areas Coverage

- [x] **Configuration precedence**: 3-level precedence tested (Section 2.4)
- [x] **Terminology mapping**: `experiment_id` → `expid` critical test (Section 2.2)
- [x] **Error handling**: Exception hierarchy and retry logic (Section 2.3)
- [x] **Roundtrip conversion**: YAML→JSON→Tellus data integrity (Section 2.5)

### 11.3 Test Quality Standards

- [x] **Unit tests isolated**: Each test mocks external dependencies
- [x] **Integration tests realistic**: Use real fingerprint formats
- [x] **Fixtures comprehensive**: Cover minimal, full, and edge cases
- [x] **Mocking strategy clear**: respx for HTTP, monkeypatch for env
- [x] **Coverage targets defined**: >80% overall, 100% critical paths

### 11.4 Agent Coordination

- [x] **Agent 1 (API Design)**: Test interface matches API design
- [x] **Agent 2 (Error Handling)**: Test exception hierarchy and retry
- [x] **Agent 3 (Configuration)**: Test config loading and precedence
- [x] **Agent 0 (Coordination)**: Addresses all identified critical tests

---

## 12. Next Steps (Future Iterations)

**Iteration 2 - Test Implementation**:
1. Implement unit tests (Sections 2.1-2.5)
2. Implement integration tests (Sections 3.1-3.3)
3. Generate test fixtures (Section 4)
4. Set up CI/CD (Section 9)

**Iteration 3 - Advanced Testing**:
1. Property-based testing with hypothesis
2. Performance benchmarking
3. Load testing for batch uploads
4. Security testing (auth, input validation)

**Iteration 4 - Test Maintenance**:
1. Regression test suite
2. Compatibility testing across Python versions
3. Mock Tellus server for integration tests
4. End-to-end testing in staging environment

---

## 13. Summary

This testing strategy provides:

1. **Comprehensive Coverage**: Unit + integration tests covering all critical paths
2. **Clear Structure**: Organized test files following pytest conventions
3. **Realistic Fixtures**: Sample data based on actual fingerprint formats
4. **Agent Coordination**: Integration points with API, error handling, and config designs
5. **CI/CD Ready**: GitHub Actions workflow and quality gates
6. **Critical Test Focus**:
   - `experiment_id` → `expid` terminology mapping
   - 3-level configuration precedence
   - YAML→JSON→Tellus roundtrip conversion
   - Comprehensive error scenario coverage

**Key Testing Principles**:
- **Mock external dependencies** (HTTP, filesystem, environment)
- **Test at multiple levels** (unit → integration → end-to-end)
- **Use real data patterns** (from `example_esm_tools_watcher.py`)
- **Follow project conventions** (match `discover_experiment.py` style)
- **Achieve high coverage** (>80% overall, 100% critical)

This strategy is ready for implementation in Iteration 2.

---

**Document Status**: DESIGN COMPLETE - Ready for Implementation
**Agent 4 Deliverable**: Testing Strategy and Fixture Specifications ✓
