"""
Test TellusClient HTTP layer.

This module tests the low-level HTTP client with emphasis on:
- Request/response handling
- Error handling and exception mapping
- Retry logic with exponential backoff
- Connection management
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
    TellusConnectionError,
    TellusAuthenticationError,
    TellusTimeoutError,
    TellusNotFoundError,
    TellusValidationError,
    TellusConflictError,
    TellusAPIError,
    TellusSimulationAPI
)


class TestTellusClientInitialization:
    """Test TellusClient initialization."""

    def test_client_init_with_base_url(self):
        """Test client initialization with explicit base URL."""
        client = TellusClient(base_url="http://test.example.com/api")
        assert client.base_url == "http://test.example.com/api/"
        client.close()

    def test_client_init_with_timeout(self):
        """Test client initialization with custom timeout."""
        client = TellusClient(timeout=60.0)
        assert client.timeout == 60.0
        client.close()

    def test_client_init_with_api_key(self):
        """Test client initialization with API key."""
        client = TellusClient(api_key="test-key-123")
        assert "Authorization" in client.client.headers
        assert client.client.headers["Authorization"] == "Bearer test-key-123"
        client.close()

    def test_client_init_default_url(self):
        """Test client uses default URL when none provided."""
        client = TellusClient()
        assert client.base_url == "http://localhost:1968/api/v0a3/"
        client.close()

    def test_client_init_from_env(self, monkeypatch):
        """Test client reads URL from environment variable."""
        monkeypatch.setenv("TELLUS_API_URL", "http://env.example.com/api")
        client = TellusClient()
        assert client.base_url == "http://env.example.com/api/"
        client.close()

    def test_client_context_manager(self):
        """Test client can be used as context manager."""
        with TellusClient(base_url="http://test.example.com") as client:
            assert client.base_url == "http://test.example.com/"


class TestTellusClientRequests:
    """Test HTTP request methods."""

    @respx.mock
    def test_request_get_success(self):
        """Test successful GET request."""
        route = respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"simulations": []})
        )

        client = TellusClient(base_url="http://test.com/api")
        result = client._request("GET", "simulations/")

        assert result == {"simulations": []}
        assert route.called
        client.close()

    @respx.mock
    def test_request_post_with_json(self):
        """Test POST request with JSON payload."""
        route = respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(201, json={"simulation_id": "test123", "uid": "abc"})
        )

        client = TellusClient(base_url="http://test.com/api")
        result = client._request(
            "POST",
            "simulations/",
            json={"simulation_id": "test123"}
        )

        assert result["simulation_id"] == "test123"
        assert route.called

        # Verify request payload
        request_data = route.calls.last.request.content
        assert b"test123" in request_data
        client.close()

    @respx.mock
    def test_request_with_query_params(self):
        """Test GET request with query parameters."""
        route = respx.get("http://test.com/api/simulations/", params={"search": "PI_001"}).mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        client = TellusClient(base_url="http://test.com/api")
        result = client._request(
            "GET",
            "simulations/",
            params={"search": "PI_001"}
        )

        assert result == {"results": []}
        assert route.called
        client.close()

    @respx.mock
    def test_request_204_no_content(self):
        """Test handling of 204 No Content response."""
        route = respx.delete("http://test.com/api/simulations/123").mock(
            return_value=httpx.Response(204)
        )

        client = TellusClient(base_url="http://test.com/api")
        result = client._request("DELETE", "simulations/123")

        assert result == {}
        assert route.called
        client.close()


class TestTellusClientErrorHandling:
    """Test error handling and exception mapping."""

    @respx.mock
    def test_request_connection_error(self):
        """Test connection error handling."""
        respx.get("http://test.com/api/simulations/").mock(
            side_effect=httpx.ConnectError("Connection refused")
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusConnectionError) as exc_info:
            client._request("GET", "simulations/")

        assert "Cannot connect" in str(exc_info.value)
        client.close()

    @respx.mock
    def test_request_timeout_error(self):
        """Test timeout error handling."""
        respx.get("http://test.com/api/simulations/").mock(
            side_effect=httpx.TimeoutException("Request timeout")
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusTimeoutError) as exc_info:
            client._request("GET", "simulations/")

        assert "timeout" in str(exc_info.value).lower()
        client.close()

    @respx.mock
    def test_request_404_not_found(self):
        """Test 404 raises TellusNotFoundError."""
        respx.get("http://test.com/api/simulations/missing").mock(
            return_value=httpx.Response(404, json={"detail": "Simulation not found"})
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusNotFoundError) as exc_info:
            client._request("GET", "simulations/missing")

        assert exc_info.value.status_code == 404
        assert "not found" in str(exc_info.value).lower()
        client.close()

    @respx.mock
    def test_request_422_validation_error(self):
        """Test 422 raises TellusValidationError."""
        respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                422,
                json={
                    "detail": [
                        {"loc": ["body", "simulation_id"], "msg": "field required"}
                    ]
                }
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusValidationError) as exc_info:
            client._request("POST", "simulations/", json={})

        assert exc_info.value.status_code == 422
        client.close()

    @respx.mock
    def test_request_409_conflict_error(self):
        """Test 409 raises TellusConflictError."""
        respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                409,
                json={"detail": "Simulation already exists"}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusConflictError) as exc_info:
            client._request("POST", "simulations/", json={"simulation_id": "test"})

        assert exc_info.value.status_code == 409
        client.close()

    @respx.mock
    def test_request_400_conflict_error(self):
        """Test 400 raises TellusConflictError."""
        respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(400, json={"detail": "Bad request"})
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusConflictError) as exc_info:
            client._request("POST", "simulations/", json={})

        assert exc_info.value.status_code == 400
        client.close()

    @respx.mock
    def test_request_401_authentication_error(self):
        """Test 401 raises TellusAuthenticationError."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(401, json={"detail": "Unauthorized"})
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusAuthenticationError):
            client._request("GET", "simulations/")

        client.close()

    @respx.mock
    def test_request_403_authentication_error(self):
        """Test 403 raises TellusAuthenticationError."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(403, json={"detail": "Forbidden"})
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusAuthenticationError):
            client._request("GET", "simulations/")

        client.close()

    @respx.mock
    def test_request_500_server_error_retries(self):
        """Test 500 errors trigger retry logic."""
        call_count = 0

        def side_effect(request):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return httpx.Response(500, json={"detail": "Internal server error"})
            return httpx.Response(200, json={"status": "ok"})

        respx.get("http://test.com/api/health").mock(side_effect=side_effect)

        client = TellusClient(base_url="http://test.com/api")
        result = client._request("GET", "health")

        assert result == {"status": "ok"}
        assert call_count == 3
        client.close()

    @respx.mock
    def test_request_500_all_retries_exhausted(self):
        """Test 500 raises error after all retries exhausted."""
        respx.get("http://test.com/api/health").mock(
            return_value=httpx.Response(500, json={"detail": "Internal server error"})
        )

        client = TellusClient(base_url="http://test.com/api")
        with pytest.raises(TellusConnectionError) as exc_info:
            client._request("GET", "health")

        assert "500" in str(exc_info.value)
        client.close()


class TestTellusSimulationAPI:
    """Test high-level simulation API operations."""

    @respx.mock
    def test_find_simulation_by_expid_found(self):
        """Test finding simulation by expid returns result."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {"simulation_id": "PI_001", "uid": "abc123"},
                        {"simulation_id": "PI_002", "uid": "def456"}
                    ]
                }
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.find_simulation_by_expid("PI_001")

        assert result is not None
        assert result["simulation_id"] == "PI_001"
        assert result["uid"] == "abc123"
        client.close()

    @respx.mock
    def test_find_simulation_by_expid_not_found(self):
        """Test finding nonexistent simulation returns None."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.find_simulation_by_expid("NONEXISTENT")

        assert result is None
        client.close()

    @respx.mock
    def test_create_simulation_success(self):
        """Test successful simulation creation."""
        route = respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "PI_001", "uid": "abc123"}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.create_simulation(
            metadata={"experiment_id": "PI_001", "model_id": "FESOM-2.5"}
        )

        assert result["simulation_id"] == "PI_001"
        assert route.called

        # Verify correct field mapping
        request_data = route.calls.last.request
        request_json = request_data.read()
        assert b"simulation_id" in request_json
        assert b"PI_001" in request_json
        client.close()

    @respx.mock
    def test_create_simulation_maps_experiment_id_to_simulation_id(self):
        """Test experiment_id is mapped to simulation_id in API payload."""
        route = respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "TEST_EXP", "uid": "xyz"}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)

        # User provides experiment_id (workflow terminology)
        api.create_simulation(metadata={"experiment_id": "TEST_EXP"})

        # Verify request used simulation_id (Tellus terminology)
        import json
        request_body = route.calls.last.request.content.decode()
        payload = json.loads(request_body)

        assert "simulation_id" in payload
        assert payload["simulation_id"] == "TEST_EXP"
        assert "experiment_id" not in payload  # Should be mapped, not duplicated
        client.close()

    @respx.mock
    def test_find_or_create_simulation_returns_existing(self):
        """Test find_or_create returns existing simulation."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                200,
                json={"results": [{"simulation_id": "PI_001", "uid": "existing"}]}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.find_or_create_simulation("PI_001", metadata={})

        assert result["uid"] == "existing"
        client.close()

    @respx.mock
    def test_find_or_create_simulation_creates_new(self):
        """Test find_or_create creates new when not found."""
        respx.get("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(200, json={"results": []})
        )
        respx.post("http://test.com/api/simulations/").mock(
            return_value=httpx.Response(
                201,
                json={"simulation_id": "PI_NEW", "uid": "new123"}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.find_or_create_simulation(
            "PI_NEW",
            metadata={"model_id": "FESOM-2.5"}
        )

        assert result["uid"] == "new123"
        client.close()

    @respx.mock
    def test_update_simulation(self):
        """Test updating simulation metadata."""
        route = respx.put("http://test.com/api/simulations/PI_001").mock(
            return_value=httpx.Response(
                200,
                json={"simulation_id": "PI_001", "model_id": "FESOM-2.6"}
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        result = api.update_simulation("PI_001", data={"model_id": "FESOM-2.6"})

        assert result["model_id"] == "FESOM-2.6"
        assert route.called
        client.close()

    @respx.mock
    def test_add_attribute(self):
        """Test adding single attribute."""
        route = respx.post("http://test.com/api/simulations/PI_001/attributes").mock(
            return_value=httpx.Response(200, json={})
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        api.add_attribute("PI_001", "status", "completed")

        assert route.called

        # Verify payload
        import json
        request_body = route.calls.last.request.content.decode()
        payload = json.loads(request_body)
        assert payload["key"] == "status"
        assert payload["value"] == "completed"
        client.close()

    @respx.mock
    def test_get_simulation_attributes(self):
        """Test retrieving simulation attributes."""
        respx.get("http://test.com/api/simulations/PI_001/attributes").mock(
            return_value=httpx.Response(
                200,
                json={
                    "attributes": {
                        "status": "completed",
                        "file_count": "42"
                    }
                }
            )
        )

        client = TellusClient(base_url="http://test.com/api")
        api = TellusSimulationAPI(client)
        attrs = api.get_simulation_attributes("PI_001")

        assert attrs["status"] == "completed"
        assert attrs["file_count"] == "42"
        client.close()
