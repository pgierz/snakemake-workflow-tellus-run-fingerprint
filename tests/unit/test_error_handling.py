"""
Test exception hierarchy and error messages.

This module tests error handling with emphasis on:
- Exception class hierarchy
- Error message formatting
- Exception metadata (status codes, response data)
"""

import pytest
import sys
from pathlib import Path

# Add workflow scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "workflow" / "scripts"))

from tellus_client import (
    TellusClientError,
    TellusConnectionError,
    TellusAuthenticationError,
    TellusUploadError,
    TellusTimeoutError,
    TellusAPIError,
    TellusNotFoundError,
    TellusValidationError,
    TellusConflictError
)


class TestExceptionHierarchy:
    """Test exception class inheritance."""

    def test_base_exception(self):
        """Test TellusClientError is base exception."""
        error = TellusClientError("Base error")
        assert isinstance(error, Exception)
        assert str(error) == "Base error"

    def test_connection_error_inherits_from_base(self):
        """Test TellusConnectionError inherits from base."""
        error = TellusConnectionError("Connection failed")
        assert isinstance(error, TellusClientError)
        assert isinstance(error, Exception)

    def test_authentication_error_inherits_from_base(self):
        """Test TellusAuthenticationError inherits from base."""
        error = TellusAuthenticationError("Auth failed")
        assert isinstance(error, TellusClientError)

    def test_upload_error_inherits_from_base(self):
        """Test TellusUploadError inherits from base."""
        error = TellusUploadError("Upload failed")
        assert isinstance(error, TellusClientError)

    def test_timeout_error_inherits_from_base(self):
        """Test TellusTimeoutError inherits from base."""
        error = TellusTimeoutError("Request timeout")
        assert isinstance(error, TellusClientError)

    def test_api_error_inherits_from_base(self):
        """Test TellusAPIError inherits from base."""
        error = TellusAPIError(500, "Server error")
        assert isinstance(error, TellusClientError)

    def test_not_found_error_inherits_from_api_error(self):
        """Test TellusNotFoundError inherits from TellusAPIError."""
        error = TellusNotFoundError("Not found")
        assert isinstance(error, TellusAPIError)
        assert isinstance(error, TellusClientError)

    def test_validation_error_inherits_from_api_error(self):
        """Test TellusValidationError inherits from TellusAPIError."""
        error = TellusValidationError("Validation failed")
        assert isinstance(error, TellusAPIError)
        assert isinstance(error, TellusClientError)

    def test_conflict_error_inherits_from_api_error(self):
        """Test TellusConflictError inherits from TellusAPIError."""
        error = TellusConflictError(409, "Conflict")
        assert isinstance(error, TellusAPIError)
        assert isinstance(error, TellusClientError)


class TestExceptionMessages:
    """Test exception messages and formatting."""

    def test_connection_error_message(self):
        """Test TellusConnectionError has helpful message."""
        error = TellusConnectionError("Cannot connect to server")
        assert "Cannot connect" in str(error)
        assert "server" in str(error)

    def test_authentication_error_message(self):
        """Test TellusAuthenticationError message."""
        error = TellusAuthenticationError("Invalid API key")
        assert "Invalid API key" in str(error)

    def test_upload_error_message(self):
        """Test TellusUploadError message."""
        error = TellusUploadError("Failed to upload fingerprint")
        assert "upload" in str(error).lower()
        assert "fingerprint" in str(error).lower()

    def test_timeout_error_message(self):
        """Test TellusTimeoutError message."""
        error = TellusTimeoutError("Request timeout after 30s")
        assert "timeout" in str(error).lower()
        assert "30s" in str(error)

    def test_api_error_includes_status_code(self):
        """Test TellusAPIError includes HTTP status code."""
        error = TellusAPIError(500, "Internal server error")
        assert "500" in str(error)
        assert "Internal server error" in str(error)

    def test_not_found_error_sets_404_status(self):
        """Test TellusNotFoundError sets status code to 404."""
        error = TellusNotFoundError("Simulation not found")
        assert error.status_code == 404
        assert "404" in str(error)
        assert "not found" in str(error).lower()

    def test_validation_error_sets_422_status(self):
        """Test TellusValidationError sets status code to 422."""
        error = TellusValidationError("Field required")
        assert error.status_code == 422
        assert "422" in str(error)

    def test_conflict_error_includes_status_code(self):
        """Test TellusConflictError includes provided status code."""
        error_409 = TellusConflictError(409, "Resource exists")
        assert error_409.status_code == 409
        assert "409" in str(error_409)

        error_400 = TellusConflictError(400, "Bad request")
        assert error_400.status_code == 400
        assert "400" in str(error_400)


class TestAPIErrorMetadata:
    """Test TellusAPIError metadata handling."""

    def test_api_error_stores_status_code(self):
        """Test TellusAPIError stores status code."""
        error = TellusAPIError(500, "Server error")
        assert error.status_code == 500

    def test_api_error_stores_message(self):
        """Test TellusAPIError stores message."""
        error = TellusAPIError(500, "Server error")
        assert error.message == "Server error"

    def test_api_error_stores_response_data(self):
        """Test TellusAPIError stores response data."""
        response_data = {
            "detail": "Internal error",
            "error_code": "INTERNAL_ERROR"
        }
        error = TellusAPIError(500, "Server error", response_data)
        assert error.response_data == response_data
        assert error.response_data["error_code"] == "INTERNAL_ERROR"

    def test_api_error_response_data_optional(self):
        """Test TellusAPIError response_data is optional."""
        error = TellusAPIError(500, "Server error")
        assert error.response_data is None

    def test_not_found_error_stores_response_data(self):
        """Test TellusNotFoundError stores response data."""
        response_data = {
            "detail": "Simulation with expid 'UNKNOWN' not found",
            "error_code": "SIMULATION_NOT_FOUND"
        }
        error = TellusNotFoundError("Not found", response_data)
        assert error.response_data == response_data
        assert error.status_code == 404

    def test_validation_error_stores_response_data(self):
        """Test TellusValidationError stores validation details."""
        response_data = {
            "detail": [
                {
                    "loc": ["body", "simulation_id"],
                    "msg": "field required",
                    "type": "value_error.missing"
                }
            ]
        }
        error = TellusValidationError("Validation failed", response_data)
        assert error.response_data == response_data
        assert error.status_code == 422
        assert len(error.response_data["detail"]) == 1


class TestExceptionRaising:
    """Test raising and catching exceptions."""

    def test_catch_base_exception(self):
        """Test catching TellusClientError catches all subclasses."""
        try:
            raise TellusConnectionError("Connection failed")
        except TellusClientError as e:
            assert isinstance(e, TellusConnectionError)

    def test_catch_specific_exception(self):
        """Test catching specific exception type."""
        try:
            raise TellusNotFoundError("Not found")
        except TellusNotFoundError as e:
            assert e.status_code == 404

    def test_catch_api_error_catches_subclasses(self):
        """Test catching TellusAPIError catches HTTP error subclasses."""
        exceptions_to_test = [
            TellusNotFoundError("Not found"),
            TellusValidationError("Validation error"),
            TellusConflictError(409, "Conflict")
        ]

        for exc in exceptions_to_test:
            try:
                raise exc
            except TellusAPIError as e:
                assert isinstance(e, TellusAPIError)

    def test_reraise_with_context(self):
        """Test re-raising exceptions with context."""
        try:
            try:
                raise TellusConnectionError("Connection failed")
            except TellusConnectionError as e:
                raise TellusUploadError("Upload failed due to connection") from e
        except TellusUploadError as e:
            assert isinstance(e.__cause__, TellusConnectionError)
            assert "Upload failed" in str(e)


class TestExceptionUsagePatterns:
    """Test common exception usage patterns."""

    def test_exception_in_try_except_block(self):
        """Test exception handling in try-except block."""
        def failing_operation():
            raise TellusConnectionError("Cannot connect")

        with pytest.raises(TellusConnectionError) as exc_info:
            failing_operation()

        assert "Cannot connect" in str(exc_info.value)

    def test_multiple_exception_types(self):
        """Test catching multiple exception types."""
        def operation_that_might_fail(error_type):
            if error_type == "connection":
                raise TellusConnectionError("Connection failed")
            elif error_type == "auth":
                raise TellusAuthenticationError("Auth failed")
            elif error_type == "timeout":
                raise TellusTimeoutError("Timeout")

        # Test connection error
        with pytest.raises(TellusConnectionError):
            operation_that_might_fail("connection")

        # Test auth error
        with pytest.raises(TellusAuthenticationError):
            operation_that_might_fail("auth")

        # Test timeout error
        with pytest.raises(TellusTimeoutError):
            operation_that_might_fail("timeout")

    def test_exception_with_additional_context(self):
        """Test adding context to exceptions."""
        expid = "PI_001"
        error_msg = f"Failed to upload fingerprint for {expid}: Connection timeout"

        error = TellusUploadError(error_msg)
        assert "PI_001" in str(error)
        assert "Connection timeout" in str(error)
