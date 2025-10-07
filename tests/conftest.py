"""
Pytest configuration and shared fixtures.

This module provides shared fixtures used across all test modules.
"""

import json
import pytest
import yaml
from pathlib import Path


@pytest.fixture
def fixtures_dir():
    """Path to fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def mock_responses(fixtures_dir):
    """Load mock Tellus API responses from JSON."""
    mock_file = fixtures_dir / "mock_tellus_responses.json"
    with open(mock_file, 'r') as f:
        return json.load(f)


@pytest.fixture
def sample_config():
    """Provide sample Tellus configuration."""
    return {
        "tellus": {
            "enabled": True,
            "server_url": "http://test.example.com/api",
            "connection": {
                "timeout": 30,
                "retry_attempts": 3,
                "verify_ssl": True
            },
            "authentication": {
                "api_key_env_var": "TELLUS_API_KEY"
            },
            "discovery": {
                "auto_discover": False
            },
            "error_handling": {
                "fail_on_error": False
            }
        }
    }


@pytest.fixture
def sample_config_full():
    """Provide comprehensive configuration example."""
    return {
        "tellus": {
            "enabled": True,
            "server_url": "http://tellus.example.com:8000/api",
            "connection": {
                "timeout": 60,
                "retry_attempts": 5,
                "retry_delay": 2.0,
                "retry_backoff": 2.0,
                "verify_ssl": True
            },
            "authentication": {
                "api_key_env_var": "TELLUS_API_KEY",
                "api_key": None
            },
            "discovery": {
                "auto_discover": False,
                "port_range": [1968, 2000],
                "discovery_timeout": 5
            },
            "upload": {
                "compress_large_fingerprints": True,
                "compression_threshold_mb": 1,
                "fingerprint_history_limit": 10,
                "upload_mode": "incremental"
            },
            "error_handling": {
                "fail_on_error": False,
                "log_level": "WARNING",
                "retry_on_network_error": True,
                "fallback_to_local": True
            }
        }
    }


@pytest.fixture
def minimal_fingerprint(fixtures_dir):
    """Load minimal fingerprint fixture."""
    fixture_file = fixtures_dir / "sample_fingerprints" / "minimal.yaml"
    with open(fixture_file, 'r') as f:
        return yaml.safe_load(f)


@pytest.fixture
def full_fingerprint(fixtures_dir):
    """Load full ESM-tools fingerprint fixture."""
    fixture_file = fixtures_dir / "sample_fingerprints" / "full_esm_tools.yaml"
    with open(fixture_file, 'r') as f:
        return yaml.safe_load(f)


@pytest.fixture
def sample_fingerprint_metadata():
    """Provide sample fingerprint metadata for simulation creation."""
    return {
        "experiment_id": "TEST_001",
        "model_id": "FESOM-2.5",
        "path": "/work/test/TEST_001",
        "attrs": {
            "realm": "ocean",
            "resolution": "CORE2",
            "experiment_type": "piControl"
        },
        "namelists": {
            "ice_in": {
                "timestep": 900,
                "grid": "CORE2"
            }
        },
        "workflows": {
            "fingerprint": {
                "status": "pending",
                "last_run": None
            }
        }
    }


@pytest.fixture
def sample_simulation_response():
    """Provide sample simulation API response."""
    return {
        "simulation_id": "TEST_001",
        "uid": "sim_test_abc123",
        "model_id": "FESOM-2.5",
        "path": "/work/test/TEST_001",
        "attributes": {
            "realm": "ocean",
            "resolution": "CORE2"
        },
        "locations": {},
        "namelists": {
            "ice_in": {
                "timestep": 900,
                "grid": "CORE2"
            }
        },
        "workflows": {
            "fingerprint": {
                "status": "pending"
            }
        }
    }


@pytest.fixture
def clean_env(monkeypatch):
    """
    Clean environment fixture that removes Tellus-related env vars.

    Use this fixture when you need a clean slate for environment variable testing.
    """
    # Remove all Tellus environment variables
    env_vars_to_remove = [
        "TELLUS_API_URL",
        "TELLUS_SERVER_URL",
        "TELLUS_API_KEY",
        "TELLUS_ENABLED",
        "TELLUS_TIMEOUT",
        "TELLUS_VERIFY_SSL",
        "TELLUS_AUTO_DISCOVER",
        "TELLUS_FAIL_ON_ERROR"
    ]

    for var in env_vars_to_remove:
        monkeypatch.delenv(var, raising=False)

    return monkeypatch


@pytest.fixture
def temp_fingerprint_file(tmp_path, minimal_fingerprint):
    """Create temporary fingerprint file for testing."""
    fingerprint_file = tmp_path / "test_fingerprint.yaml"
    with open(fingerprint_file, 'w') as f:
        yaml.dump(minimal_fingerprint, f)
    return fingerprint_file


@pytest.fixture
def sample_upload_result():
    """Provide sample upload result."""
    return {
        "simulation_id": "TEST_001",
        "status": "uploaded",
        "fingerprint_size": 2048,
        "compressed": False,
        "metrics_uploaded": 6
    }


@pytest.fixture(autouse=True)
def reset_env_after_test(monkeypatch):
    """
    Automatically reset environment after each test.

    This fixture runs after every test to ensure environment variables
    don't leak between tests.
    """
    yield
    # Cleanup happens automatically via monkeypatch fixture


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
