# Test Suite for Tellus API Client

This directory contains comprehensive tests for the Tellus API client implementation.

## Directory Structure

```
tests/
├── __init__.py
├── conftest.py                    # Shared pytest fixtures
├── README.md                      # This file
│
├── unit/                          # Unit tests (isolated components)
│   ├── __init__.py
│   ├── test_configuration.py      # Configuration loading and precedence
│   ├── test_tellus_client.py      # HTTP client and API wrapper
│   └── test_error_handling.py     # Exception hierarchy and messages
│
├── integration/                   # Integration tests (component interaction)
│   ├── __init__.py
│   └── test_tellus_upload.py      # End-to-end upload workflow
│
└── fixtures/                      # Test data and mock responses
    ├── __init__.py
    ├── mock_tellus_responses.json # Canned API responses
    └── sample_fingerprints/       # Example fingerprint files
        ├── minimal.yaml
        └── full_esm_tools.yaml
```

## Running Tests

### Prerequisites

Install test dependencies:

```bash
pip install pytest pytest-cov respx httpx pyyaml
```

Or install with development extras:

```bash
pip install -e ".[dev]"
```

### Run All Tests

```bash
pytest
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# Specific test file
pytest tests/unit/test_configuration.py

# Specific test class
pytest tests/unit/test_configuration.py::TestResolveServerUrl

# Specific test function
pytest tests/unit/test_configuration.py::TestResolveServerUrl::test_resolve_server_url_default
```

### Run Tests with Coverage

```bash
# Generate coverage report
pytest --cov=workflow/scripts/tellus_client --cov-report=html --cov-report=term

# View HTML coverage report
open htmlcov/index.html
```

### Run Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Exclude slow tests
pytest -m "not slow"
```

### Verbose Output

```bash
# Show detailed test output
pytest -v

# Show detailed output with print statements
pytest -v -s

# Show only failures with full tracebacks
pytest --tb=long -x
```

## Test Coverage

### Priority Areas (100% Coverage Required)

1. **Configuration Loading** (`test_configuration.py`)
   - Environment variable precedence
   - Configuration key patterns (tellus_*, generic)
   - Default value handling
   - Validation logic

2. **HTTP Client** (`test_tellus_client.py`)
   - Request/response handling
   - Error mapping (404, 422, 500, etc.)
   - Retry logic with exponential backoff
   - Authentication headers

3. **Error Handling** (`test_error_handling.py`)
   - Exception hierarchy
   - Error message formatting
   - Metadata storage (status codes, response data)

### Integration Tests

4. **Upload Workflow** (`test_tellus_upload.py`)
   - Complete fingerprint upload flow
   - Idempotent operations
   - Error scenarios
   - Retry behavior

## Test Fixtures

### Mock Responses

`fixtures/mock_tellus_responses.json` contains canned API responses for testing:

- `simulation_create_success`: Successful simulation creation
- `simulation_find_success`: Search result with matches
- `validation_error_missing_field`: 422 validation error
- `server_error`: 500 internal server error
- And more...

### Sample Fingerprints

`fixtures/sample_fingerprints/` contains example fingerprint files:

- `minimal.yaml`: Minimal valid fingerprint
- `full_esm_tools.yaml`: Complete ESM-tools fingerprint with all fields

## Writing New Tests

### Unit Test Example

```python
import pytest
from workflow.scripts.tellus_client import resolve_server_url

def test_resolve_server_url_from_config():
    """Test URL resolution from config."""
    config = {"tellus": {"server_url": "http://test.com"}}
    assert resolve_server_url(config) == "http://test.com"
```

### Integration Test Example

```python
import pytest
import respx
import httpx
from workflow.scripts.tellus_client import TellusClient, TellusSimulationAPI

@pytest.mark.integration
@respx.mock
def test_upload_workflow(minimal_fingerprint, sample_config):
    """Test complete upload workflow."""
    # Mock API endpoints
    respx.get("http://test.com/api/simulations/").mock(
        return_value=httpx.Response(200, json={"results": []})
    )

    # Create client and test upload
    client = TellusClient(base_url="http://test.com/api")
    api = TellusSimulationAPI(client)

    # Your test code here
    client.close()
```

### Using Fixtures

```python
def test_with_fixtures(sample_config, minimal_fingerprint, mock_responses):
    """Test using shared fixtures from conftest.py."""
    assert sample_config["tellus"]["enabled"] is True
    assert minimal_fingerprint["experiment_id"] == "TEST_MINIMAL"
    assert "simulation_create_success" in mock_responses
```

## Continuous Integration

Tests are designed to run in CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: |
    pip install pytest pytest-cov respx
    pytest --cov=workflow/scripts --cov-report=xml

- name: Upload coverage
  uses: codecov/codecov-action@v3
```

## Troubleshooting

### Import Errors

If you get import errors, ensure the workflow scripts are in your Python path:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "workflow" / "scripts"))
```

### Fixture Not Found

Make sure you're using fixtures defined in `conftest.py`:

```bash
# List available fixtures
pytest --fixtures
```

### Tests Hanging

Some tests might hang if mocking isn't set up correctly. Use `pytest-timeout`:

```bash
pip install pytest-timeout
pytest --timeout=10  # 10 second timeout per test
```

### Environment Variable Conflicts

Tests should clean up environment variables automatically. If issues persist:

```python
# Use the clean_env fixture
def test_my_function(clean_env):
    """Test with clean environment."""
    # Your test code
```

## Test Strategy Documentation

For detailed information about the testing strategy, see:

- `/TESTING_STRATEGY.md` - Comprehensive testing strategy document
- Test design patterns from Iteration 1
- Coverage targets and quality gates

## Contact

For questions about the test suite, refer to the TESTING_STRATEGY.md document or review the inline test documentation.
