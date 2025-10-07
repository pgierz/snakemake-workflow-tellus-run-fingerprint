"""
Tellus API Client and Configuration Management.

This module provides configuration loading, validation, and utilities for
interacting with the Tellus fingerprinting API service.
"""

import logging
import os
import time
from typing import Dict, Optional, List, Any

import httpx


logger = logging.getLogger(__name__)


# =============================================================================
# Configuration Loading and Resolution
# =============================================================================

def load_tellus_config(config: Dict) -> Dict:
    """
    Load and normalize Tellus configuration from Snakemake config.

    Extracts Tellus configuration from the Snakemake config dict, handling both
    nested structured config (`config['tellus']`) and legacy flat keys. Applies
    environment variable overrides and fills in default values following the
    configuration precedence rules.

    Parameters
    ----------
    config : dict
        Snakemake configuration dictionary

    Returns
    -------
    dict
        Normalized Tellus configuration with all defaults applied

    Examples
    --------
    >>> config = {"tellus": {"enabled": True}}
    >>> tellus_cfg = load_tellus_config(config)
    >>> tellus_cfg["timeout"]
    30
    """
    # Start with comprehensive defaults
    tellus_config = {
        "enabled": False,
        "server_url": None,  # Will be resolved by resolve_server_url
        "api_url": None,
        "authentication": {
            "api_key_env_var": "TELLUS_API_KEY",
            "api_key": None,
        },
        "connection": {
            "timeout": 30,
            "retry_attempts": 3,
            "retry_delay": 1.0,
            "retry_backoff": 2.0,
            "verify_ssl": True,
        },
        "discovery": {
            "auto_discover": False,
            "port_range": [1968, 2000],
            "discovery_timeout": 5,
        },
        "upload": {
            "compress_large_fingerprints": True,
            "compression_threshold_mb": 1,
            "fingerprint_history_limit": 10,
            "upload_mode": "incremental",
        },
        "error_handling": {
            "fail_on_error": False,
            "log_level": "WARNING",
            "retry_on_network_error": True,
            "fallback_to_local": True,
        },
    }

    # Overlay from structured config if present
    if "tellus" in config:
        tellus_config = _deep_merge(tellus_config, config["tellus"])

    # Support legacy flat keys for backward compatibility
    if "tellus_enabled" in config:
        tellus_config["enabled"] = config["tellus_enabled"]

    # Apply environment variable overrides
    tellus_config = _apply_env_overrides(tellus_config)

    # Resolve server URL with full precedence logic
    tellus_config["server_url"] = resolve_server_url(config)

    # Resolve API key
    tellus_config["api_key"] = resolve_api_key(tellus_config)

    return tellus_config


def resolve_server_url(config: Dict) -> str:
    """
    Resolve Tellus server URL following configuration precedence rules.

    The precedence order (highest to lowest):
    1. Environment variable TELLUS_SERVER_URL or TELLUS_API_URL
    2. config['tellus']['server_url'] (preferred structured key)
    3. config['tellus']['api_url'] (alternative structured key)
    4. config['tellus_api_url'] (legacy flat key)
    5. Default: "http://localhost:1968/api/v0a3"

    Parameters
    ----------
    config : dict
        Snakemake configuration dictionary

    Returns
    -------
    str
        Resolved Tellus server URL

    Examples
    --------
    >>> config = {"tellus": {"server_url": "http://example.com/api"}}
    >>> resolve_server_url(config)
    'http://example.com/api'
    """
    # 1. Check environment variables (highest priority)
    if url := os.getenv("TELLUS_SERVER_URL"):
        return url
    if url := os.getenv("TELLUS_API_URL"):
        return url

    # 2. Check structured config - preferred key
    if "tellus" in config:
        if url := config["tellus"].get("server_url"):
            return url

        # 3. Check structured config - alternative key
        if url := config["tellus"].get("api_url"):
            return url

    # 4. Check legacy flat config
    if url := config.get("tellus_api_url"):
        return url

    # 5. Default value
    default_url = "http://localhost:1968/api/v0a3"
    logger.debug(f"Using default Tellus server URL: {default_url}")
    return default_url


def resolve_api_key(config: Dict) -> Optional[str]:
    """
    Resolve Tellus API key from environment or configuration.

    Reads the API key from the environment variable specified in the config
    (default: TELLUS_API_KEY). Falls back to direct key from config if set
    (not recommended for production).

    Parameters
    ----------
    config : dict
        Tellus configuration dictionary (normalized, from load_tellus_config)

    Returns
    -------
    str or None
        API key if found, None otherwise

    Examples
    --------
    >>> config = {"authentication": {"api_key_env_var": "TELLUS_API_KEY"}}
    >>> # If TELLUS_API_KEY=abc123 in environment
    >>> resolve_api_key(config)
    'abc123'
    """
    auth_config = config.get("authentication", {})

    # Get the environment variable name (default: TELLUS_API_KEY)
    env_var_name = auth_config.get("api_key_env_var", "TELLUS_API_KEY")

    # Try to read from environment first
    if api_key := os.getenv(env_var_name):
        logger.debug(f"Using API key from environment variable: {env_var_name}")
        return api_key

    # Fall back to direct key if specified (not recommended)
    if api_key := auth_config.get("api_key"):
        logger.warning(
            "Using API key from config file. "
            "For security, use environment variable instead: "
            f"export {env_var_name}=your_api_key"
        )
        return api_key

    logger.debug(f"No API key configured (checked {env_var_name} environment variable)")
    return None


def validate_tellus_config(config: Dict) -> List[str]:
    """
    Validate Tellus configuration and return list of error messages.

    Performs basic validation checks:
    - If Tellus is enabled, server_url or api_url must be provided
    - Required fields must be present
    - Type checking for critical parameters

    Parameters
    ----------
    config : dict
        Tellus configuration dictionary (normalized, from load_tellus_config)

    Returns
    -------
    list of str
        List of error messages. Empty list if configuration is valid.

    Examples
    --------
    >>> config = {"enabled": True, "server_url": "http://example.com"}
    >>> validate_tellus_config(config)
    []

    >>> config = {"enabled": True, "server_url": None}
    >>> validate_tellus_config(config)
    ['Tellus is enabled but no server_url is configured']
    """
    errors = []

    # Check if enabled but no server URL
    if config.get("enabled", False):
        if not config.get("server_url"):
            errors.append(
                "Tellus is enabled but no server_url is configured. "
                "Set tellus.server_url in config or TELLUS_SERVER_URL environment variable."
            )

    # Validate timeout range
    timeout = config.get("connection", {}).get("timeout", 30)
    if not isinstance(timeout, int) or timeout < 1 or timeout > 300:
        errors.append(
            f"Invalid timeout value: {timeout}. Must be integer between 1 and 300 seconds.\n"
            f"  Fix: Update config.yaml: tellus.connection.timeout: 30\n"
            f"  Or set environment: export TELLUS_TIMEOUT=30"
        )

    # Validate retry attempts range
    retry_attempts = config.get("connection", {}).get("retry_attempts", 3)
    if not isinstance(retry_attempts, int) or retry_attempts < 1 or retry_attempts > 10:
        errors.append(
            f"Invalid retry_attempts value: {retry_attempts}. Must be integer between 1 and 10.\n"
            f"  Fix: Update config.yaml: tellus.connection.retry_attempts: 3\n"
            f"  Recommended: 3 retries for production, 1 for testing"
        )

    # Validate port range
    port_range = config.get("discovery", {}).get("port_range", [1968, 2000])
    if not isinstance(port_range, list) or len(port_range) != 2:
        errors.append(
            f"Invalid port_range: {port_range}. Must be a list of two integers.\n"
            f"  Fix: Update config.yaml: tellus.discovery.port_range: [1968, 2000]\n"
            f"  Default Tellus port is 1968"
        )
    elif not (1 <= port_range[0] < port_range[1] <= 65535):
        errors.append(
            f"Invalid port_range values: {port_range}. "
            f"Must be [start, end] where 1 <= start < end <= 65535.\n"
            f"  Fix: Ensure start < end and both in valid range\n"
            f"  Example: tellus.discovery.port_range: [1968, 2000]"
        )

    # Validate log level
    valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR"]
    log_level = config.get("error_handling", {}).get("log_level", "WARNING")
    if log_level not in valid_log_levels:
        errors.append(
            f"Invalid log_level: {log_level}. Must be one of: {', '.join(valid_log_levels)}.\n"
            f"  Fix: Update config.yaml: tellus.error_handling.log_level: WARNING\n"
            f"  Use DEBUG for troubleshooting, WARNING for production"
        )

    # Validate upload mode
    valid_upload_modes = ["incremental", "full"]
    upload_mode = config.get("upload", {}).get("upload_mode", "incremental")
    if upload_mode not in valid_upload_modes:
        errors.append(
            f"Invalid upload_mode: {upload_mode}. Must be one of: {', '.join(valid_upload_modes)}.\n"
            f"  Fix: Update config.yaml: tellus.upload.upload_mode: incremental\n"
            f"  'incremental' uploads only changed data, 'full' uploads everything"
        )

    return errors


# =============================================================================
# Helper Functions
# =============================================================================

def _deep_merge(base: Dict, override: Dict) -> Dict:
    """
    Deep merge two dictionaries (override takes precedence).

    Parameters
    ----------
    base : dict
        Base dictionary with default values
    override : dict
        Override dictionary with custom values

    Returns
    -------
    dict
        Merged dictionary
    """
    result = base.copy()
    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _apply_env_overrides(config: Dict) -> Dict:
    """
    Apply environment variable overrides to Tellus configuration.

    Parameters
    ----------
    config : dict
        Tellus configuration dictionary

    Returns
    -------
    dict
        Configuration with environment overrides applied
    """
    # Override enabled flag
    if env_enabled := os.getenv("TELLUS_ENABLED"):
        config["enabled"] = env_enabled.lower() in ("true", "1", "yes", "on")

    # Override timeout
    if env_timeout := os.getenv("TELLUS_TIMEOUT"):
        try:
            config["connection"]["timeout"] = int(env_timeout)
        except ValueError:
            pass  # Ignore invalid values

    # Override verify_ssl
    if env_verify_ssl := os.getenv("TELLUS_VERIFY_SSL"):
        config["connection"]["verify_ssl"] = env_verify_ssl.lower() in (
            "true",
            "1",
            "yes",
            "on",
        )

    # Override auto_discover
    if env_auto_discover := os.getenv("TELLUS_AUTO_DISCOVER"):
        config["discovery"]["auto_discover"] = env_auto_discover.lower() in (
            "true",
            "1",
            "yes",
            "on",
        )

    # Override fail_on_error
    if env_fail_on_error := os.getenv("TELLUS_FAIL_ON_ERROR"):
        config["error_handling"]["fail_on_error"] = env_fail_on_error.lower() in (
            "true",
            "1",
            "yes",
            "on",
        )

    return config


# =============================================================================
# Exception Classes
# =============================================================================

class TellusClientError(Exception):
    """Base exception for Tellus client errors."""
    pass


class TellusConnectionError(TellusClientError):
    """Cannot connect to Tellus server."""
    pass


class TellusAuthenticationError(TellusClientError):
    """API key invalid or missing."""
    pass


class TellusUploadError(TellusClientError):
    """Fingerprint upload failed."""
    pass


class TellusTimeoutError(TellusClientError):
    """Request timeout errors."""
    pass


class TellusAPIError(TellusClientError):
    """Base for HTTP 4xx/5xx errors."""

    def __init__(
        self,
        status_code: int,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize API error.

        Parameters
        ----------
        status_code : int
            HTTP status code
        message : str
            Human-readable error message
        response_data : Optional[Dict[str, Any]]
            Full response JSON (if available)
        """
        self.status_code = status_code
        self.message = message
        self.response_data = response_data
        super().__init__(f"HTTP {status_code}: {message}")


class TellusNotFoundError(TellusAPIError):
    """HTTP 404 - Resource not found."""

    def __init__(
        self,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """Initialize with status_code=404."""
        super().__init__(404, message, response_data)


class TellusValidationError(TellusAPIError):
    """HTTP 422 - Request validation failed."""

    def __init__(
        self,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """Initialize with status_code=422."""
        super().__init__(422, message, response_data)


class TellusConflictError(TellusAPIError):
    """HTTP 400/409 - Resource already exists or conflict."""

    def __init__(
        self,
        status_code: int,
        message: str,
        response_data: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize conflict error.

        Parameters
        ----------
        status_code : int
            400 or 409
        message : str
            Error message
        response_data : Optional[Dict[str, Any]]
            Full response JSON
        """
        super().__init__(status_code, message, response_data)


# =============================================================================
# TellusClient Class
# =============================================================================

class TellusClient:
    """
    Low-level HTTP client for Tellus REST API.

    Responsibilities
    ----------------
    - HTTP connection management (httpx)
    - Request/response handling
    - Error translation to custom exceptions
    - Auto-discovery of API server
    - Context manager support

    Does NOT
    --------
    - Parse/validate DTOs (workflow handles that)
    - Implement business logic
    - Cache responses
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        verify_ssl: bool = True,
        auto_discover: bool = False
    ) -> None:
        """
        Initialize Tellus REST API client.

        Parameters
        ----------
        base_url : Optional[str]
            Full API base URL (e.g., "http://localhost:1968/api/v0a3").
            If None, tries configuration sources in order:
            1. TELLUS_API_URL environment variable
            2. tellus.server_url from config
            3. Auto-discovery if auto_discover=True
            4. Default: "http://localhost:1968/api/v0a3"
        api_key : Optional[str]
            API key for authentication (if required)
        timeout : float
            Request timeout in seconds (default: 30.0)
        verify_ssl : bool
            Whether to verify SSL certificates (default: True)
        auto_discover : bool
            Attempt to auto-discover API server on localhost (default: False)

        Raises
        ------
        TellusConnectionError
            If base_url is unreachable
        """
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.auto_discover = auto_discover
        self.retries = 3
        self.retry_delay = 1.0

        # Resolve base URL
        self.base_url = self._resolve_base_url(base_url)

        # Initialize httpx client
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            verify=self.verify_ssl,
            headers=headers
        )

        logger.info(f"Initialized TellusClient with base_url: {self.base_url}")

    def _resolve_base_url(self, base_url: Optional[str]) -> str:
        """
        Resolve API base URL from multiple sources.

        Priority order:
        1. Explicit base_url parameter (if provided)
        2. Environment variable TELLUS_API_URL
        3. Auto-discovery (if enabled)
        4. Default: 'http://localhost:1968/api/v0a3'

        Parameters
        ----------
        base_url : Optional[str]
            Explicit URL (highest priority)

        Returns
        -------
        str
            Resolved base URL (always ends with trailing slash)
        """
        # Priority 1: Explicit parameter
        if base_url:
            url = base_url.rstrip("/") + "/"
            logger.debug(f"Using explicit base_url: {url}")
            return url

        # Priority 2: Environment variable
        env_url = os.environ.get("TELLUS_API_URL")
        if env_url:
            url = env_url.rstrip("/") + "/"
            logger.debug(f"Using TELLUS_API_URL from environment: {url}")
            return url

        # Priority 3: Auto-discovery
        if self.auto_discover:
            discovered_url = self.discover_api_server()
            if discovered_url:
                url = discovered_url.rstrip("/") + "/"
                logger.info(f"Auto-discovered API server: {url}")
                return url
            else:
                logger.warning("Auto-discovery failed, falling back to default")

        # Priority 4: Default
        default_url = "http://localhost:1968/api/v0a3/"
        logger.debug(f"Using default base_url: {default_url}")
        return default_url

    def discover_api_server(
        self,
        start_port: int = 1968,
        end_port: int = 2000
    ) -> Optional[str]:
        """
        Auto-discover running Tellus API server on localhost.

        Scans localhost ports in the specified range, checking for
        a healthy Tellus API server by calling the health endpoint.

        Parameters
        ----------
        start_port : int
            Start of port range to scan (default: 1968)
        end_port : int
            End of port range to scan (default: 2000)

        Returns
        -------
        Optional[str]
            Full API base URL if found (e.g., "http://localhost:1968/api/v0a3")
            None if no server found

        Notes
        -----
        - Scans ports with 1-second timeout per port
        - Stops on first successful health check
        - Logs scanned ports at DEBUG level
        """
        logger.info(f"Auto-discovering Tellus API server (ports {start_port}-{end_port})")

        for port in range(start_port, end_port + 1):
            url = f"http://localhost:{port}/api/v0a3"
            health_url = f"{url}/health"

            try:
                response = httpx.get(health_url, timeout=1.0)
                if response.status_code == 200:
                    logger.info(f"Found Tellus API server at port {port}")
                    return url
            except (httpx.ConnectError, httpx.TimeoutException):
                logger.debug(f"Port {port}: No server found")
                continue
            except Exception as e:
                logger.debug(f"Port {port}: Error - {e}")
                continue

        logger.warning(f"No Tellus API server found in port range {start_port}-{end_port}")
        return None

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute HTTP request with retry logic and error handling.

        This is the core HTTP method used by all API operations.
        Implements exponential backoff retry logic.

        Parameters
        ----------
        method : str
            HTTP method (GET, POST, PUT, DELETE)
        endpoint : str
            API endpoint path (relative to base_url)
        params : Optional[Dict[str, Any]]
            Query parameters dict
        json : Optional[Dict[str, Any]]
            JSON request body dict
        headers : Optional[Dict[str, str]]
            Additional HTTP headers dict
        **kwargs
            Additional keyword arguments to pass to httpx

        Returns
        -------
        Dict[str, Any]
            Parsed JSON response as dict

        Raises
        ------
        TellusConnectionError
            Network/connection errors (cannot reach server)
        TellusTimeoutError
            Request timeout (exceeds configured timeout)
        TellusNotFoundError
            HTTP 404 (resource not found)
        TellusValidationError
            HTTP 422 (request validation failed)
        TellusConflictError
            HTTP 400/409 (resource exists or conflict)
        TellusAuthenticationError
            HTTP 401/403 (authentication failed)
        TellusAPIError
            Other HTTP 4xx/5xx errors
        """
        attempt = 0
        last_exception = None

        while attempt < self.retries:
            try:
                logger.debug(f"{method} {endpoint} (attempt {attempt + 1}/{self.retries})")

                response = self.client.request(
                    method=method,
                    url=endpoint,
                    params=params,
                    json=json,
                    headers=headers,
                    **kwargs
                )

                # Raise for HTTP errors
                response.raise_for_status()

                # Parse JSON response
                if response.status_code == 204:
                    return {}
                return response.json()

            except httpx.ConnectError as e:
                last_exception = TellusConnectionError(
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
                logger.warning(f"Connection error (attempt {attempt + 1}/{self.retries}): {e}")

            except httpx.TimeoutException as e:
                last_exception = TellusTimeoutError(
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
                logger.warning(f"Timeout error (attempt {attempt + 1}/{self.retries}): {e}")

            except httpx.HTTPStatusError as e:
                # Extract error details from response
                try:
                    error_data = e.response.json()
                    error_message = error_data.get("detail", str(e))
                except Exception:
                    error_data = None
                    error_message = str(e)

                status_code = e.response.status_code

                # Map to specific exceptions
                if status_code == 404:
                    raise TellusNotFoundError(error_message, error_data)
                elif status_code == 422:
                    raise TellusValidationError(error_message, error_data)
                elif status_code in (400, 409):
                    raise TellusConflictError(status_code, error_message, error_data)
                elif status_code in (401, 403):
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
                elif 500 <= status_code < 600:
                    # Retry server errors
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
                    logger.error(f"Server error (attempt {attempt + 1}/{self.retries}): {error_message}")
                else:
                    raise TellusAPIError(status_code, error_message, error_data)

            # Retry with exponential backoff
            attempt += 1
            if attempt < self.retries:
                delay = self.retry_delay * (2 ** attempt)
                logger.info(f"Retrying in {delay}s...")
                time.sleep(delay)

        # All retries exhausted
        if last_exception:
            raise last_exception
        else:
            raise TellusConnectionError("All retry attempts failed")

    def __enter__(self) -> "TellusClient":
        """
        Enter context manager.

        Returns
        -------
        TellusClient
            Self for use in 'with' statement
        """
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Exit context manager and close HTTP client.

        Parameters
        ----------
        exc_type : Optional[type]
            Exception type (if exception occurred)
        exc_val : Optional[BaseException]
            Exception value (if exception occurred)
        exc_tb : Optional[Any]
            Exception traceback (if exception occurred)
        """
        self.close()

    def close(self) -> None:
        """
        Close httpx client and release resources.

        Safe to call multiple times (idempotent).
        Closes persistent HTTP connections and frees resources.
        """
        if self.client:
            self.client.close()
            logger.debug("TellusClient closed")


# =============================================================================
# TellusSimulationAPI Class
# =============================================================================

class TellusSimulationAPI:
    """
    High-level API for simulation operations.

    Provides convenience methods for common simulation management tasks,
    abstracting away the low-level HTTP details. All methods use the
    underlying TellusClient for HTTP communication.

    Responsibilities
    ----------------
    - Simulation CRUD operations
    - Search and filtering
    - Attribute management
    - Idempotent operations (find_or_create)

    Does NOT
    --------
    - Implement retry logic (handled by TellusClient)
    - Manage HTTP connections (handled by TellusClient)
    """

    def __init__(self, client: TellusClient) -> None:
        """
        Initialize simulation API wrapper.

        Parameters
        ----------
        client : TellusClient
            TellusClient instance to use for HTTP requests

        Examples
        --------
        >>> with TellusClient() as client:
        ...     api = TellusSimulationAPI(client)
        ...     sim = api.find_simulation_by_expid("PI_2284_r1")
        """
        self.client = client

    def find_simulation_by_expid(self, expid: str) -> Optional[Dict[str, Any]]:
        """
        Find simulation by experiment ID (expid).

        Searches for simulation where simulation_id matches expid exactly.
        Uses Tellus search endpoint with text-based filtering.

        Parameters
        ----------
        expid : str
            Experiment identifier (e.g., "PI_2284_r1")

        Returns
        -------
        Optional[Dict[str, Any]]
            Simulation dict if found, None otherwise

            Dict structure (matches SimulationDto):
            {
                "simulation_id": "PI_2284_r1",
                "uid": "abc-123-def-456",
                "attributes": {
                    "realm": "ocean",
                    "resolution": "CORE2",
                    ...
                },
                "locations": {...},
                "namelists": {...},
                "workflows": {...}
            }

        Notes
        -----
        - Search is text-based, may return partial matches
        - Always validates simulation_id exactly matches expid
        - Returns None if no exact match found (not exception)
        - Only searches first page (50 results)

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> # Found
        >>> sim = api.find_simulation_by_expid("PI_2284_r1")
        >>> if sim:
        ...     print(f"Found: {sim['uid']}")
        >>> # Not found
        >>> sim = api.find_simulation_by_expid("NONEXISTENT")
        >>> if sim is None:
        ...     print("Not found")
        """
        try:
            # GET /simulations/?search={expid}&page=1&page_size=50
            response = self.client._request(
                method="GET",
                endpoint="simulations/",
                params={"search": expid, "page": 1, "page_size": 50}
            )

            # Extract simulations list from paginated response
            simulations = response.get("results", [])

            # Filter for exact match on simulation_id
            for sim in simulations:
                if sim.get("simulation_id") == expid:
                    logger.debug(f"Found simulation with expid '{expid}': {sim.get('uid')}")
                    return sim

            logger.debug(f"No simulation found with expid '{expid}'")
            return None

        except TellusNotFoundError:
            # No results found
            return None

    def create_simulation(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create new simulation entry.

        Parameters
        ----------
        metadata : Dict[str, Any]
            Simulation metadata dict

            Expected keys (all optional except experiment_id/expid):
            {
                "experiment_id": str,         # Required - becomes simulation_id
                "expid": str,                 # Alternative to experiment_id
                "model_id": str,              # e.g., "fesom-2.5"
                "path": str,                  # e.g., "/work/ab0246/a270077/PI_2284_r1"
                "attrs": Dict[str, Any],      # Custom attributes
                "namelists": Dict[str, Any],  # Namelist data
                "snakemakes": Dict[str, Any], # Or "workflows"
            }

        Returns
        -------
        Dict[str, Any]
            Created simulation dict (includes generated uid)

            Example return:
            {
                "simulation_id": "PI_2284_r1",
                "uid": "generated-uuid-here",
                "attributes": {...},
                "locations": {},
                "namelists": {...},
                "workflows": {...}
            }

        Raises
        ------
        TellusConflictError
            If simulation with expid already exists (HTTP 400)
        TellusValidationError
            If metadata validation fails (HTTP 422)
        TellusConnectionError
            If API server is unreachable
        TellusTimeoutError
            If request times out

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> # Minimal creation
        >>> sim = api.create_simulation(
        ...     metadata={"experiment_id": "PI_2284_r1"}
        ... )
        >>> # Full metadata
        >>> sim = api.create_simulation(
        ...     metadata={
        ...         "experiment_id": "PI_2284_r1",
        ...         "model_id": "fesom-2.5",
        ...         "path": "/work/ab0246/a270077/PI_2284_r1",
        ...         "attrs": {
        ...             "realm": "ocean",
        ...             "resolution": "CORE2",
        ...             "experiment_type": "piControl"
        ...         },
        ...         "namelists": {
        ...             "ice_in": {...},
        ...             "ocean_in": {...}
        ...         },
        ...         "workflows": {
        ...             "fingerprint": {
        ...                 "status": "pending",
        ...                 "last_run": None
        ...             }
        ...         }
        ...     }
        ... )
        >>> print(f"Created simulation: {sim['uid']}")
        """
        # Extract expid from metadata (critical mapping)
        expid = metadata.get("experiment_id") or metadata.get("expid")
        if not expid:
            raise ValueError("metadata must contain 'experiment_id' or 'expid'")

        # Build Tellus API payload with correct field mapping
        payload = {
            "simulation_id": expid,  # CRITICAL: workflow uses expid, API uses simulation_id
            "model_id": metadata.get("model_id"),
            "path": metadata.get("path"),
            "attrs": metadata.get("attrs", {}),
            "namelists": metadata.get("namelists", {}),
            "snakemakes": metadata.get("snakemakes") or metadata.get("workflows", {})
        }

        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}

        # POST /simulations/
        response = self.client._request(
            method="POST",
            endpoint="simulations/",
            json=payload
        )

        logger.info(f"Created simulation '{expid}' with uid: {response.get('uid')}")
        return response

    def find_or_create_simulation(
        self,
        expid: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Find existing simulation or create if not found (idempotent).

        This is the primary method for workflow integration.
        Safe to call multiple times - always returns a simulation.

        Parameters
        ----------
        expid : str
            Experiment identifier
        metadata : Dict[str, Any]
            Metadata to use if creating (ignored if simulation exists)

        Returns
        -------
        Dict[str, Any]
            Simulation dict (existing or newly created)

        Raises
        ------
        TellusValidationError
            If creation fails due to invalid metadata
        TellusConnectionError
            If API server is unreachable
        TellusTimeoutError
            If request times out

        Notes
        -----
        - Idempotent: safe to call multiple times
        - Does NOT update existing simulations
        - Metadata only used if creating new simulation
        - If simulation exists, metadata parameter is ignored

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> metadata = {
        ...     "model_id": "fesom-2.5",
        ...     "attrs": {"realm": "ocean"}
        ... }
        >>> # First call - creates simulation
        >>> sim1 = api.find_or_create_simulation("PI_2284_r1", metadata)
        >>> print(f"Created: {sim1['uid']}")
        >>> # Second call - returns existing
        >>> sim2 = api.find_or_create_simulation("PI_2284_r1", metadata)
        >>> assert sim1['uid'] == sim2['uid']  # Same simulation
        """
        # Try to find existing simulation first
        existing_sim = self.find_simulation_by_expid(expid)
        if existing_sim:
            logger.debug(f"Found existing simulation '{expid}'")
            return existing_sim

        # Not found - create new simulation
        logger.debug(f"Simulation '{expid}' not found, creating new one")
        # Ensure metadata has expid
        metadata_with_expid = metadata.copy()
        metadata_with_expid["experiment_id"] = expid
        return self.create_simulation(metadata_with_expid)

    def update_simulation(
        self,
        simulation_id: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update existing simulation metadata.

        Supports partial updates - only provided fields are changed.
        Use this for updating large metadata sections (attrs, namelists, workflows).
        For single attribute updates, use add_attribute() instead.

        Parameters
        ----------
        simulation_id : str
            Simulation ID (expid or uid)
            Can be either:
            - simulation_id: "PI_2284_r1"
            - uid: "abc-123-def-456"
        data : Dict[str, Any]
            Fields to update (partial update supported)
            Allowed keys:
            {
                "model_id": str,
                "path": str,
                "attrs": Dict[str, Any],
                "namelists": Dict[str, Any],
                "snakemakes": Dict[str, Any],  # or "workflows"
            }

        Returns
        -------
        Dict[str, Any]
            Updated simulation dict

        Raises
        ------
        TellusNotFoundError
            If simulation doesn't exist (HTTP 404)
        TellusValidationError
            If update data is invalid (HTTP 422)
        TellusConnectionError
            If API server is unreachable
        TellusTimeoutError
            If request times out

        Notes
        -----
        - Partial updates: only provided fields are changed
        - WARNING: attrs/namelists/workflows are REPLACED, not merged!
        - To merge attributes, use add_attribute() instead
        - Empty dicts are valid (clears that section)

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> # Update single field
        >>> sim = api.update_simulation(
        ...     simulation_id="PI_2284_r1",
        ...     data={"model_id": "fesom-2.6"}
        ... )
        >>> # Update multiple fields
        >>> sim = api.update_simulation(
        ...     simulation_id="PI_2284_r1",
        ...     data={
        ...         "model_id": "fesom-2.6",
        ...         "path": "/new/path/PI_2284_r1"
        ...     }
        ... )
        """
        # PUT /simulations/{simulation_id}
        response = self.client._request(
            method="PUT",
            endpoint=f"simulations/{simulation_id}",
            json=data
        )

        logger.info(f"Updated simulation '{simulation_id}'")
        return response

    def add_attribute(
        self,
        simulation_id: str,
        key: str,
        value: Any
    ) -> None:
        """
        Add or update a single simulation attribute.

        More efficient than update_simulation() for single attribute changes.
        Preserves all other attributes (does not replace entire attrs dict).

        Parameters
        ----------
        simulation_id : str
            Simulation ID (expid or uid)
        key : str
            Attribute key (e.g., "fingerprint_status")
        value : Any
            Attribute value (will be converted to string)
            Can be any JSON-serializable type:
            - str: stored as-is
            - int/float: converted to str
            - bool: converted to "true"/"false"
            - datetime: convert to ISO format first
            - dict/list: JSON-serialized

        Returns
        -------
        None
            Operation is void

        Raises
        ------
        TellusNotFoundError
            If simulation doesn't exist (HTTP 404)
        TellusValidationError
            If key/value is invalid (HTTP 422)
        TellusConnectionError
            If API server is unreachable
        TellusTimeoutError
            If request times out

        Notes
        -----
        - Overwrites if key already exists (idempotent)
        - Value is always stored as string in API
        - More efficient than update_simulation() for single attrs
        - Preserves all other attributes

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> # String value
        >>> api.add_attribute("PI_2284_r1", "fingerprint_status", "completed")
        >>> # Integer value
        >>> api.add_attribute("PI_2284_r1", "output_file_count", 42)
        >>> # Boolean value
        >>> api.add_attribute("PI_2284_r1", "has_restart_files", True)
        >>> # Datetime value
        >>> from datetime import datetime
        >>> api.add_attribute("PI_2284_r1", "last_poll_time", datetime.now().isoformat())
        """
        # POST /simulations/{simulation_id}/attributes
        payload = {
            "key": key,
            "value": str(value)
        }

        self.client._request(
            method="POST",
            endpoint=f"simulations/{simulation_id}/attributes",
            json=payload
        )

        logger.debug(f"Added attribute '{key}' to simulation '{simulation_id}'")

    def get_simulation_attributes(self, simulation_id: str) -> Dict[str, Any]:
        """
        Get all attributes for a simulation.

        Parameters
        ----------
        simulation_id : str
            Simulation ID (expid or uid)

        Returns
        -------
        Dict[str, Any]
            Dict of attribute key-value pairs

            Example:
            {
                "fingerprint_status": "completed",
                "last_poll_time": "2025-10-07T12:00:00Z",
                "output_file_count": "42",
                "has_restart_files": "True",
                "realm": "ocean",
                "resolution": "CORE2"
            }

        Raises
        ------
        TellusNotFoundError
            If simulation doesn't exist (HTTP 404)
        TellusConnectionError
            If API server is unreachable
        TellusTimeoutError
            If request times out

        Notes
        -----
        - Returns empty dict {} if simulation has no attributes
        - All values are strings (convert back if needed)
        - Does not include namelists/workflows (use get_simulation for those)

        Examples
        --------
        >>> api = TellusSimulationAPI(client)
        >>> # Get all attributes
        >>> attrs = api.get_simulation_attributes("PI_2284_r1")
        >>> # Check specific attribute
        >>> if attrs.get("fingerprint_status") == "completed":
        ...     print("Fingerprinting completed")
        >>> # Parse types
        >>> file_count = int(attrs.get("output_file_count", "0"))
        >>> has_restarts = attrs.get("has_restart_files") == "True"
        """
        # GET /simulations/{simulation_id}/attributes
        response = self.client._request(
            method="GET",
            endpoint=f"simulations/{simulation_id}/attributes"
        )

        # Extract attributes dict from AttributesResponse
        attributes = response.get("attributes", {})
        logger.debug(f"Retrieved {len(attributes)} attributes for simulation '{simulation_id}'")
        return attributes


# =============================================================================
# Fingerprint Upload Helper Functions (Agent 3)
# =============================================================================

import json
import gzip
import base64
from datetime import datetime


def prepare_fingerprint_for_upload(fingerprint_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract metadata from fingerprint for simulation creation.

    Prepares fingerprint data for upload by extracting relevant metadata
    that will be used for simulation creation and attribute storage.

    Parameters
    ----------
    fingerprint_data : dict
        Complete fingerprint data structure containing workflow metadata,
        file information, and execution details

    Returns
    -------
    dict
        Metadata dictionary with keys:
        - experiment_id : str
        - model_id : str
        - attrs : dict of additional attributes

    Examples
    --------
    >>> fingerprint = {
    ...     "experiment_id": "PI-001",
    ...     "workflow_config": {"model": "FESOM2"},
    ...     "start_time": "2025-10-07T10:00:00"
    ... }
    >>> metadata = prepare_fingerprint_for_upload(fingerprint)
    >>> metadata['experiment_id']
    'PI-001'
    """
    workflow_config = fingerprint_data.get('workflow_config', {})

    metadata = {
        'experiment_id': fingerprint_data.get('experiment_id', 'unknown'),
        'model_id': workflow_config.get('model', 'unknown'),
        'attrs': {
            'workflow_system': fingerprint_data.get('workflow_system', 'snakemake'),
            'start_time': fingerprint_data.get('start_time'),
            'end_time': fingerprint_data.get('end_time'),
            'status': fingerprint_data.get('status', 'completed'),
            'hostname': fingerprint_data.get('environment', {}).get('hostname'),
            'user': fingerprint_data.get('environment', {}).get('user'),
            'workflow_version': fingerprint_data.get('workflow_version'),
            'git_commit': fingerprint_data.get('git_info', {}).get('commit'),
            'git_branch': fingerprint_data.get('git_info', {}).get('branch'),
        }
    }

    # Remove None values from attrs
    metadata['attrs'] = {k: v for k, v in metadata['attrs'].items() if v is not None}

    logger.debug(f"Prepared metadata for experiment {metadata['experiment_id']}")
    return metadata


def compress_fingerprint_if_needed(
    fingerprint_json: str,
    threshold_bytes: int = 1048576
) -> str:
    """
    Compress fingerprint JSON if size exceeds threshold.

    Applies gzip compression and base64 encoding to large fingerprints
    to reduce upload size and improve API performance.

    Parameters
    ----------
    fingerprint_json : str
        JSON-serialized fingerprint data
    threshold_bytes : int, optional
        Size threshold in bytes (default: 1MB = 1048576 bytes)
        Fingerprints larger than this will be compressed

    Returns
    -------
    str
        Compressed and base64-encoded string if size > threshold,
        otherwise returns original JSON string

    Notes
    -----
    Compressed fingerprints are prefixed with 'gzip:' to indicate
    compression was applied. Consumers must detect this prefix and
    decompress accordingly.

    Examples
    --------
    >>> small_json = '{"test": "data"}'
    >>> result = compress_fingerprint_if_needed(small_json, threshold_bytes=100)
    >>> result == small_json
    True

    >>> large_json = '{"data": "' + 'x' * 2000000 + '"}'
    >>> result = compress_fingerprint_if_needed(large_json)
    >>> result.startswith('gzip:')
    True
    """
    size_bytes = len(fingerprint_json.encode('utf-8'))
    size_mb = size_bytes / (1024 * 1024)

    if size_bytes <= threshold_bytes:
        logger.debug(
            f"Fingerprint size: {size_bytes:,} bytes ({size_mb:.2f} MB), "
            f"below threshold ({threshold_bytes:,} bytes), not compressing"
        )
        return fingerprint_json

    logger.info(f"Compressing fingerprint ({size_mb:.2f} MB)...")
    # Compress and encode
    compressed = gzip.compress(fingerprint_json.encode('utf-8'))
    encoded = base64.b64encode(compressed).decode('ascii')

    compressed_size = len(encoded)
    compressed_mb = compressed_size / (1024 * 1024)
    compression_ratio = (1 - compressed_size / size_bytes) * 100
    logger.info(
        f"Compression complete: {size_mb:.2f} MB -> {compressed_mb:.2f} MB "
        f"({compression_ratio:.1f}% reduction)"
    )

    # Prefix to indicate compression
    return f"gzip:{encoded}"


def upload_fingerprint_to_tellus(
    client: TellusSimulationAPI,
    expid: str,
    fingerprint_data: Dict[str, Any],
    compress: bool = True
) -> Dict[str, Any]:
    """
    Upload workflow fingerprint to Tellus as simulation attributes.

    Main orchestration function for uploading fingerprints. Handles metadata
    extraction, simulation creation/lookup, compression, and attribute uploads.

    Parameters
    ----------
    client : TellusSimulationAPI
        Configured Tellus API client
    expid : str
        Experiment ID
    fingerprint_data : dict
        Complete fingerprint data structure
    compress : bool, optional
        Whether to compress large fingerprints (default: True)

    Returns
    -------
    dict
        Upload result with keys:
        - simulation_id : str
        - status : str ('uploaded')
        - fingerprint_size : int (bytes)
        - compressed : bool
        - metrics_uploaded : int (count)

    Raises
    ------
    TellusUploadError
        If upload fails at any stage

    Examples
    --------
    >>> base_client = TellusClient("http://localhost:1968/api/v0a3", "api_key")
    >>> client = TellusSimulationAPI(base_client)
    >>> fingerprint = {"experiment_id": "PI-001", "files": [...]}
    >>> result = upload_fingerprint_to_tellus(client, "PI-001", fingerprint)
    >>> result['status']
    'uploaded'

    Notes
    -----
    Uploads three types of data:
    1. Latest fingerprint as 'fingerprint_latest' attribute
    2. Timestamped snapshot as 'fingerprint_{timestamp}' attribute
    3. Key metrics as individual attributes (file count, errors, etc.)
    """
    try:
        logger.info(f"Starting fingerprint upload for experiment '{expid}'")

        # Step 1: Prepare metadata from fingerprint
        logger.debug("Step 1/7: Preparing metadata from fingerprint")
        metadata = prepare_fingerprint_for_upload(fingerprint_data)

        # Step 2: Find or create simulation
        logger.debug("Step 2/7: Finding or creating simulation")
        simulation = client.find_or_create_simulation(expid, metadata)
        sim_id = simulation['simulation_id']
        logger.info(f"Using simulation: {sim_id} (uid: {simulation.get('uid', 'N/A')})")

        # Step 3: Serialize fingerprint to JSON
        logger.debug("Step 3/7: Serializing fingerprint to JSON")
        fp_json = json.dumps(fingerprint_data, indent=2)
        original_size = len(fp_json.encode('utf-8'))
        original_mb = original_size / (1024 * 1024)
        logger.debug(f"Fingerprint serialized: {original_size:,} bytes ({original_mb:.2f} MB)")

        # Step 4: Compress if enabled and needed
        logger.debug("Step 4/7: Checking compression requirements")
        was_compressed = False
        if compress:
            compressed_fp = compress_fingerprint_if_needed(fp_json)
            was_compressed = compressed_fp.startswith('gzip:')
            fp_json = compressed_fp
        else:
            logger.debug("Compression disabled by configuration")

        # Step 5: Upload as 'fingerprint_latest' attribute
        logger.info("Step 5/7: Uploading 'fingerprint_latest' attribute...")
        client.add_attribute(sim_id, 'fingerprint_latest', fp_json)
        logger.debug("'fingerprint_latest' upload complete")

        # Step 6: Upload timestamped version
        logger.info("Step 6/7: Uploading timestamped snapshot...")
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        timestamped_key = f'fingerprint_{timestamp}'
        client.add_attribute(sim_id, timestamped_key, fp_json)
        logger.debug(f"Timestamped snapshot '{timestamped_key}' upload complete")

        # Step 7: Extract and upload key metrics
        logger.info("Step 7/7: Uploading fingerprint metrics...")
        files = fingerprint_data.get('files', [])
        errors = fingerprint_data.get('errors', [])

        metrics = {
            'fingerprint_timestamp': datetime.now().isoformat(),
            'fingerprint_file_count': len(files),
            'fingerprint_error_count': len(errors),
            'fingerprint_total_size_bytes': sum(
                f.get('size', 0) for f in files
            ),
            'fingerprint_workflow_status': fingerprint_data.get('status', 'unknown'),
            'fingerprint_compressed': was_compressed,
        }

        # Add execution time if available
        start_time = fingerprint_data.get('start_time')
        end_time = fingerprint_data.get('end_time')
        if start_time and end_time:
            try:
                start_dt = datetime.fromisoformat(start_time)
                end_dt = datetime.fromisoformat(end_time)
                duration_seconds = (end_dt - start_dt).total_seconds()
                metrics['fingerprint_duration_seconds'] = duration_seconds
            except (ValueError, TypeError) as e:
                logger.warning(f"Could not calculate duration: {e}")

        # Upload each metric
        logger.debug(f"Uploading {len(metrics)} metrics as individual attributes")
        for key, value in metrics.items():
            client.add_attribute(sim_id, key, value)
        logger.debug("Metrics upload complete")

        result = {
            'simulation_id': sim_id,
            'status': 'uploaded',
            'fingerprint_size': original_size,
            'compressed': was_compressed,
            'metrics_uploaded': len(metrics),
        }

        logger.info(
            f"Fingerprint upload complete for '{expid}' - "
            f"Size: {original_mb:.2f} MB, "
            f"Compressed: {was_compressed}, "
            f"Metrics: {len(metrics)}"
        )

        return result

    except TellusAPIError as e:
        # Re-raise Tellus API errors as upload errors with context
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
    except Exception as e:
        # Catch any other errors
        logger.error(f"Unexpected error during fingerprint upload for '{expid}': {type(e).__name__}: {e}")
        raise TellusUploadError(
            f"Unexpected error uploading fingerprint for experiment '{expid}'\n"
            f"Error type: {type(e).__name__}\n"
            f"Error: {e}\n\n"
            f"This may be a bug. Please report with:\n"
            f"  - Full error traceback\n"
            f"  - Fingerprint size and structure\n"
            f"  - Configuration settings\n"
            f"  - See: docs/guides/contributing.md#reporting-bugs"
        ) from e


# =============================================================================
# Utility Functions
# =============================================================================

def create_client_from_config(config: Dict[str, Any]) -> TellusSimulationAPI:
    """
    Create Tellus simulation API client from configuration dictionary.

    Parameters
    ----------
    config : dict
        Configuration dictionary (from load_tellus_config) with keys:
        - server_url : str
        - api_key : str (optional)
        - connection.timeout : int (optional)
        - connection.verify_ssl : bool (optional)
        - discovery.auto_discover : bool (optional)

    Returns
    -------
    TellusSimulationAPI
        Configured high-level simulation API client

    Raises
    ------
    ValueError
        If required configuration is missing

    Examples
    --------
    >>> config = load_tellus_config(snakemake_config)
    >>> client = create_client_from_config(config)
    >>> result = upload_fingerprint_to_tellus(client, "PI-001", fingerprint_data)
    """
    connection_config = config.get('connection', {})
    discovery_config = config.get('discovery', {})

    # Create low-level client
    base_client = TellusClient(
        base_url=config.get('server_url'),
        api_key=config.get('api_key'),
        timeout=connection_config.get('timeout', 30.0),
        verify_ssl=connection_config.get('verify_ssl', True),
        auto_discover=discovery_config.get('auto_discover', False)
    )

    # Wrap in high-level API
    return TellusSimulationAPI(base_client)
