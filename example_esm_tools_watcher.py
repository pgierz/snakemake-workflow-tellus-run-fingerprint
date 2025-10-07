"""
Example implementation of WorkflowWatcher for ESM-Tools.

This demonstrates how to implement the abstract interface for a specific
workflow system.
"""

import re
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
import logging

from workflow_watcher_interface import (
    WorkflowWatcher,
    WorkflowPhase,
    PhaseStatus,
    ObservedFile,
    FileClassification,
    LocationMapping,
)


logger = logging.getLogger(__name__)


class EsmToolsWatcher(WorkflowWatcher):
    """
    Workflow watcher for ESM-Tools experiments.

    ESM-Tools Structure:
        experiment_dir/
        ├── config/
        │   └── {experiment}_finished_config.yaml  # Complete merged config
        ├── scripts/
        │   └── {experiment}_compute.run           # SLURM submission scripts
        ├── work/
        │   └── {experiment}_compute_{date}/       # Work directories per chunk
        ├── run_{date1}-{date2}/
        │   ├── {experiment}_compute_{date}_{jobid}.log  # Job logs
        │   └── ...
        ├── outdata/
        │   ├── echam6/
        │   ├── fesom/
        │   └── ...
        ├── restart/
        │   ├── echam6/
        │   ├── fesom/
        │   └── ...
        └── input/
    """

    def __init__(self, experiment_path: Path, **kwargs: Any) -> None:
        """
        Initialize ESM-Tools watcher.

        Parameters
        ----------
        experiment_path : Path
            Path to the ESM-Tools experiment directory
        **kwargs : Any
            Additional configuration options
        """
        super().__init__(experiment_path, **kwargs)
        self._config_file: Optional[Path] = None
        self._last_file_scan: Dict[str, float] = {}  # path -> mtime
        self._known_components: Set[str] = set()

    # ========================================================================
    # Required Abstract Method Implementations
    # ========================================================================

    def get_workflow_system_name(self) -> str:
        """
        Return the workflow system name.

        Returns
        -------
        str
            The string 'esm-tools'
        """
        return "esm-tools"

    def validate_experiment_path(self) -> bool:
        """
        Check for ESM-Tools experiment structure.

        Valid if we find:
        - config/ directory
        - At least one runscript in scripts/ or a finished_config.yaml

        Returns
        -------
        bool
            True if valid ESM-Tools experiment structure found
        """
        config_dir = self.experiment_path / "config"
        scripts_dir = self.experiment_path / "scripts"

        if not config_dir.exists():
            logger.warning(f"No config/ directory found in {self.experiment_path}")
            return False

        # Look for finished_config.yaml
        finished_configs = list(config_dir.glob("*_finished_config.yaml"))
        if finished_configs:
            self._config_file = finished_configs[0]
            return True

        # Alternative: look for runscripts
        if scripts_dir.exists():
            runscripts = list(scripts_dir.glob("*.run"))
            if runscripts:
                logger.info(f"Found runscript but no finished_config yet")
                return True

        return False

    def parse_workflow_config(self) -> Dict[str, Any]:
        """
        Parse ESM-Tools configuration.

        Priority:
        1. {experiment}_finished_config.yaml (complete merged config)
        2. Fall back to individual config files

        Returns
        -------
        Dict[str, Any]
            Parsed configuration dictionary
        """
        config = {}

        # Try finished_config first
        if self._config_file and self._config_file.exists():
            logger.info(f"Parsing finished config: {self._config_file}")
            with open(self._config_file) as f:
                config = yaml.safe_load(f)
        else:
            # Look for any config files
            config_dir = self.experiment_path / "config"
            config_files = list(config_dir.glob("*.yaml")) + list(config_dir.glob("*.yml"))

            for cf in config_files:
                logger.info(f"Parsing config file: {cf}")
                with open(cf) as f:
                    partial_config = yaml.safe_load(f)
                    # Merge configs (simple merge, ESM-Tools does more sophisticated merging)
                    config.update(partial_config or {})

        return config

    def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
        """
        Identify ESM-Tools workflow phases.

        ESM-Tools typically has these phases:
        1. prepare - Copy input files, create namelist
        2. compute - Run the model
        3. post_process - Process outputs (optional)
        4. couple - Handle coupling files (if coupled model)
        5. tidy - Move files, create restart structure

        Parameters
        ----------
        config : Dict[str, Any]
            Parsed workflow configuration

        Returns
        -------
        List[WorkflowPhase]
            List of workflow phases
        """
        phases = []

        # Standard ESM-Tools phases
        phase_definitions = [
            ("prepare", "Preparation", []),
            ("compute", "Model Computation", ["prepare"]),
            ("couple", "Coupling File Handling", ["compute"]),
            ("tidy", "Cleanup and Reorganization", ["compute", "couple"]),
        ]

        # Add post-processing if configured
        if config.get("post_processing", {}).get("enable", False):
            phase_definitions.append(
                ("post_process", "Post-Processing", ["compute"])
            )

        for phase_id, name, deps in phase_definitions:
            phases.append(WorkflowPhase(
                phase_id=phase_id,
                name=name,
                status=PhaseStatus.PENDING,
                dependencies=deps,
            ))

        return phases

    def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
        """
        Identify storage locations from ESM-Tools config.

        ESM-Tools uses:
        - base_dir: Local experiment directory
        - pool_dir: Shared input/forcing data
        - archive_dir: Long-term storage (if configured)

        Parameters
        ----------
        config : Dict[str, Any]
            Parsed workflow configuration

        Returns
        -------
        List[LocationMapping]
            List of storage locations
        """
        locations = []

        # Main experiment directory (local)
        locations.append(LocationMapping(
            location_name="experiment_local",
            protocol="file",
            base_path=self.experiment_path,
            metadata={"type": "experiment_root"}
        ))

        # Pool directory (shared inputs)
        if "pool_dir" in config.get("general", {}):
            pool_dir = Path(config["general"]["pool_dir"])
            locations.append(LocationMapping(
                location_name="pool_directory",
                protocol="file",
                base_path=pool_dir,
                metadata={"type": "input_pool"}
            ))

        # Archive location (if configured)
        archive_config = config.get("archiving", {})
        if archive_config.get("enable", False):
            archive_path = Path(archive_config.get("archive_dir", "/archive"))
            locations.append(LocationMapping(
                location_name="archive",
                protocol=archive_config.get("protocol", "file"),
                base_path=archive_path,
                host=archive_config.get("host"),
                metadata={"type": "archive"}
            ))

        return locations

    def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
        """
        Check phase status by examining log files and filesystem markers.

        ESM-Tools creates marker files and logs in run_* directories.

        Parameters
        ----------
        phase : WorkflowPhase
            The workflow phase to check

        Returns
        -------
        PhaseStatus
            Current status of the phase
        """
        # Look for run directories matching date pattern
        run_dirs = list(self.experiment_path.glob("run_*"))

        if not run_dirs:
            return PhaseStatus.PENDING

        # Check the most recent run directory
        latest_run = max(run_dirs, key=lambda p: p.stat().st_mtime)

        # Check for phase-specific markers or log patterns
        if phase.phase_id == "compute":
            # Look for compute job logs
            compute_logs = list(latest_run.glob("*_compute_*.log"))
            if compute_logs:
                latest_log = max(compute_logs, key=lambda p: p.stat().st_mtime)

                # Check log content for completion/failure
                status = self._check_log_for_completion(latest_log)
                if status:
                    # Update phase log files
                    if latest_log not in phase.log_files:
                        phase.log_files.append(latest_log)
                    return status

                return PhaseStatus.RUNNING

        elif phase.phase_id == "tidy":
            # Check if restart structure exists
            restart_dir = self.experiment_path / "restart"
            if restart_dir.exists() and list(restart_dir.iterdir()):
                return PhaseStatus.COMPLETED

        # Default: check dependencies
        if all(self._get_phase_by_id(dep).status == PhaseStatus.COMPLETED
               for dep in phase.dependencies):
            return PhaseStatus.PENDING
        else:
            return PhaseStatus.PENDING

    def scan_for_new_files(self) -> List[ObservedFile]:
        """
        Scan for new files in output directories.

        ESM-Tools stores outputs in:
        - outdata/{component}/
        - restart/{component}/

        Returns
        -------
        List[ObservedFile]
            List of newly observed files
        """
        new_files = []

        # Scan outdata directories
        outdata_dir = self.experiment_path / "outdata"
        if outdata_dir.exists():
            for component_dir in outdata_dir.iterdir():
                if component_dir.is_dir():
                    component = component_dir.name
                    self._known_components.add(component)

                    for file_path in component_dir.rglob("*"):
                        if file_path.is_file():
                            mtime = file_path.stat().st_mtime

                            # Check if this is a new or modified file
                            if str(file_path) not in self._last_file_scan or \
                               self._last_file_scan[str(file_path)] < mtime:

                                observed = self._create_observed_file(
                                    file_path,
                                    component,
                                    FileClassification.OUTPUT
                                )
                                new_files.append(observed)
                                self._last_file_scan[str(file_path)] = mtime

        # Scan restart directories
        restart_dir = self.experiment_path / "restart"
        if restart_dir.exists():
            for component_dir in restart_dir.iterdir():
                if component_dir.is_dir():
                    component = component_dir.name
                    self._known_components.add(component)

                    for file_path in component_dir.rglob("*"):
                        if file_path.is_file():
                            mtime = file_path.stat().st_mtime

                            if str(file_path) not in self._last_file_scan or \
                               self._last_file_scan[str(file_path)] < mtime:

                                observed = self._create_observed_file(
                                    file_path,
                                    component,
                                    FileClassification.RESTART
                                )
                                new_files.append(observed)
                                self._last_file_scan[str(file_path)] = mtime

        return new_files

    def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
        """
        Classify file based on location and extension.

        Parameters
        ----------
        file_path : Path
            Path to the file to classify
        config : Dict[str, Any]
            Workflow configuration

        Returns
        -------
        FileClassification
            Classification of the file
        """
        path_str = str(file_path)

        if "/outdata/" in path_str:
            return FileClassification.OUTPUT
        elif "/restart/" in path_str:
            return FileClassification.RESTART
        elif "/input/" in path_str or "/forcing/" in path_str:
            return FileClassification.INPUT
        elif "/scripts/" in path_str or "/config/" in path_str:
            return FileClassification.CONFIG
        elif file_path.suffix in [".log", ".err", ".out"]:
            return FileClassification.LOG
        elif "/work/" in path_str or "/tmp/" in path_str:
            return FileClassification.TEMPORARY
        else:
            return FileClassification.UNKNOWN

    def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Extract temporal information from ESM-Tools filenames.

        Common patterns:
        - ECHAM: {exp}_echam6_{YYYYMM}.nc
        - FESOM: {exp}_fesom_{YYYYMMDD}.nc
        - MPIOM: {exp}_mpiom_{YYYYMMDD}_{YYYYMMDD}.nc (range)

        Parameters
        ----------
        file_path : Path
            Path to the file

        Returns
        -------
        Optional[Dict[str, Any]]
            Dictionary with temporal information or None if no temporal info found
        """
        filename = file_path.name

        # MPIOM range pattern: YYYYMMDD_YYYYMMDD
        mpiom_range = re.search(r'(\d{8})_(\d{8})', filename)
        if mpiom_range:
            start_date = mpiom_range.group(1)
            end_date = mpiom_range.group(2)
            return {
                "format": "date_range",
                "start_date": f"{start_date[:4]}-{start_date[4:6]}-{start_date[6:8]}",
                "end_date": f"{end_date[:4]}-{end_date[4:6]}-{end_date[6:8]}",
                "start_year": int(start_date[:4]),
                "end_year": int(end_date[:4]),
            }

        # ECHAM monthly pattern: YYYYMM
        echam_month = re.search(r'_(\d{6})\.', filename)
        if echam_month:
            date_str = echam_month.group(1)
            year = int(date_str[:4])
            month = int(date_str[4:6])
            return {
                "format": "monthly",
                "year": year,
                "month": month,
                "date": f"{year:04d}-{month:02d}",
            }

        # Standard daily pattern: YYYYMMDD
        daily = re.search(r'_(\d{8})\.', filename)
        if daily:
            date_str = daily.group(1)
            year = int(date_str[:4])
            month = int(date_str[4:6])
            day = int(date_str[6:8])
            return {
                "format": "daily",
                "year": year,
                "month": month,
                "day": day,
                "date": f"{year:04d}-{month:02d}-{day:02d}",
            }

        return None

    # ========================================================================
    # Optional Hook Implementations
    # ========================================================================

    def extract_model_components(self, config: Dict[str, Any]) -> List[str]:
        """
        Extract model components from ESM-Tools config.

        Parameters
        ----------
        config : Dict[str, Any]
            Workflow configuration

        Returns
        -------
        List[str]
            List of model component names
        """
        components = []

        # ESM-Tools stores components in config structure
        if "components" in config:
            components.extend(config["components"].keys())
        elif "models" in config:
            components.extend(config["models"].keys())

        # Also check filesystem
        components.extend(self._known_components)

        return sorted(set(components))

    def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
        """
        Extract ESM-Tools and model versions.

        Parameters
        ----------
        config : Dict[str, Any]
            Workflow configuration

        Returns
        -------
        Optional[str]
            Version string or None
        """
        versions = []

        # ESM-Tools version
        if "esm_tools_version" in config.get("general", {}):
            versions.append(f"esm-tools={config['general']['esm_tools_version']}")

        # Model versions
        for component, comp_config in config.get("components", {}).items():
            if "version" in comp_config:
                versions.append(f"{component}={comp_config['version']}")

        return ", ".join(versions) if versions else None

    def extract_temporal_bounds(self) -> Dict[str, Optional[str]]:
        """
        Extract simulation time bounds from observed files.

        Returns
        -------
        Dict[str, Optional[str]]
            Dictionary with 'start' and 'end' date strings
        """
        start_dates = []
        end_dates = []

        for obs_file in self.fingerprint.observed_files:
            if obs_file.temporal_info:
                if "start_date" in obs_file.temporal_info:
                    start_dates.append(obs_file.temporal_info["start_date"])
                if "end_date" in obs_file.temporal_info:
                    end_dates.append(obs_file.temporal_info["end_date"])
                elif "date" in obs_file.temporal_info:
                    # Single date files
                    start_dates.append(obs_file.temporal_info["date"])
                    end_dates.append(obs_file.temporal_info["date"])

        return {
            "start": min(start_dates) if start_dates else None,
            "end": max(end_dates) if end_dates else None,
        }

    # ========================================================================
    # Helper Methods
    # ========================================================================

    def _create_observed_file(
        self,
        file_path: Path,
        component: str,
        classification: FileClassification
    ) -> ObservedFile:
        """
        Create ObservedFile with metadata extraction.

        Parameters
        ----------
        file_path : Path
            Path to the file
        component : str
            Component name
        classification : FileClassification
            File classification

        Returns
        -------
        ObservedFile
            ObservedFile instance with extracted metadata
        """
        return ObservedFile(
            path=file_path,
            classification=classification,
            component=component,
            size_bytes=file_path.stat().st_size if file_path.exists() else None,
            temporal_info=self.extract_temporal_info(file_path),
            location_name="experiment_local",
        )

    def _check_log_for_completion(self, log_file: Path) -> Optional[PhaseStatus]:
        """
        Parse log file to determine if job completed or failed.

        ESM-Tools logs contain patterns like:
        - "Experiment over" -> COMPLETED
        - "ERROR" / "CRASHED" -> FAILED

        Parameters
        ----------
        log_file : Path
            Path to the log file

        Returns
        -------
        Optional[PhaseStatus]
            Phase status or None if cannot be determined
        """
        try:
            # Read last 100 lines efficiently
            with open(log_file, 'rb') as f:
                # Seek to near end
                f.seek(0, 2)  # End of file
                file_size = f.tell()
                f.seek(max(0, file_size - 10000), 0)  # Last ~10KB

                content = f.read().decode('utf-8', errors='ignore')

                if "Experiment over" in content or "Successfully completed" in content:
                    return PhaseStatus.COMPLETED
                elif "ERROR" in content or "CRASHED" in content or "FAILED" in content:
                    return PhaseStatus.FAILED
                else:
                    return PhaseStatus.RUNNING

        except Exception as e:
            logger.warning(f"Failed to parse log {log_file}: {e}")
            return None

    def _get_phase_by_id(self, phase_id: str) -> Optional[WorkflowPhase]:
        """
        Get phase by ID.

        Parameters
        ----------
        phase_id : str
            Phase identifier

        Returns
        -------
        Optional[WorkflowPhase]
            WorkflowPhase instance or None if not found
        """
        for phase in self.fingerprint.phases:
            if phase.phase_id == phase_id:
                return phase
        return None
