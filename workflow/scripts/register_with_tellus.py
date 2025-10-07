#!/usr/bin/env python3
"""
Snakemake script: Register fingerprint with Tellus API.

This is called by the register_with_tellus rule to upload fingerprints
to the Tellus database, creating SimulationEntity with fingerprint attributes.
"""

import sys
import yaml
import json
import logging
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus,
    TellusClientError,
    TellusConnectionError,
    TellusAuthenticationError,
    TellusUploadError,
    TellusTimeoutError,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _write_success_log(
    result: dict,
    experiment_id: str,
    fingerprint_data: dict,
    output_file: Path
) -> None:
    """
    Write successful registration information to log file.

    Parameters
    ----------
    result : dict
        Upload result from upload_fingerprint_to_tellus
    experiment_id : str
        Experiment identifier
    fingerprint_data : dict
        Original fingerprint data
    output_file : Path
        Output JSON log file path
    """
    registration_log = {
        "timestamp": datetime.now().isoformat(),
        "experiment_id": experiment_id,
        "simulation_id": result["simulation_id"],
        "status": "success",
        "upload_details": {
            "fingerprint_size_bytes": result.get("fingerprint_size", 0),
            "compressed": result.get("compressed", False),
            "metrics_uploaded": result.get("metrics_uploaded", 0),
        },
        "fingerprint_summary": {
            "file_count": len(fingerprint_data.get("files", [])),
            "error_count": len(fingerprint_data.get("errors", [])),
            "workflow_status": fingerprint_data.get("status", "unknown"),
            "observation_start": fingerprint_data.get("observation_start"),
            "observation_end": fingerprint_data.get("observation_end"),
        }
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(registration_log, f, indent=2)

    logger.info(f"Registration log written to {output_file}")


def _write_failure_log(
    error: Exception,
    experiment_id: str,
    output_file: Path
) -> None:
    """
    Write failure information to registration log.

    Parameters
    ----------
    error : Exception
        The exception that occurred
    experiment_id : str
        Experiment identifier
    output_file : Path
        Output JSON log file path
    """
    log = {
        "timestamp": datetime.now().isoformat(),
        "experiment_id": experiment_id,
        "status": "failed",
        "error": str(error),
        "error_type": type(error).__name__
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(log, f, indent=2)

    logger.warning(f"Failure log written to {output_file}")


def _write_skipped_log(
    reason: str,
    experiment_id: str,
    output_file: Path
) -> None:
    """
    Write skip information to registration log.

    Parameters
    ----------
    reason : str
        Reason for skipping registration
    experiment_id : str
        Experiment identifier
    output_file : Path
        Output JSON log file path
    """
    log = {
        "timestamp": datetime.now().isoformat(),
        "experiment_id": experiment_id,
        "status": "skipped",
        "reason": reason
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(log, f, indent=2)

    logger.info(f"Skip log written to {output_file}")


def main() -> None:
    """
    Main function called by Snakemake.

    Loads fingerprint data, configures Tellus client, and uploads the fingerprint
    to the Tellus database. Handles errors according to configuration settings.

    Raises
    ------
    TellusConnectionError
        If fail_on_error is True and connection fails
    TellusAuthenticationError
        If fail_on_error is True and authentication fails
    TellusUploadError
        If fail_on_error is True and upload fails
    SystemExit
        If Tellus is disabled or critical error occurs
    """
    # Get Snakemake variables
    fingerprint_file = Path(snakemake.input.fingerprint)
    experiment_id = snakemake.params.experiment_id

    tellus_id_file = Path(snakemake.output.tellus_id)
    registration_log_file = Path(snakemake.output.registration_log)

    config = snakemake.config

    logger.info(f"Starting Tellus registration for experiment: {experiment_id}")
    logger.info(f"Fingerprint file: {fingerprint_file}")

    try:
        # Step 1: Load fingerprint YAML
        logger.info("Loading fingerprint data")
        with open(fingerprint_file) as f:
            fingerprint_data = yaml.safe_load(f)

        if not fingerprint_data:
            logger.error("Fingerprint file is empty or invalid")
            _write_failure_log(
                ValueError("Empty fingerprint file"),
                experiment_id,
                registration_log_file
            )
            sys.exit(1)

        # Step 2: Load Tellus configuration
        logger.info("Loading Tellus configuration")
        tellus_config = load_tellus_config(config)

        # Step 3: Check if Tellus integration is enabled
        if not tellus_config.get("enabled", False):
            logger.info("Tellus integration disabled, skipping registration")
            _write_skipped_log(
                "Tellus integration disabled in configuration",
                experiment_id,
                registration_log_file
            )

            # Write empty outputs for Snakemake dependency tracking
            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

            return

        # Step 4: Validate server URL is configured
        server_url = tellus_config.get("server_url")
        if not server_url:
            logger.warning("Tellus enabled but server_url not configured")
            _write_skipped_log(
                "No Tellus server URL configured",
                experiment_id,
                registration_log_file
            )

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

            return

        logger.info(f"Tellus server: {server_url}")

        # Step 5: Create Tellus API client
        logger.info("Creating Tellus API client")
        try:
            client = create_client_from_config(tellus_config)
        except Exception as e:
            logger.error(f"Failed to create Tellus client: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                raise

            # Write empty simulation ID to satisfy Snakemake outputs
            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

            return

        # Step 6: Upload fingerprint to Tellus
        logger.info("Uploading fingerprint to Tellus")

        compress = tellus_config.get("upload", {}).get(
            "compress_large_fingerprints", True
        )

        try:
            result = upload_fingerprint_to_tellus(
                client=client,
                expid=experiment_id,
                fingerprint_data=fingerprint_data,
                compress=compress
            )

            # Step 7: Write simulation ID to output file
            simulation_id = result["simulation_id"]

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write(simulation_id)

            logger.info(f"Simulation ID written to {tellus_id_file}")
            logger.info(f"Tellus simulation ID: {simulation_id}")

            # Step 8: Write registration log
            _write_success_log(
                result,
                experiment_id,
                fingerprint_data,
                registration_log_file
            )

            logger.info(f"Successfully registered fingerprint for {experiment_id}")
            logger.info(
                f"  Fingerprint size: {result.get('fingerprint_size', 0)} bytes"
            )
            logger.info(f"  Compressed: {result.get('compressed', False)}")
            logger.info(
                f"  Metrics uploaded: {result.get('metrics_uploaded', 0)}"
            )

        except TellusConnectionError as e:
            logger.error(f"Cannot connect to Tellus server: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                logger.error("fail_on_error is True, re-raising exception")
                raise

            logger.warning("fail_on_error is False, continuing workflow")

            # Write empty simulation ID to satisfy Snakemake outputs
            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

        except TellusAuthenticationError as e:
            logger.error(f"Tellus authentication failed: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                logger.error("fail_on_error is True, re-raising exception")
                raise

            logger.warning("fail_on_error is False, continuing workflow")

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

        except TellusUploadError as e:
            logger.error(f"Fingerprint upload failed: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                logger.error("fail_on_error is True, re-raising exception")
                raise

            logger.warning("fail_on_error is False, continuing workflow")

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

        except TellusTimeoutError as e:
            logger.error(f"Tellus request timeout: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                logger.error("fail_on_error is True, re-raising exception")
                raise

            logger.warning("fail_on_error is False, continuing workflow")

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

        except TellusClientError as e:
            logger.error(f"Tellus client error: {e}")
            _write_failure_log(e, experiment_id, registration_log_file)

            if tellus_config.get("error_handling", {}).get("fail_on_error", False):
                logger.error("fail_on_error is True, re-raising exception")
                raise

            logger.warning("fail_on_error is False, continuing workflow")

            tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
            with open(tellus_id_file, 'w') as f:
                f.write("")

    except Exception as e:
        logger.error(f"Unexpected error during Tellus registration: {e}")
        import traceback
        traceback.print_exc()

        _write_failure_log(e, experiment_id, registration_log_file)

        # Always write empty simulation ID to satisfy Snakemake outputs
        tellus_id_file.parent.mkdir(parents=True, exist_ok=True)
        with open(tellus_id_file, 'w') as f:
            f.write("")

        sys.exit(1)


if __name__ == "__main__":
    if 'snakemake' in globals():
        main()
    else:
        print("This script must be run via Snakemake")
        sys.exit(1)
