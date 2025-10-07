"""
Integration test for fingerprint upload workflow.

This module tests the complete upload workflow from fingerprint loading
to Tellus API interaction, including:
- Complete upload workflow (fingerprint -> API -> verification)
- Error handling in real scenarios
- Multiple component interaction
"""

import pytest
import httpx
import respx
import sys
from pathlib import Path

# Add workflow scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "workflow" / "scripts"))

from tellus_client import (
    TellusClient,
    TellusSimulationAPI,
    upload_fingerprint_to_tellus,
    prepare_fingerprint_for_upload,
    compress_fingerprint_if_needed,
    create_client_from_config,
    load_tellus_config,
    TellusUploadError,
    TellusConnectionError
)


@pytest.mark.integration
class TestCompleteFingerprintUploadWorkflow:
    """Test complete fingerprint upload workflow."""

    @respx.mock
    def test_upload_fingerprint_workflow_success(self, minimal_fingerprint, sample_config):
        """Test complete upload workflow from fingerprint to API."""
        # Mock API endpoints
        search_route = respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        create_route = respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={
                    "simulation_id": "TEST_MINIMAL",
                    "uid": "sim_test_123",
                    "attributes": {}
                }
            )
        )

        attr_route = respx.post("http://test.example.com/api/simulations/TEST_MINIMAL/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        # Create client and upload
        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        result = upload_fingerprint_to_tellus(
            client,
            "TEST_MINIMAL",
            minimal_fingerprint,
            compress=False
        )

        # Verify result
        assert result["status"] == "uploaded"
        assert result["simulation_id"] == "TEST_MINIMAL"
        assert result["compressed"] is False
        assert result["metrics_uploaded"] > 0

        # Verify API calls
        assert search_route.called
        assert create_route.called
        assert attr_route.called

        client.client.close()

    @respx.mock
    def test_upload_fingerprint_with_compression(self, full_fingerprint, sample_config):
        """Test upload workflow with compression enabled."""
        # Mock API endpoints
        respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "PI_2284_r1", "uid": "sim_abc"}
            )
        )

        respx.post("http://test.example.com/api/simulations/PI_2284_r1/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        # Create client and upload with compression
        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        result = upload_fingerprint_to_tellus(
            client,
            "PI_2284_r1",
            full_fingerprint,
            compress=True
        )

        # Verify upload succeeded
        assert result["status"] == "uploaded"
        assert result["simulation_id"] == "PI_2284_r1"

        client.client.close()

    @respx.mock
    def test_upload_fingerprint_updates_existing_simulation(self, minimal_fingerprint, sample_config):
        """Test upload to existing simulation."""
        # Mock finding existing simulation
        respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {"simulation_id": "TEST_MINIMAL", "uid": "existing_sim"}
                    ]
                }
            )
        )

        # Should NOT call create
        create_route = respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(201, json={})
        )

        # Should call attributes endpoint
        respx.post("http://test.example.com/api/simulations/TEST_MINIMAL/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        result = upload_fingerprint_to_tellus(
            client,
            "TEST_MINIMAL",
            minimal_fingerprint
        )

        # Verify used existing simulation
        assert result["simulation_id"] == "TEST_MINIMAL"
        assert not create_route.called  # Should not create new simulation

        client.client.close()

    @respx.mock
    def test_upload_fingerprint_includes_metrics(self, full_fingerprint, sample_config):
        """Test upload includes extracted metrics."""
        respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "PI_2284_r1", "uid": "sim"}
            )
        )

        attr_route = respx.post("http://test.example.com/api/simulations/PI_2284_r1/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        result = upload_fingerprint_to_tellus(
            client,
            "PI_2284_r1",
            full_fingerprint
        )

        # Verify metrics were uploaded
        assert result["metrics_uploaded"] > 0
        assert attr_route.called

        # Check specific metrics were sent (should include file count, error count, etc.)
        call_count = len(attr_route.calls)
        assert call_count > 5  # Should upload multiple metrics + fingerprint

        client.client.close()


@pytest.mark.integration
class TestFingerprintPreparation:
    """Test fingerprint preparation for upload."""

    def test_prepare_fingerprint_extracts_metadata(self, full_fingerprint):
        """Test metadata extraction from fingerprint."""
        metadata = prepare_fingerprint_for_upload(full_fingerprint)

        assert metadata["experiment_id"] == "PI_2284_r1"
        assert metadata["model_id"] == "FESOM-2.5"
        assert "attrs" in metadata
        assert metadata["attrs"]["workflow_system"] == "esm-tools"

    def test_prepare_fingerprint_minimal(self, minimal_fingerprint):
        """Test metadata extraction from minimal fingerprint."""
        metadata = prepare_fingerprint_for_upload(minimal_fingerprint)

        assert metadata["experiment_id"] == "TEST_MINIMAL"
        assert metadata["model_id"] == "FESOM-2.5"

    def test_compress_fingerprint_below_threshold(self):
        """Test compression skipped for small fingerprints."""
        small_json = '{"test": "data"}'
        result = compress_fingerprint_if_needed(small_json, threshold_bytes=1000)

        assert result == small_json  # Should not be compressed
        assert not result.startswith("gzip:")

    def test_compress_fingerprint_above_threshold(self):
        """Test compression applied for large fingerprints."""
        # Create large JSON
        large_json = '{"data": "' + 'x' * 2000000 + '"}'
        result = compress_fingerprint_if_needed(large_json, threshold_bytes=1000)

        assert result.startswith("gzip:")  # Should be compressed
        assert len(result) < len(large_json)  # Should be smaller


@pytest.mark.integration
class TestErrorScenarios:
    """Test error handling in integration scenarios."""

    @respx.mock
    def test_upload_fails_when_server_unreachable(self, minimal_fingerprint, sample_config):
        """Test graceful failure when server is unreachable."""
        # Mock connection error
        respx.get("http://test.example.com/api/simulations/").mock(
            side_effect=httpx.ConnectError("Connection refused")
        )

        config = load_tellus_config(sample_config)
        # Reduce retries for faster test
        config["connection"]["retry_attempts"] = 1

        client = create_client_from_config(config)

        with pytest.raises(TellusUploadError) as exc_info:
            upload_fingerprint_to_tellus(client, "TEST_MINIMAL", minimal_fingerprint)

        assert "Unexpected error uploading fingerprint" in str(exc_info.value)
        client.client.close()

    @respx.mock
    def test_upload_retries_on_transient_failure(self, minimal_fingerprint, sample_config):
        """Test upload retries on transient failures."""
        call_count = 0

        def search_side_effect(request):
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                # First call fails
                raise httpx.ConnectError("Temporary failure")
            # Second call succeeds
            return httpx.Response(200, json={"results": []})

        respx.get("http://test.example.com/api/simulations/").mock(
            side_effect=search_side_effect
        )

        respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "TEST_MINIMAL", "uid": "sim"}
            )
        )

        respx.post("http://test.example.com/api/simulations/TEST_MINIMAL/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        config = load_tellus_config(sample_config)
        config["connection"]["retry_attempts"] = 3
        config["connection"]["retry_delay"] = 0.1

        client = create_client_from_config(config)

        result = upload_fingerprint_to_tellus(client, "TEST_MINIMAL", minimal_fingerprint)

        assert result["status"] == "uploaded"
        assert call_count == 2  # Should have retried once

        client.client.close()

    @respx.mock
    def test_upload_fails_with_validation_error(self, sample_config):
        """Test upload fails with helpful message on validation error."""
        # Mock validation error
        respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        respx.post("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                422,
                json={
                    "detail": [
                        {"loc": ["body", "simulation_id"], "msg": "field required"}
                    ]
                }
            )
        )

        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        # Invalid fingerprint (missing required field)
        invalid_fingerprint = {"workflow_system": "esm-tools"}

        with pytest.raises(TellusUploadError):
            upload_fingerprint_to_tellus(client, "INVALID", invalid_fingerprint)

        client.client.close()


@pytest.mark.integration
class TestClientCreation:
    """Test client creation from configuration."""

    def test_create_client_from_config(self, sample_config):
        """Test creating client from configuration dict."""
        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        assert client is not None
        assert isinstance(client, TellusSimulationAPI)
        assert client.client.base_url == "http://test.example.com/api/"

        client.client.close()

    def test_create_client_with_api_key(self, sample_config, monkeypatch):
        """Test creating client with API key from environment."""
        monkeypatch.setenv("TELLUS_API_KEY", "test-key-123")

        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        assert "Authorization" in client.client.client.headers
        assert client.client.client.headers["Authorization"] == "Bearer test-key-123"

        client.client.close()

    def test_create_client_respects_timeout(self, sample_config):
        """Test client respects timeout configuration."""
        config = load_tellus_config(sample_config)
        config["connection"]["timeout"] = 60

        client = create_client_from_config(config)

        assert client.client.timeout == 60.0

        client.client.close()


@pytest.mark.integration
class TestIdempotentOperations:
    """Test idempotent upload operations."""

    @respx.mock
    def test_multiple_uploads_idempotent(self, minimal_fingerprint, sample_config):
        """Test multiple uploads to same simulation are idempotent."""
        # Mock finding existing simulation
        respx.get("http://test.example.com/api/simulations/").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {"simulation_id": "TEST_MINIMAL", "uid": "sim_123"}
                    ]
                }
            )
        )

        respx.post("http://test.example.com/api/simulations/TEST_MINIMAL/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        config = load_tellus_config(sample_config)
        client = create_client_from_config(config)

        # Upload twice
        result1 = upload_fingerprint_to_tellus(
            client,
            "TEST_MINIMAL",
            minimal_fingerprint
        )
        result2 = upload_fingerprint_to_tellus(
            client,
            "TEST_MINIMAL",
            minimal_fingerprint
        )

        # Both should succeed
        assert result1["status"] == "uploaded"
        assert result2["status"] == "uploaded"
        assert result1["simulation_id"] == result2["simulation_id"]

        client.client.close()
