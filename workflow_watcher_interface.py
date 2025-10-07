"""
Generic interface for non-invasive workflow run fingerprinting.

This module defines abstract base classes and data structures for creating
workflow watchers that observe existing workflow systems (esm-tools, autosubmit, etc.)
and extract metadata for Tellus integration.

Architecture:
    - Template Method Pattern: Base class defines the observation algorithm
    - Strategy Pattern: Concrete implementations provide system-specific logic
    - Observer Pattern: Monitor logs and filesystem changes non-invasively
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Optional, Set, Any, Iterator
import logging


logger = logging.getLogger(__name__)


# ============================================================================
# Data Structures for Fingerprints
# ============================================================================


class PhaseStatus(Enum):
    """Status of a workflow phase."""
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    SKIPPED = auto()


class FileClassification(Enum):
    """Semantic classification of files (maps to Tellus FileContentType)."""
    INPUT = auto()
    OUTPUT = auto()
    RESTART = auto()
    CONFIG = auto()
    LOG = auto()
    FORCING = auto()
    ANALYSIS = auto()
    TEMPORARY = auto()
    UNKNOWN = auto()


@dataclass
class WorkflowPhase:
    """
    Represents a single phase of workflow execution.

    Examples: prepare, compute, post-process, archive, cleanup
    """
    phase_id: str
    name: str
    status: PhaseStatus = PhaseStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    dependencies: List[str] = field(default_factory=list)
    log_files: List[Path] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ObservedFile:
    """
    Represents a file observed during workflow execution.

    Maps to Tellus SimulationFile entity.
    """
    path: Path
    classification: FileClassification
    component: Optional[str] = None  # e.g., "echam6", "fesom", "mpiom"
    size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    temporal_info: Optional[Dict[str, Any]] = None  # year, month, date range
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_by_phase: Optional[str] = None
    location_name: Optional[str] = None  # Maps to Tellus LocationEntity
    detected_errors: List[Dict[str, Any]] = field(default_factory=list)  # Error fingerprints
    error_scanned: bool = False  # Whether file has been scanned for errors


@dataclass
class LocationMapping:
    """
    Maps workflow paths to Tellus LocationEntity references.
    """
    location_name: str
    protocol: str  # file, sftp, ssh, s3, etc.
    base_path: Path
    host: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RunFingerprint:
    """
    Complete fingerprint of a workflow run.

    This is the output format that gets ingested by Tellus.
    """
    # Identity
    run_id: str
    workflow_system: str  # "esm-tools", "autosubmit", etc.
    experiment_id: str

    # Temporal
    observation_start: datetime
    observation_end: Optional[datetime] = None
    simulation_start_date: Optional[str] = None  # ISO format or CF convention
    simulation_end_date: Optional[str] = None

    # Structure
    phases: List[WorkflowPhase] = field(default_factory=list)
    observed_files: List[ObservedFile] = field(default_factory=list)
    locations: List[LocationMapping] = field(default_factory=list)

    # Provenance
    workflow_config: Dict[str, Any] = field(default_factory=dict)
    model_components: List[str] = field(default_factory=list)
    code_version: Optional[str] = None

    # Tellus Integration
    simulation_entity_id: Optional[str] = None
    workflow_entity_id: Optional[str] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize to dictionary for JSON/YAML export.

        Returns
        -------
        Dict[str, Any]
            Dictionary representation of the RunFingerprint
        """
        return {
            "run_id": self.run_id,
            "workflow_system": self.workflow_system,
            "experiment_id": self.experiment_id,
            "observation_start": self.observation_start.isoformat(),
            "observation_end": self.observation_end.isoformat() if self.observation_end else None,
            "simulation_start_date": self.simulation_start_date,
            "simulation_end_date": self.simulation_end_date,
            "phases": [
                {
                    "phase_id": p.phase_id,
                    "name": p.name,
                    "status": p.status.name,
                    "start_time": p.start_time.isoformat() if p.start_time else None,
                    "end_time": p.end_time.isoformat() if p.end_time else None,
                    "dependencies": p.dependencies,
                    "log_files": [str(lf) for lf in p.log_files],
                    "metadata": p.metadata,
                }
                for p in self.phases
            ],
            "observed_files": [
                {
                    "path": str(f.path),
                    "classification": f.classification.name,
                    "component": f.component,
                    "size_bytes": f.size_bytes,
                    "checksum": f.checksum,
                    "temporal_info": f.temporal_info,
                    "metadata": f.metadata,
                    "created_by_phase": f.created_by_phase,
                    "location_name": f.location_name,
                    "detected_errors": f.detected_errors,
                    "error_scanned": f.error_scanned,
                }
                for f in self.observed_files
            ],
            "locations": [
                {
                    "location_name": loc.location_name,
                    "protocol": loc.protocol,
                    "base_path": str(loc.base_path),
                    "host": loc.host,
                    "metadata": loc.metadata,
                }
                for loc in self.locations
            ],
            "workflow_config": self.workflow_config,
            "model_components": self.model_components,
            "code_version": self.code_version,
            "simulation_entity_id": self.simulation_entity_id,
            "workflow_entity_id": self.workflow_entity_id,
            "metadata": self.metadata,
            "errors": self.errors,
            "warnings": self.warnings,
        }


# ============================================================================
# Abstract Base Class for Workflow Watchers
# ============================================================================


class WorkflowWatcher(ABC):
    """
    Abstract base class for workflow observation and fingerprinting.

    Implements the Template Method pattern:
    - Base class defines the overall observation workflow
    - Subclasses implement system-specific discovery and monitoring

    Lifecycle:
        1. discover_experiment() - Find and parse workflow configuration
        2. identify_phases() - Understand the workflow structure
        3. start_monitoring() - Begin observation (non-blocking)
        4. poll_status() - Periodic checks (called by external scheduler)
        5. extract_fingerprint() - Generate final metadata
        6. stop_monitoring() - Cleanup

    Usage:
        watcher = EsmToolsWatcher(experiment_path="/path/to/exp")
        watcher.discover_experiment()
        watcher.start_monitoring()

        # Later, from external scheduler/cron
        watcher.poll_status()

        # When complete
        fingerprint = watcher.extract_fingerprint()
        watcher.stop_monitoring()
    """

    def __init__(self, experiment_path: Path, **kwargs: Any) -> None:
        """
        Initialize the workflow watcher.

        Parameters
        ----------
        experiment_path : Path
            Root directory of the experiment/workflow
        **kwargs : Any
            System-specific configuration options
        """
        self.experiment_path = Path(experiment_path)
        self.config = kwargs
        self.fingerprint = RunFingerprint(
            run_id=self._generate_run_id(),
            workflow_system=self.get_workflow_system_name(),
            experiment_id=self._extract_experiment_id(),
            observation_start=datetime.now(),
        )
        self._monitoring_active = False
        self._discovered = False

    # ========================================================================
    # Template Methods (Define the Algorithm)
    # ========================================================================

    def discover_experiment(self) -> None:
        """
        Template method: Discover and parse experiment configuration.

        This orchestrates the discovery process using system-specific hooks.

        Raises
        ------
        ValueError
            If experiment path is invalid
        """
        logger.info(f"Discovering experiment at {self.experiment_path}")

        if not self.validate_experiment_path():
            raise ValueError(f"Invalid experiment path: {self.experiment_path}")

        # System-specific discovery
        config = self.parse_workflow_config()
        self.fingerprint.workflow_config = config

        # Extract metadata
        self.fingerprint.model_components = self.extract_model_components(config)
        self.fingerprint.code_version = self.extract_code_version(config)

        # Identify locations
        locations = self.identify_storage_locations(config)
        self.fingerprint.locations = locations

        # Identify phases
        phases = self.identify_phases(config)
        self.fingerprint.phases = phases

        self._discovered = True
        logger.info(f"Discovered experiment '{self.fingerprint.experiment_id}' "
                   f"with {len(phases)} phases")

    def start_monitoring(self) -> None:
        """
        Template method: Start non-invasive monitoring.

        This sets up log watchers, filesystem observers, etc.

        Raises
        ------
        RuntimeError
            If discover_experiment() has not been called first
        """
        if not self._discovered:
            raise RuntimeError("Must call discover_experiment() before monitoring")

        logger.info("Starting workflow monitoring")

        # System-specific setup
        self.setup_log_monitoring()
        self.setup_filesystem_monitoring()

        self._monitoring_active = True
        logger.info("Monitoring active")

    def poll_status(self) -> Dict[str, Any]:
        """
        Template method: Poll current status (called periodically).

        Returns
        -------
        Dict[str, Any]
            Status summary with phase progress and file counts

        Raises
        ------
        RuntimeError
            If monitoring is not active
        """
        if not self._monitoring_active:
            raise RuntimeError("Monitoring not active")

        # Update phase statuses
        for phase in self.fingerprint.phases:
            if phase.status in [PhaseStatus.PENDING, PhaseStatus.RUNNING]:
                new_status = self.check_phase_status(phase)
                if new_status != phase.status:
                    self._update_phase_status(phase, new_status)

        # Scan for new files
        new_files = self.scan_for_new_files()
        for file_info in new_files:
            self._add_observed_file(file_info)

        # Check logs
        log_updates = self.parse_log_updates()
        self._process_log_updates(log_updates)

        return self._get_status_summary()

    def extract_fingerprint(self) -> RunFingerprint:
        """
        Template method: Extract final fingerprint.

        Returns:
            Complete RunFingerprint ready for Tellus ingestion
        """
        logger.info("Extracting final fingerprint")

        # Finalize observation period
        self.fingerprint.observation_end = datetime.now()

        # Extract temporal bounds from observed files
        temporal_bounds = self.extract_temporal_bounds()
        self.fingerprint.simulation_start_date = temporal_bounds.get("start")
        self.fingerprint.simulation_end_date = temporal_bounds.get("end")

        # Final file scan
        self.poll_status()

        # Validate and enrich
        self.validate_fingerprint()
        self.enrich_fingerprint()

        logger.info(f"Fingerprint extracted: {len(self.fingerprint.observed_files)} files, "
                   f"{len(self.fingerprint.phases)} phases")

        return self.fingerprint

    def stop_monitoring(self) -> None:
        """
        Template method: Stop monitoring and cleanup.
        """
        logger.info("Stopping workflow monitoring")

        self.cleanup_log_monitoring()
        self.cleanup_filesystem_monitoring()

        self._monitoring_active = False
        logger.info("Monitoring stopped")

    # ========================================================================
    # Abstract Methods (Must be Implemented by Subclasses)
    # ========================================================================

    @abstractmethod
    def get_workflow_system_name(self) -> str:
        """
        Return the name of the workflow system.

        Examples: "esm-tools", "autosubmit", "snakemake"
        """
        pass

    @abstractmethod
    def validate_experiment_path(self) -> bool:
        """
        Validate that the experiment path contains a valid workflow.

        Returns:
            True if path contains expected structure/files
        """
        pass

    @abstractmethod
    def parse_workflow_config(self) -> Dict[str, Any]:
        """
        Parse workflow configuration files.

        Returns:
            Dictionary with parsed configuration
        """
        pass

    @abstractmethod
    def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
        """
        Identify workflow phases from configuration.

        Args:
            config: Parsed workflow configuration

        Returns:
            List of WorkflowPhase objects
        """
        pass

    @abstractmethod
    def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
        """
        Identify storage locations referenced by the workflow.

        Args:
            config: Parsed workflow configuration

        Returns:
            List of LocationMapping objects
        """
        pass

    @abstractmethod
    def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
        """
        Check current status of a workflow phase.

        Args:
            phase: The phase to check

        Returns:
            Current PhaseStatus
        """
        pass

    @abstractmethod
    def scan_for_new_files(self) -> List[ObservedFile]:
        """
        Scan filesystem for newly created files.

        Returns:
            List of ObservedFile objects for new files since last scan
        """
        pass

    @abstractmethod
    def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
        """
        Classify a file based on path/name patterns.

        Args:
            file_path: Path to the file
            config: Workflow configuration for pattern matching

        Returns:
            FileClassification enum value
        """
        pass

    @abstractmethod
    def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Extract temporal information from filename.

        Args:
            file_path: Path to the file

        Returns:
            Dictionary with temporal metadata (year, month, date_range, etc.)
            or None if no temporal info found
        """
        pass

    # ========================================================================
    # Hook Methods (Optional Overrides)
    # ========================================================================

    def setup_log_monitoring(self) -> None:
        """
        Hook: Set up log file monitoring (e.g., named pipes, tail -f).

        Default: No-op. Override to implement log watching.
        """
        pass

    def cleanup_log_monitoring(self) -> None:
        """Hook: Clean up log monitoring resources."""
        pass

    def setup_filesystem_monitoring(self) -> None:
        """
        Hook: Set up filesystem monitoring (e.g., inotify, watchdog).

        Default: No-op. Override for event-driven file detection.
        """
        pass

    def cleanup_filesystem_monitoring(self) -> None:
        """Hook: Clean up filesystem monitoring resources."""
        pass

    def parse_log_updates(self) -> List[Dict[str, Any]]:
        """
        Hook: Parse new log entries since last poll.

        Returns:
            List of log event dictionaries
        """
        return []

    def extract_model_components(self, config: Dict[str, Any]) -> List[str]:
        """
        Hook: Extract model component names from config.

        Returns:
            List of component names (e.g., ["echam6", "fesom", "jsbach"])
        """
        return []

    def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
        """
        Hook: Extract code version/commit information.

        Returns:
            Version string or None
        """
        return None

    def extract_temporal_bounds(self) -> Dict[str, Optional[str]]:
        """
        Hook: Extract simulation time bounds from observed files.

        Returns:
            Dictionary with "start" and "end" ISO date strings
        """
        return {"start": None, "end": None}

    def validate_fingerprint(self) -> None:
        """
        Hook: Validate fingerprint completeness and consistency.

        Add validation errors/warnings to fingerprint.errors/warnings.
        """
        pass

    def enrich_fingerprint(self) -> None:
        """
        Hook: Add additional metadata or computed fields.

        Example: Calculate total data volume, file counts by type, etc.
        """
        pass

    # ========================================================================
    # Helper Methods (Available to Subclasses)
    # ========================================================================

    def _generate_run_id(self) -> str:
        """
        Generate unique run ID.

        Returns
        -------
        str
            Unique run identifier
        """
        import uuid
        return f"{self.experiment_path.name}_{uuid.uuid4().hex[:8]}"

    def _extract_experiment_id(self) -> str:
        """
        Extract experiment ID from path (can be overridden).

        Returns
        -------
        str
            Experiment identifier
        """
        return self.experiment_path.name

    def _update_phase_status(self, phase: WorkflowPhase, new_status: PhaseStatus) -> None:
        """
        Update phase status with timestamp logging.

        Parameters
        ----------
        phase : WorkflowPhase
            The phase to update
        new_status : PhaseStatus
            New status for the phase
        """
        old_status = phase.status
        phase.status = new_status

        if new_status == PhaseStatus.RUNNING and not phase.start_time:
            phase.start_time = datetime.now()
        elif new_status in [PhaseStatus.COMPLETED, PhaseStatus.FAILED]:
            phase.end_time = datetime.now()

        logger.info(f"Phase '{phase.name}' transitioned: {old_status.name} -> {new_status.name}")

    def _add_observed_file(self, file_info: ObservedFile) -> None:
        """
        Add file to observation list (deduplication).

        Parameters
        ----------
        file_info : ObservedFile
            File information to add
        """
        # Check if already observed
        for existing in self.fingerprint.observed_files:
            if existing.path == file_info.path:
                return

        self.fingerprint.observed_files.append(file_info)
        logger.debug(f"Observed new file: {file_info.path}")

    def _process_log_updates(self, log_updates: List[Dict[str, Any]]) -> None:
        """
        Process log updates and update fingerprint metadata.

        Parameters
        ----------
        log_updates : List[Dict[str, Any]]
            List of log update dictionaries
        """
        for update in log_updates:
            # Extract relevant information
            if "error" in update:
                self.fingerprint.errors.append(update["error"])
            if "warning" in update:
                self.fingerprint.warnings.append(update["warning"])

    def _get_status_summary(self) -> Dict[str, Any]:
        """
        Get current monitoring status summary.

        Returns
        -------
        Dict[str, Any]
            Status summary with phase counts, file counts, and error counts
        """
        phase_status_counts = {}
        for status in PhaseStatus:
            count = sum(1 for p in self.fingerprint.phases if p.status == status)
            phase_status_counts[status.name] = count

        file_classification_counts = {}
        for classification in FileClassification:
            count = sum(1 for f in self.fingerprint.observed_files
                       if f.classification == classification)
            file_classification_counts[classification.name] = count

        return {
            "experiment_id": self.fingerprint.experiment_id,
            "monitoring_duration": (datetime.now() - self.fingerprint.observation_start).total_seconds(),
            "phase_status": phase_status_counts,
            "file_counts": file_classification_counts,
            "total_files": len(self.fingerprint.observed_files),
            "errors": len(self.fingerprint.errors),
            "warnings": len(self.fingerprint.warnings),
        }

    # ========================================================================
    # Error Scanning Methods
    # ========================================================================

    def scan_file_for_errors(
        self,
        file_path: Path,
        component: Optional[str] = None,
        phase: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Scan a single file for errors using error fingerprinting system.

        Args:
            file_path: Path to file to scan
            component: Optional component name (e.g., "echam6", "fesom")
            phase: Optional workflow phase name

        Returns:
            List of detected error dictionaries
        """
        # Import here to avoid circular dependency
        from error_fingerprints import scan_for_errors

        try:
            errors = scan_for_errors(file_path, component, phase)
            return [error.to_dict() for error in errors]
        except Exception as e:
            logger.error(f"Error scanning file {file_path}: {e}")
            return []

    def scan_observed_file_for_errors(self, observed_file: ObservedFile) -> None:
        """
        Scan an ObservedFile for errors and update its detected_errors field.

        Parameters
        ----------
        observed_file : ObservedFile
            ObservedFile instance to scan
        """
        if observed_file.error_scanned:
            logger.debug(f"File already scanned: {observed_file.path}")
            return

        # Resolve full path
        full_path = self.experiment_path / observed_file.path

        if not full_path.exists():
            logger.warning(f"File not found for error scanning: {full_path}")
            observed_file.error_scanned = True
            return

        # Only scan certain file types
        if observed_file.classification not in {
            FileClassification.LOG,
            FileClassification.OUTPUT,
        }:
            logger.debug(f"Skipping error scan for {observed_file.classification.name}: {observed_file.path}")
            observed_file.error_scanned = True
            return

        # Perform scan
        errors = self.scan_file_for_errors(
            full_path,
            component=observed_file.component,
            phase=observed_file.created_by_phase
        )

        observed_file.detected_errors = errors
        observed_file.error_scanned = True

        # Add critical errors to fingerprint error list
        for error in errors:
            if error.get("severity") in {"CRITICAL", "FATAL", "ERROR"}:
                error_msg = f"{error['category']} in {observed_file.path}: {error['error_message']}"
                if error_msg not in self.fingerprint.errors:
                    self.fingerprint.errors.append(error_msg)

        if errors:
            logger.info(f"Found {len(errors)} errors in {observed_file.path}")

    def scan_all_files_for_errors(self, force_rescan: bool = False) -> Dict[str, Any]:
        """
        Scan all observed files for errors.

        Parameters
        ----------
        force_rescan : bool, optional
            If True, rescan files that were already scanned, default is False

        Returns
        -------
        Dict[str, Any]
            Summary dictionary with error counts
        """
        logger.info("Scanning all observed files for errors")

        total_files = len(self.fingerprint.observed_files)
        files_scanned = 0
        files_with_errors = 0
        total_errors = 0

        for observed_file in self.fingerprint.observed_files:
            if force_rescan:
                observed_file.error_scanned = False

            if not observed_file.error_scanned:
                self.scan_observed_file_for_errors(observed_file)
                files_scanned += 1

                if observed_file.detected_errors:
                    files_with_errors += 1
                    total_errors += len(observed_file.detected_errors)

        summary = {
            "total_files": total_files,
            "files_scanned": files_scanned,
            "files_with_errors": files_with_errors,
            "total_errors": total_errors,
            "error_categories": self._summarize_error_categories(),
        }

        logger.info(
            f"Error scanning complete: {files_with_errors}/{files_scanned} files had errors "
            f"({total_errors} total errors)"
        )

        return summary

    def _summarize_error_categories(self) -> Dict[str, int]:
        """
        Summarize detected errors by category.

        Returns:
            Dictionary mapping error categories to counts
        """
        category_counts = {}
        for observed_file in self.fingerprint.observed_files:
            for error in observed_file.detected_errors:
                category = error.get("category", "unknown")
                category_counts[category] = category_counts.get(category, 0) + 1
        return category_counts

    def get_error_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive error summary for this workflow.

        Returns:
            Dictionary with error statistics and details
        """
        return {
            "total_errors": len(self.fingerprint.errors),
            "total_warnings": len(self.fingerprint.warnings),
            "files_with_errors": sum(
                1 for f in self.fingerprint.observed_files
                if f.detected_errors
            ),
            "error_categories": self._summarize_error_categories(),
            "critical_errors": [
                e for e in self.fingerprint.errors
                if any(severity in e for severity in ["CRITICAL", "FATAL"])
            ],
        }


# ============================================================================
# Utility Functions
# ============================================================================


def create_watcher(workflow_system: str, experiment_path: Path, **kwargs: Any) -> WorkflowWatcher:
    """
    Factory function to create appropriate watcher for a workflow system.

    Parameters
    ----------
    workflow_system : str
        Name of the workflow system
    experiment_path : Path
        Path to experiment directory
    **kwargs : Any
        System-specific configuration

    Returns
    -------
    WorkflowWatcher
        Concrete WorkflowWatcher instance

    Raises
    ------
    ValueError
        If workflow_system is not recognized
    """
    # Import here to avoid circular dependencies
    if workflow_system == "esm-tools":
        from esm_tools_watcher import EsmToolsWatcher
        return EsmToolsWatcher(experiment_path, **kwargs)
    elif workflow_system == "autosubmit":
        from autosubmit_watcher import AutosubmitWatcher
        return AutosubmitWatcher(experiment_path, **kwargs)
    else:
        raise ValueError(f"Unknown workflow system: {workflow_system}")
