#!/usr/bin/env python3
"""
Polling daemon that loops through registered simulations and triggers fingerprinting.

This runs as a cron job or systemd service on the HPC system.
It reads known_simulations.yaml and asks each simulation to fingerprint itself.
"""

import argparse
import logging
import subprocess
import sys
import time
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("tellus-polling-daemon")


class SimulationPoller:
    """Manages polling of individual simulations."""

    def __init__(self, config_path: Path):
        """
        Initialize poller with configuration.

        Args:
            config_path: Path to known_simulations.yaml
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.last_poll_times: Dict[str, float] = {}

        # Setup central repository
        self.central_repo = Path(self.config["daemon"]["central_repository"])
        self.central_repo.mkdir(parents=True, exist_ok=True)

        # Setup logging
        log_dir = Path(self.config["daemon"]["log_dir"])
        log_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from YAML file.

        Returns
        -------
        Dict[str, Any]
            Parsed configuration dictionary
        """
        with open(self.config_path) as f:
            return yaml.safe_load(f)

    def reload_config(self) -> None:
        """
        Reload configuration (for picking up new simulations).
        """
        logger.info("Reloading configuration")
        self.config = self._load_config()

    def get_active_simulations(self) -> List[Dict[str, Any]]:
        """
        Get list of active simulations to poll.

        Returns
        -------
        List[Dict[str, Any]]
            List of active simulation configurations
        """
        return [
            sim for sim in self.config["simulations"]
            if sim.get("active", True)
        ]

    def should_poll(self, simulation: Dict[str, Any]) -> bool:
        """
        Check if simulation should be polled now based on interval.

        Args:
            simulation: Simulation configuration dict

        Returns:
            True if enough time has passed since last poll
        """
        sim_name = simulation["name"]
        poll_interval = simulation.get("poll_interval", 300)

        last_poll = self.last_poll_times.get(sim_name, 0)
        time_since_poll = time.time() - last_poll

        return time_since_poll >= poll_interval

    def poll_simulation(self, simulation: Dict[str, Any]) -> bool:
        """
        Poll a single simulation by triggering its fingerprinting workflow.

        Args:
            simulation: Simulation configuration dict

        Returns:
            True if polling succeeded
        """
        sim_name = simulation["name"]
        fingerprinting_path = Path(simulation["fingerprinting_path"])

        if not fingerprinting_path.exists():
            logger.error(f"Fingerprinting path not found for {sim_name}: {fingerprinting_path}")
            return False

        logger.info(f"Polling simulation: {sim_name}")

        try:
            # Change to fingerprinting directory
            # Run snakemake poll_status rule
            cmd = [
                "snakemake",
                "--directory", str(fingerprinting_path),
                "--cores", "1",
                "poll_status_all"
            ]

            logger.debug(f"Running: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            if result.returncode == 0:
                logger.info(f"✓ Successfully polled {sim_name}")
                self.last_poll_times[sim_name] = time.time()

                # Optionally collect fingerprints to central repo
                if self.config["daemon"].get("collect_on_poll", False):
                    self._collect_fingerprints(simulation)

                return True
            else:
                logger.error(f"✗ Failed to poll {sim_name}")
                logger.error(f"STDOUT: {result.stdout}")
                logger.error(f"STDERR: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error(f"✗ Polling {sim_name} timed out")
            return False
        except Exception as e:
            logger.error(f"✗ Error polling {sim_name}: {e}")
            return False

    def _collect_fingerprints(self, simulation: Dict[str, Any]) -> None:
        """
        Copy fingerprints from simulation to central repository.

        Args:
            simulation: Simulation configuration dict
        """
        sim_name = simulation["name"]
        fingerprinting_path = Path(simulation["fingerprinting_path"])
        fingerprints_dir = fingerprinting_path / "fingerprints"

        if not fingerprints_dir.exists():
            logger.warning(f"No fingerprints directory for {sim_name}")
            return

        # Copy to central repo
        dest = self.central_repo / sim_name
        dest.mkdir(parents=True, exist_ok=True)

        try:
            # Use rsync for efficient copying
            cmd = [
                "rsync", "-a",
                f"{fingerprints_dir}/",
                f"{dest}/"
            ]

            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"  Collected fingerprints for {sim_name}")

        except subprocess.CalledProcessError as e:
            logger.error(f"  Failed to collect fingerprints for {sim_name}: {e}")

    def register_with_tellus(self, simulation: Dict[str, Any]) -> None:
        """
        Register simulation fingerprints with Tellus.

        Args:
            simulation: Simulation configuration dict
        """
        if not self.config["daemon"].get("tellus_auto_register", False):
            return

        sim_name = simulation["name"]
        fingerprinting_path = Path(simulation["fingerprinting_path"])

        try:
            # Trigger Tellus registration via snakemake
            cmd = [
                "snakemake",
                "--directory", str(fingerprinting_path),
                "--cores", "1",
                "register_with_tellus"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                logger.info(f"  Registered {sim_name} with Tellus")
            else:
                logger.warning(f"  Failed to register {sim_name} with Tellus")

        except Exception as e:
            logger.error(f"  Error registering {sim_name} with Tellus: {e}")

    def poll_once(self) -> Dict[str, int]:
        """
        Poll all active simulations once.

        Returns:
            Statistics about polling results
        """
        simulations = self.get_active_simulations()

        stats = {
            "total": len(simulations),
            "polled": 0,
            "skipped": 0,
            "succeeded": 0,
            "failed": 0
        }

        logger.info(f"Starting poll cycle: {stats['total']} active simulations")

        for sim in simulations:
            sim_name = sim["name"]

            # Check if we should poll based on interval
            if not self.should_poll(sim):
                logger.debug(f"Skipping {sim_name} (poll interval not reached)")
                stats["skipped"] += 1
                continue

            stats["polled"] += 1

            # Poll the simulation
            success = self.poll_simulation(sim)

            if success:
                stats["succeeded"] += 1

                # Optionally register with Tellus
                if self.config["daemon"].get("tellus_auto_register", False):
                    self.register_with_tellus(sim)
            else:
                stats["failed"] += 1

        logger.info(
            f"Poll cycle complete: {stats['succeeded']}/{stats['polled']} succeeded, "
            f"{stats['failed']} failed, {stats['skipped']} skipped"
        )

        return stats

    def poll_continuous(self, cycle_interval: int = 60) -> None:
        """
        Poll continuously in a loop.

        Args:
            cycle_interval: Seconds between poll cycles (default 60)
        """
        logger.info("Starting continuous polling mode")
        logger.info(f"Poll cycle interval: {cycle_interval} seconds")

        cycle_count = 0

        try:
            while True:
                cycle_count += 1
                logger.info(f"=== Poll Cycle #{cycle_count} ===")

                # Reload config periodically to pick up new simulations
                if cycle_count % 10 == 0:
                    self.reload_config()

                # Poll all simulations
                stats = self.poll_once()

                # Sleep until next cycle
                logger.info(f"Sleeping for {cycle_interval} seconds...")
                time.sleep(cycle_interval)

        except KeyboardInterrupt:
            logger.info("Received interrupt, shutting down gracefully")
        except Exception as e:
            logger.error(f"Unexpected error in polling loop: {e}")
            raise


def main() -> None:
    """
    Main entry point for the polling daemon.
    """
    parser = argparse.ArgumentParser(
        description="Tellus polling daemon for simulation fingerprinting"
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).parent / "known_simulations.yaml",
        help="Path to known_simulations.yaml"
    )

    parser.add_argument(
        "--mode",
        choices=["once", "continuous"],
        default="once",
        help="Polling mode: 'once' for single poll, 'continuous' for daemon"
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Cycle interval in seconds (for continuous mode)"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    # Configure logging
    if args.verbose:
        logger.setLevel(logging.DEBUG)

    # Create poller
    poller = SimulationPoller(args.config)

    # Run based on mode
    if args.mode == "once":
        logger.info("Running single poll cycle")
        stats = poller.poll_once()
        sys.exit(0 if stats["failed"] == 0 else 1)
    else:
        logger.info("Running in continuous daemon mode")
        poller.poll_continuous(cycle_interval=args.interval)


if __name__ == "__main__":
    main()
