#!/usr/bin/env python3
"""
Snakemake script: Discover experiment and extract initial configuration.

This is called by the discover_experiment rule and creates a watcher instance
to perform initial discovery.
"""

import sys
import yaml
import json
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from workflow_watcher_interface import create_watcher, WorkflowWatcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main() -> None:
    """
    Main function called by Snakemake.

    Discovers experiment configuration and creates watcher instance.
    Saves discovered configuration, phases, and success flag.

    Raises
    ------
    Exception
        If discovery fails for the experiment
    """

    # Get Snakemake variables
    experiment_id = snakemake.params.experiment_id
    experiment_config = snakemake.params.experiment_config

    output_flag = Path(snakemake.output.flag)
    output_config = Path(snakemake.output.config)
    output_phases = Path(snakemake.output.phases)

    logger.info(f"Discovering experiment: {experiment_id}")
    logger.info(f"Workflow system: {experiment_config['workflow_system']}")
    logger.info(f"Experiment path: {experiment_config['path']}")

    try:
        # Create watcher instance for the specified workflow system
        watcher = create_watcher(
            workflow_system=experiment_config["workflow_system"],
            experiment_path=Path(experiment_config["path"]),
            **experiment_config  # Pass additional config as kwargs
        )

        # Perform discovery
        watcher.discover_experiment()

        # Extract discovered information
        discovered_config = {
            "experiment_id": experiment_id,
            "workflow_system": watcher.get_workflow_system_name(),
            "experiment_path": str(watcher.experiment_path),
            "workflow_config": watcher.fingerprint.workflow_config,
            "model_components": watcher.fingerprint.model_components,
            "code_version": watcher.fingerprint.code_version,
            "locations": [
                {
                    "location_name": loc.location_name,
                    "protocol": loc.protocol,
                    "base_path": str(loc.base_path),
                    "host": loc.host,
                    "metadata": loc.metadata,
                }
                for loc in watcher.fingerprint.locations
            ],
        }

        # Save discovered configuration
        output_config.parent.mkdir(parents=True, exist_ok=True)
        with open(output_config, 'w') as f:
            yaml.dump(discovered_config, f, default_flow_style=False, indent=2)

        # Save phase information
        phases_data = {
            "phases": [
                {
                    "phase_id": phase.phase_id,
                    "name": phase.name,
                    "status": phase.status.name,
                    "dependencies": phase.dependencies,
                    "log_files": [str(lf) for lf in phase.log_files],
                }
                for phase in watcher.fingerprint.phases
            ]
        }

        with open(output_phases, 'w') as f:
            yaml.dump(phases_data, f, default_flow_style=False, indent=2)

        # Create success flag
        output_flag.parent.mkdir(parents=True, exist_ok=True)
        with open(output_flag, 'w') as f:
            f.write(f"Discovered at: {watcher.fingerprint.observation_start.isoformat()}\n")
            f.write(f"Components: {', '.join(watcher.fingerprint.model_components)}\n")
            f.write(f"Phases: {len(watcher.fingerprint.phases)}\n")
            f.write(f"Locations: {len(watcher.fingerprint.locations)}\n")

        logger.info(f"Discovery complete for {experiment_id}")
        logger.info(f"  Components: {watcher.fingerprint.model_components}")
        logger.info(f"  Phases: {len(watcher.fingerprint.phases)}")
        logger.info(f"  Locations: {len(watcher.fingerprint.locations)}")

    except Exception as e:
        logger.error(f"Discovery failed for {experiment_id}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    if 'snakemake' in globals():
        main()
    else:
        print("This script must be run via Snakemake")
        sys.exit(1)
