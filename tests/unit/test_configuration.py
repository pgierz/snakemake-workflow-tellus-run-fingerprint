"""
Test configuration loading and precedence.

This module tests the configuration loading mechanism with emphasis on:
- Configuration precedence (environment > config > defaults)
- URL resolution from multiple sources
- API key resolution
- Configuration validation
"""

import os
import pytest
import sys
from pathlib import Path

# Add workflow scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "workflow" / "scripts"))

from tellus_client import (
    load_tellus_config,
    resolve_server_url,
    resolve_api_key,
    validate_tellus_config
)


class TestResolveServerUrl:
    """Test server URL resolution with configuration precedence."""

    def test_resolve_server_url_precedence_env_var(self, monkeypatch):
        """Test environment variable has highest precedence."""
        monkeypatch.setenv("TELLUS_API_URL", "http://env.example.com")
        config = {
            "tellus": {"server_url": "http://config.example.com"}
        }
        assert resolve_server_url(config) == "http://env.example.com"

    def test_resolve_server_url_precedence_env_var_server_url(self, monkeypatch):
        """Test TELLUS_SERVER_URL environment variable."""
        monkeypatch.setenv("TELLUS_SERVER_URL", "http://env-server.example.com")
        config = {
            "tellus": {"server_url": "http://config.example.com"}
        }
        assert resolve_server_url(config) == "http://env-server.example.com"

    def test_resolve_server_url_precedence_config_server_url(self):
        """Test config precedence when no env var (server_url key)."""
        config = {
            "tellus": {"server_url": "http://config.example.com"}
        }
        assert resolve_server_url(config) == "http://config.example.com"

    def test_resolve_server_url_precedence_config_api_url(self):
        """Test config precedence with api_url key."""
        config = {
            "tellus": {"api_url": "http://api.example.com"}
        }
        assert resolve_server_url(config) == "http://api.example.com"

    def test_resolve_server_url_precedence_server_url_over_api_url(self):
        """Test server_url takes precedence over api_url."""
        config = {
            "tellus": {
                "server_url": "http://server.example.com",
                "api_url": "http://api.example.com"
            }
        }
        assert resolve_server_url(config) == "http://server.example.com"

    def test_resolve_server_url_precedence_legacy_flat_key(self):
        """Test legacy flat key support."""
        config = {
            "tellus_api_url": "http://legacy.example.com"
        }
        assert resolve_server_url(config) == "http://legacy.example.com"

    def test_resolve_server_url_default(self):
        """Test default URL when nothing configured."""
        assert resolve_server_url({}) == "http://localhost:1968/api/v0a3"

    def test_resolve_server_url_env_overrides_all(self, monkeypatch):
        """Test environment variable overrides all config sources."""
        monkeypatch.setenv("TELLUS_API_URL", "http://env.example.com")
        config = {
            "tellus": {
                "server_url": "http://server.example.com",
                "api_url": "http://api.example.com"
            },
            "tellus_api_url": "http://legacy.example.com"
        }
        assert resolve_server_url(config) == "http://env.example.com"

    def test_resolve_server_url_server_url_priority_in_env(self, monkeypatch):
        """Test TELLUS_SERVER_URL has priority over TELLUS_API_URL."""
        monkeypatch.setenv("TELLUS_SERVER_URL", "http://server-env.example.com")
        monkeypatch.setenv("TELLUS_API_URL", "http://api-env.example.com")
        config = {}
        assert resolve_server_url(config) == "http://server-env.example.com"


class TestResolveApiKey:
    """Test API key resolution from environment and config."""

    def test_resolve_api_key_from_env_default(self, monkeypatch):
        """Test API key resolution from default environment variable."""
        monkeypatch.setenv("TELLUS_API_KEY", "test-api-key-123")
        config = {
            "authentication": {
                "api_key_env_var": "TELLUS_API_KEY"
            }
        }
        assert resolve_api_key(config) == "test-api-key-123"

    def test_resolve_api_key_from_custom_env_var(self, monkeypatch):
        """Test API key resolution from custom environment variable."""
        monkeypatch.setenv("CUSTOM_TELLUS_KEY", "custom-key-456")
        config = {
            "authentication": {
                "api_key_env_var": "CUSTOM_TELLUS_KEY"
            }
        }
        assert resolve_api_key(config) == "custom-key-456"

    def test_resolve_api_key_fallback_to_config(self):
        """Test fallback to direct config value (not recommended)."""
        config = {
            "authentication": {
                "api_key": "direct-config-key"
            }
        }
        assert resolve_api_key(config) == "direct-config-key"

    def test_resolve_api_key_env_overrides_config(self, monkeypatch):
        """Test environment variable overrides config value."""
        monkeypatch.setenv("TELLUS_API_KEY", "env-key")
        config = {
            "authentication": {
                "api_key_env_var": "TELLUS_API_KEY",
                "api_key": "config-key"
            }
        }
        assert resolve_api_key(config) == "env-key"

    def test_resolve_api_key_none_when_not_set(self):
        """Test returns None when no API key is configured."""
        config = {
            "authentication": {}
        }
        assert resolve_api_key(config) is None

    def test_resolve_api_key_empty_config(self):
        """Test returns None with empty config."""
        assert resolve_api_key({}) is None


class TestLoadTellusConfig:
    """Test configuration loading and normalization."""

    def test_load_tellus_config_defaults(self):
        """Test default configuration values are applied."""
        config = load_tellus_config({})

        assert config["enabled"] is False
        assert config["connection"]["timeout"] == 30
        assert config["connection"]["retry_attempts"] == 3
        assert config["connection"]["verify_ssl"] is True
        assert config["discovery"]["auto_discover"] is False
        assert config["error_handling"]["fail_on_error"] is False

    def test_load_tellus_config_structured(self):
        """Test loading from structured config."""
        config = load_tellus_config({
            "tellus": {
                "enabled": True,
                "server_url": "http://test.example.com",
                "connection": {
                    "timeout": 60
                }
            }
        })

        assert config["enabled"] is True
        assert config["server_url"] == "http://test.example.com"
        assert config["connection"]["timeout"] == 60
        assert config["connection"]["retry_attempts"] == 3  # Default preserved

    def test_load_tellus_config_legacy_flat_keys(self):
        """Test support for legacy flat keys."""
        config = load_tellus_config({
            "tellus_enabled": True
        })

        assert config["enabled"] is True

    def test_load_tellus_config_env_overrides(self, monkeypatch):
        """Test environment variables override config."""
        monkeypatch.setenv("TELLUS_ENABLED", "true")
        monkeypatch.setenv("TELLUS_TIMEOUT", "45")

        config = load_tellus_config({
            "tellus": {
                "enabled": False,
                "connection": {
                    "timeout": 30
                }
            }
        })

        assert config["enabled"] is True
        assert config["connection"]["timeout"] == 45

    def test_load_tellus_config_deep_merge(self):
        """Test deep merge of nested configuration."""
        config = load_tellus_config({
            "tellus": {
                "connection": {
                    "timeout": 60
                },
                "upload": {
                    "compress_large_fingerprints": False
                }
            }
        })

        # Custom values
        assert config["connection"]["timeout"] == 60
        assert config["upload"]["compress_large_fingerprints"] is False

        # Defaults preserved
        assert config["connection"]["retry_attempts"] == 3
        assert config["upload"]["compression_threshold_mb"] == 1

    def test_load_tellus_config_resolves_server_url(self, monkeypatch):
        """Test server URL is resolved during load."""
        monkeypatch.setenv("TELLUS_API_URL", "http://env.example.com")
        config = load_tellus_config({})

        assert config["server_url"] == "http://env.example.com"

    def test_load_tellus_config_resolves_api_key(self, monkeypatch):
        """Test API key is resolved during load."""
        monkeypatch.setenv("TELLUS_API_KEY", "test-key-123")
        config = load_tellus_config({})

        assert config["api_key"] == "test-key-123"


class TestValidateTellusConfig:
    """Test configuration validation."""

    def test_validate_tellus_config_valid(self):
        """Test validation passes for valid config."""
        config = {
            "enabled": True,
            "server_url": "http://example.com",
            "connection": {
                "timeout": 30,
                "retry_attempts": 3
            },
            "discovery": {
                "port_range": [1968, 2000]
            },
            "error_handling": {
                "log_level": "WARNING"
            },
            "upload": {
                "upload_mode": "incremental"
            }
        }
        errors = validate_tellus_config(config)
        assert errors == []

    def test_validate_tellus_config_missing_server_url(self):
        """Test validation fails when enabled but no server URL."""
        config = {
            "enabled": True,
            "server_url": None
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "server_url" in errors[0]

    def test_validate_tellus_config_invalid_timeout(self):
        """Test validation fails for invalid timeout."""
        config = {
            "connection": {
                "timeout": 0  # Invalid: must be >= 1
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "timeout" in errors[0]

    def test_validate_tellus_config_invalid_timeout_type(self):
        """Test validation fails for non-integer timeout."""
        config = {
            "connection": {
                "timeout": "not_a_number"
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "timeout" in errors[0]

    def test_validate_tellus_config_invalid_retry_attempts(self):
        """Test validation fails for invalid retry attempts."""
        config = {
            "connection": {
                "retry_attempts": -1
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "retry_attempts" in errors[0]

    def test_validate_tellus_config_invalid_port_range(self):
        """Test validation fails for invalid port range."""
        config = {
            "discovery": {
                "port_range": [2000, 1968]  # Invalid: start > end
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "port_range" in errors[0]

    def test_validate_tellus_config_invalid_port_range_format(self):
        """Test validation fails for malformed port range."""
        config = {
            "discovery": {
                "port_range": [1968]  # Invalid: must have 2 elements
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "port_range" in errors[0]

    def test_validate_tellus_config_invalid_log_level(self):
        """Test validation fails for invalid log level."""
        config = {
            "error_handling": {
                "log_level": "INVALID"
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "log_level" in errors[0]

    def test_validate_tellus_config_invalid_upload_mode(self):
        """Test validation fails for invalid upload mode."""
        config = {
            "upload": {
                "upload_mode": "invalid_mode"
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) > 0
        assert "upload_mode" in errors[0]

    def test_validate_tellus_config_multiple_errors(self):
        """Test validation returns multiple errors."""
        config = {
            "enabled": True,
            "server_url": None,
            "connection": {
                "timeout": -1
            },
            "error_handling": {
                "log_level": "INVALID"
            }
        }
        errors = validate_tellus_config(config)
        assert len(errors) >= 3
