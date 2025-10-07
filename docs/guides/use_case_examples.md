# Use Case Examples

This guide provides complete, working examples for common use cases of the workflow fingerprinting system.

## Table of Contents

1. [Basic Workflow Observation](#basic-workflow-observation)
2. [Error Detection and Analysis](#error-detection-and-analysis)
3. [Custom Error Scanner Implementation](#custom-error-scanner-implementation)
4. [Real-time Monitoring with Filesystem Events](#real-time-monitoring-with-filesystem-events)
5. [Multi-Experiment Tracking](#multi-experiment-tracking)
6. [Exporting to Different Formats](#exporting-to-different-formats)
7. [Integration with External Systems](#integration-with-external-systems)

---

## Basic Workflow Observation

**Use Case:** Monitor an ESM-Tools experiment, extract metadata, and generate a fingerprint.

```python
#!/usr/bin/env python3
"""
Basic workflow observation example.

Monitors an ESM-Tools experiment and generates a fingerprint.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    # Path to your experiment
    experiment_path = Path("/work/ab0246/a270077/experiments/PI_2284_r1")

    # Create watcher (direct instantiation - factory function has bugs)
    watcher = EsmToolsWatcher(experiment_path=experiment_path)

    # Step 1: Discover experiment structure
    logger.info("Discovering experiment...")
    watcher.discover_experiment()

    logger.info(f"Experiment ID: {watcher.fingerprint.experiment_id}")
    logger.info(f"Components: {watcher.fingerprint.model_components}")
    logger.info(f"Phases: {len(watcher.fingerprint.phases)}")

    # Step 2: Start monitoring
    logger.info("Starting monitoring...")
    watcher.start_monitoring()

    # Step 3: Poll status (normally called periodically by scheduler)
    logger.info("Polling status...")
    status = watcher.poll_status()

    logger.info(f"Observed {status['total_files']} files")
    logger.info(f"Phase status: {status['phase_status']}")

    # Step 4: Extract final fingerprint
    logger.info("Extracting fingerprint...")
    fingerprint = watcher.extract_fingerprint()

    # Step 5: Export fingerprint
    output_path = Path("fingerprints") / f"{fingerprint.run_id}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(fingerprint.to_dict(), f, indent=2)

    logger.info(f"Fingerprint saved to: {output_path}")

    # Step 6: Cleanup
    watcher.stop_monitoring()

    # Summary
    print("\n=== Fingerprint Summary ===")
    print(f"Run ID: {fingerprint.run_id}")
    print(f"Experiment: {fingerprint.experiment_id}")
    print(f"System: {fingerprint.workflow_system}")
    print(f"Components: {', '.join(fingerprint.model_components)}")
    print(f"Phases: {len(fingerprint.phases)}")
    print(f"Files: {len(fingerprint.observed_files)}")
    print(f"Errors: {len(fingerprint.errors)}")
    print(f"Warnings: {len(fingerprint.warnings)}")

    if fingerprint.simulation_start_date:
        print(f"Temporal range: {fingerprint.simulation_start_date} to "
              f"{fingerprint.simulation_end_date}")


if __name__ == "__main__":
    main()
```

**Expected Output:**
```
INFO - Discovering experiment...
INFO - Experiment ID: PI_2284_r1
INFO - Components: ['echam6', 'fesom', 'jsbach']
INFO - Phases: 4
INFO - Starting monitoring...
INFO - Polling status...
INFO - Observed 145 files
INFO - Phase status: {'COMPLETED': 3, 'RUNNING': 1, 'PENDING': 0, 'FAILED': 0}
INFO - Extracting fingerprint...
INFO - Fingerprint saved to: fingerprints/PI_2284_r1_abc12345.json

=== Fingerprint Summary ===
Run ID: PI_2284_r1_abc12345
Experiment: PI_2284_r1
System: esm-tools
Components: echam6, fesom, jsbach
Phases: 4
Files: 145
Errors: 0
Warnings: 2
Temporal range: 2015-01-01 to 2015-12-31
```

---

## Error Detection and Analysis

**Use Case:** Scan an experiment for errors and generate an error report.

```python
#!/usr/bin/env python3
"""
Error detection and analysis example.

Scans experiment files for errors and generates a detailed report.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    experiment_path = Path("/work/ab0246/a270077/experiments/PI_2284_r1")

    # Create and initialize watcher
    watcher = EsmToolsWatcher(experiment_path=experiment_path)
    watcher.discover_experiment()
    watcher.start_monitoring()
    watcher.poll_status()

    # Scan all files for errors
    logger.info("Scanning all files for errors...")
    scan_summary = watcher.scan_all_files_for_errors()

    print("\n=== Error Scan Summary ===")
    print(f"Total files: {scan_summary['total_files']}")
    print(f"Files scanned: {scan_summary['files_scanned']}")
    print(f"Files with errors: {scan_summary['files_with_errors']}")
    print(f"Total errors: {scan_summary['total_errors']}")

    print("\nError Categories:")
    for category, count in scan_summary['error_categories'].items():
        print(f"  {category}: {count}")

    # Get detailed error information
    error_summary = watcher.get_error_summary()

    print(f"\nCritical Errors: {len(error_summary['critical_errors'])}")
    for error in error_summary['critical_errors']:
        print(f"  - {error}")

    # Generate detailed error report
    error_report = {
        "experiment_id": watcher.fingerprint.experiment_id,
        "scan_timestamp": watcher.fingerprint.observation_end.isoformat(),
        "summary": scan_summary,
        "files_with_errors": []
    }

    # Collect detailed error information
    for observed_file in watcher.fingerprint.observed_files:
        if observed_file.detected_errors:
            file_errors = {
                "file_path": str(observed_file.path),
                "component": observed_file.component,
                "classification": observed_file.classification.name,
                "errors": []
            }

            for error in observed_file.detected_errors:
                file_errors["errors"].append({
                    "severity": error["severity"],
                    "category": error["category"],
                    "message": error["error_message"],
                    "line_number": error["line_number"],
                    "context_before": error["context_before"],
                    "context_after": error["context_after"]
                })

            error_report["files_with_errors"].append(file_errors)

    # Save error report
    report_path = Path("error_reports") / f"{watcher.fingerprint.run_id}_errors.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, "w") as f:
        json.dump(error_report, f, indent=2)

    logger.info(f"Error report saved to: {report_path}")

    # Cleanup
    watcher.stop_monitoring()


if __name__ == "__main__":
    main()
```

---

## Custom Error Scanner Implementation

**Use Case:** Create a custom error scanner for a specific model or workflow system.

```python
#!/usr/bin/env python3
"""
Custom error scanner for NEMO ocean model.

Implements model-specific error detection patterns.
"""
from pathlib import Path
from typing import List, Optional
from error_fingerprints import (
    ErrorScanner,
    ErrorPattern,
    ErrorMatch,
    ErrorSeverity,
    ErrorCategory,
    register_custom_scanner,
    scan_for_errors
)
import logging

logger = logging.getLogger(__name__)


class NemoErrorScanner(ErrorScanner):
    """
    Scanner for NEMO ocean model errors.

    Detects NEMO-specific error patterns in log files.
    """

    def can_scan(self, file_path: Path) -> bool:
        """Check if file is a NEMO log."""
        name_lower = file_path.name.lower()
        return (
            "nemo" in name_lower or
            "ocean.output" in name_lower or
            "opa" in name_lower
        )

    def get_default_patterns(self) -> List[ErrorPattern]:
        """Get NEMO-specific error patterns."""
        return [
            # NEMO crashes
            ErrorPattern(
                pattern=r"E R R O R",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="NEMO error message",
                context_lines=5
            ),
            ErrorPattern(
                pattern=r"STOP\s+\d+",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="NEMO STOP directive"
            ),

            # Timestep issues
            ErrorPattern(
                pattern=r"Velocity\s+too\s+fast",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.CFL_VIOLATION,
                description="Velocity exceeds CFL limit"
            ),
            ErrorPattern(
                pattern=r"cfl_max\s*>\s*[\d.]+",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CFL_VIOLATION,
                description="CFL condition violated"
            ),

            # Numerical issues
            ErrorPattern(
                pattern=r"Salinity\s+out\s+of\s+range",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Salinity values unrealistic"
            ),
            ErrorPattern(
                pattern=r"Temperature\s+out\s+of\s+range",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Temperature values unrealistic"
            ),
            ErrorPattern(
                pattern=r"NaN\s+detected",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.INVALID_DATA,
                description="NaN values in fields"
            ),

            # I/O errors
            ErrorPattern(
                pattern=r"NetCDF.*error",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CORRUPT_FILE,
                description="NetCDF file error"
            ),
            ErrorPattern(
                pattern=r"iom_open\s+error",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.FILE_NOT_FOUND,
                description="NEMO I/O manager open error"
            ),

            # Memory issues
            ErrorPattern(
                pattern=r"Allocation\s+failure",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.OUT_OF_MEMORY,
                description="Memory allocation failed"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan NEMO log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()

            # Use base class pattern matching
            errors = self._match_patterns_in_lines(
                file_path, lines, component or "nemo", phase
            )

            logger.info(f"Found {len(errors)} errors in {file_path}")
            return errors

        except Exception as e:
            logger.error(f"Failed to scan {file_path}: {e}")
            return []


def main():
    """Test the NEMO error scanner."""
    # Register the scanner
    register_custom_scanner(NemoErrorScanner())

    # Test on a NEMO log file
    log_file = Path("/path/to/nemo/ocean.output")

    if not log_file.exists():
        print(f"Test file not found: {log_file}")
        print("Create a test file or update the path")
        return

    # Scan for errors
    errors = scan_for_errors(log_file, component="nemo", phase="compute")

    print(f"\n=== NEMO Error Scan Results ===")
    print(f"File: {log_file}")
    print(f"Errors found: {len(errors)}")

    # Display errors
    for error in errors:
        print(f"\n[{error.severity.name}] {error.category.value}")
        print(f"  Line {error.line_number}: {error.error_message}")

        if error.context_before:
            print("  Context before:")
            for line in error.context_before[-2:]:
                print(f"    {line.rstrip()}")

        if error.context_after:
            print("  Context after:")
            for line in error.context_after[:2]:
                print(f"    {line.rstrip()}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
```

---

## Real-time Monitoring with Filesystem Events

**Use Case:** Monitor experiment in real-time using watchdog to detect files immediately.

```python
#!/usr/bin/env python3
"""
Real-time monitoring with filesystem events.

Uses watchdog library for immediate file detection.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
from workflow_watcher_interface import ObservedFile, FileClassification
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RealtimeEsmToolsWatcher(EsmToolsWatcher):
    """Extended watcher with real-time file detection."""

    def setup_filesystem_monitoring(self) -> None:
        """Set up watchdog for real-time file detection."""
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler

        class FileHandler(FileSystemEventHandler):
            def __init__(self, watcher):
                self.watcher = watcher

            def on_created(self, event):
                if not event.is_directory:
                    self._handle_new_file(Path(event.src_path))

            def on_modified(self, event):
                if not event.is_directory:
                    # Only process if file is "closed" (size stable)
                    self._handle_modified_file(Path(event.src_path))

            def _handle_new_file(self, file_path):
                logger.info(f"New file detected: {file_path}")

                # Classify and add to fingerprint
                observed = ObservedFile(
                    path=file_path.relative_to(self.watcher.experiment_path),
                    classification=self.watcher.classify_file(
                        file_path,
                        self.watcher.fingerprint.workflow_config
                    ),
                    size_bytes=file_path.stat().st_size if file_path.exists() else None,
                    temporal_info=self.watcher.extract_temporal_info(file_path)
                )

                self.watcher._add_observed_file(observed)

                # Optionally scan for errors immediately
                if observed.classification == FileClassification.LOG:
                    self.watcher.scan_observed_file_for_errors(observed)

            def _handle_modified_file(self, file_path):
                # Update file size if already observed
                for obs_file in self.watcher.fingerprint.observed_files:
                    if obs_file.path == file_path.relative_to(
                        self.watcher.experiment_path
                    ):
                        if file_path.exists():
                            obs_file.size_bytes = file_path.stat().st_size

        # Set up observer
        self._fs_observer = Observer()
        self._fs_handler = FileHandler(self)

        # Watch directories
        for dir_name in ["outdata", "restart", "logs"]:
            watch_dir = self.experiment_path / dir_name
            if watch_dir.exists():
                self._fs_observer.schedule(
                    self._fs_handler,
                    str(watch_dir),
                    recursive=True
                )
                logger.info(f"Watching: {watch_dir}")

        self._fs_observer.start()
        logger.info("Real-time filesystem monitoring active")

    def cleanup_filesystem_monitoring(self) -> None:
        """Clean up watchdog observer."""
        if hasattr(self, '_fs_observer'):
            self._fs_observer.stop()
            self._fs_observer.join(timeout=5)
            logger.info("Filesystem monitoring stopped")


def main():
    """Run real-time monitoring."""
    experiment_path = Path("/work/ab0246/a270077/experiments/PI_2284_r1")

    watcher = RealtimeEsmToolsWatcher(experiment_path=experiment_path)
    watcher.discover_experiment()
    watcher.start_monitoring()

    print("\n=== Real-time Monitoring Active ===")
    print("Watching for new files...")
    print("Press Ctrl+C to stop\n")

    try:
        # Keep monitoring until interrupted
        while True:
            # Poll periodically for status updates
            status = watcher.poll_status()

            print(f"\rFiles: {status['total_files']} | "
                  f"Errors: {status['errors']} | "
                  f"Warnings: {status['warnings']}", end='', flush=True)

            time.sleep(10)  # Update status every 10 seconds

    except KeyboardInterrupt:
        print("\n\nStopping monitoring...")

    # Extract final fingerprint
    fingerprint = watcher.extract_fingerprint()
    watcher.stop_monitoring()

    print(f"\n=== Final Statistics ===")
    print(f"Total files observed: {len(fingerprint.observed_files)}")
    print(f"Total errors: {len(fingerprint.errors)}")
    print(f"Total warnings: {len(fingerprint.warnings)}")


if __name__ == "__main__":
    main()
```

---

## Multi-Experiment Tracking

**Use Case:** Track multiple experiments simultaneously and generate comparative reports.

```python
#!/usr/bin/env python3
"""
Multi-experiment tracking example.

Monitors multiple experiments and generates comparative analysis.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
from typing import Dict, List
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MultiExperimentTracker:
    """Track multiple experiments simultaneously."""

    def __init__(self, experiment_paths: List[Path]):
        """Initialize tracker with list of experiment paths."""
        self.watchers: Dict[str, EsmToolsWatcher] = {}

        for path in experiment_paths:
            try:
                watcher = EsmToolsWatcher(experiment_path=path)
                watcher.discover_experiment()
                watcher.start_monitoring()

                exp_id = watcher.fingerprint.experiment_id
                self.watchers[exp_id] = watcher

                logger.info(f"Tracking: {exp_id}")

            except Exception as e:
                logger.error(f"Failed to initialize {path}: {e}")

    def poll_all(self) -> Dict[str, dict]:
        """Poll all experiments and return status."""
        statuses = {}

        for exp_id, watcher in self.watchers.items():
            try:
                status = watcher.poll_status()
                statuses[exp_id] = status
            except Exception as e:
                logger.error(f"Failed to poll {exp_id}: {e}")

        return statuses

    def generate_comparative_report(self) -> dict:
        """Generate comparative report across all experiments."""
        report = {
            "experiments": {},
            "summary": {
                "total_experiments": len(self.watchers),
                "total_files": 0,
                "total_errors": 0,
                "total_warnings": 0
            }
        }

        for exp_id, watcher in self.watchers.items():
            # Extract fingerprint
            fingerprint = watcher.extract_fingerprint()

            # Per-experiment stats
            exp_report = {
                "experiment_id": fingerprint.experiment_id,
                "components": fingerprint.model_components,
                "phases": len(fingerprint.phases),
                "files": len(fingerprint.observed_files),
                "errors": len(fingerprint.errors),
                "warnings": len(fingerprint.warnings),
                "temporal_range": {
                    "start": fingerprint.simulation_start_date,
                    "end": fingerprint.simulation_end_date
                },
                "phase_status": {}
            }

            # Phase status breakdown
            for phase in fingerprint.phases:
                exp_report["phase_status"][phase.phase_id] = phase.status.name

            report["experiments"][exp_id] = exp_report

            # Update summary
            report["summary"]["total_files"] += exp_report["files"]
            report["summary"]["total_errors"] += exp_report["errors"]
            report["summary"]["total_warnings"] += exp_report["warnings"]

        return report

    def stop_all(self):
        """Stop monitoring all experiments."""
        for watcher in self.watchers.values():
            try:
                watcher.stop_monitoring()
            except Exception as e:
                logger.error(f"Failed to stop monitoring: {e}")


def main():
    """Track multiple experiments."""
    # List of experiments to track
    experiments = [
        Path("/work/ab0246/a270077/experiments/PI_2284_r1"),
        Path("/work/ab0246/a270077/experiments/PI_2284_r2"),
        Path("/work/ab0246/a270077/experiments/PD_3312_r1"),
    ]

    # Initialize tracker
    tracker = MultiExperimentTracker(experiments)

    print("\n=== Multi-Experiment Tracking ===")
    print(f"Tracking {len(tracker.watchers)} experiments\n")

    # Poll all experiments
    statuses = tracker.poll_all()

    # Display current status
    for exp_id, status in statuses.items():
        print(f"{exp_id}:")
        print(f"  Files: {status['total_files']}")
        print(f"  Errors: {status['errors']}")
        print(f"  Warnings: {status['warnings']}")
        print()

    # Generate comparative report
    report = tracker.generate_comparative_report()

    # Save report
    report_path = Path("reports") / "multi_experiment_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Comparative report saved to: {report_path}")

    # Display summary
    print("\n=== Summary ===")
    print(f"Total experiments: {report['summary']['total_experiments']}")
    print(f"Total files: {report['summary']['total_files']}")
    print(f"Total errors: {report['summary']['total_errors']}")
    print(f"Total warnings: {report['summary']['total_warnings']}")

    # Cleanup
    tracker.stop_all()


if __name__ == "__main__":
    main()
```

---

## Exporting to Different Formats

**Use Case:** Export fingerprints to various formats (JSON, YAML, CSV).

```python
#!/usr/bin/env python3
"""
Export fingerprints to different formats.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
import json
import yaml
import csv
from datetime import datetime


def export_to_json(fingerprint, output_path: Path):
    """Export fingerprint to JSON."""
    with open(output_path, "w") as f:
        json.dump(fingerprint.to_dict(), f, indent=2)
    print(f"JSON export: {output_path}")


def export_to_yaml(fingerprint, output_path: Path):
    """Export fingerprint to YAML."""
    with open(output_path, "w") as f:
        yaml.dump(fingerprint.to_dict(), f, default_flow_style=False)
    print(f"YAML export: {output_path}")


def export_files_to_csv(fingerprint, output_path: Path):
    """Export file list to CSV."""
    with open(output_path, "w", newline='') as f:
        writer = csv.writer(f)

        # Header
        writer.writerow([
            "path", "classification", "component", "size_bytes",
            "created_by_phase", "has_errors"
        ])

        # Data
        for obs_file in fingerprint.observed_files:
            writer.writerow([
                str(obs_file.path),
                obs_file.classification.name,
                obs_file.component or "",
                obs_file.size_bytes or 0,
                obs_file.created_by_phase or "",
                "yes" if obs_file.detected_errors else "no"
            ])

    print(f"CSV export: {output_path}")


def export_summary_to_markdown(fingerprint, output_path: Path):
    """Export summary to Markdown."""
    with open(output_path, "w") as f:
        f.write(f"# Fingerprint Report: {fingerprint.experiment_id}\n\n")

        f.write(f"**Run ID:** {fingerprint.run_id}  \n")
        f.write(f"**Workflow System:** {fingerprint.workflow_system}  \n")
        f.write(f"**Observation Period:** {fingerprint.observation_start} to "
                f"{fingerprint.observation_end}  \n\n")

        f.write("## Components\n\n")
        for component in fingerprint.model_components:
            f.write(f"- {component}\n")

        f.write("\n## Phases\n\n")
        f.write("| Phase | Status | Start | End |\n")
        f.write("|-------|--------|-------|-----|\n")
        for phase in fingerprint.phases:
            f.write(f"| {phase.name} | {phase.status.name} | "
                    f"{phase.start_time or '-'} | {phase.end_time or '-'} |\n")

        f.write(f"\n## Files\n\n")
        f.write(f"**Total Files:** {len(fingerprint.observed_files)}  \n\n")

        # Files by classification
        from collections import Counter
        classifications = Counter(
            f.classification.name for f in fingerprint.observed_files
        )

        f.write("### By Classification\n\n")
        for classification, count in classifications.most_common():
            f.write(f"- {classification}: {count}\n")

        f.write(f"\n## Issues\n\n")
        f.write(f"**Errors:** {len(fingerprint.errors)}  \n")
        f.write(f"**Warnings:** {len(fingerprint.warnings)}  \n")

        if fingerprint.errors:
            f.write("\n### Errors\n\n")
            for error in fingerprint.errors:
                f.write(f"- {error}\n")

    print(f"Markdown export: {output_path}")


def main():
    """Export fingerprint to multiple formats."""
    experiment_path = Path("/work/ab0246/a270077/experiments/PI_2284_r1")

    # Generate fingerprint
    watcher = EsmToolsWatcher(experiment_path=experiment_path)
    watcher.discover_experiment()
    watcher.start_monitoring()
    watcher.poll_status()
    fingerprint = watcher.extract_fingerprint()
    watcher.stop_monitoring()

    # Create output directory
    output_dir = Path("exports") / fingerprint.run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export to different formats
    print("\n=== Exporting Fingerprint ===")
    export_to_json(fingerprint, output_dir / "fingerprint.json")
    export_to_yaml(fingerprint, output_dir / "fingerprint.yaml")
    export_files_to_csv(fingerprint, output_dir / "files.csv")
    export_summary_to_markdown(fingerprint, output_dir / "README.md")

    print(f"\nAll exports saved to: {output_dir}")


if __name__ == "__main__":
    main()
```

---

## Integration with External Systems

**Use Case:** Send fingerprint data to external monitoring or database systems.

```python
#!/usr/bin/env python3
"""
Integration with external systems.

Example: Send fingerprints to a REST API or database.
"""
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher
import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TellusIntegration:
    """Integration with Tellus API."""

    def __init__(self, api_url: str, api_key: str = None):
        """Initialize Tellus integration."""
        self.api_url = api_url
        self.api_key = api_key

    def register_fingerprint(self, fingerprint) -> bool:
        """Register fingerprint with Tellus."""
        try:
            headers = {
                "Content-Type": "application/json"
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            response = requests.post(
                f"{self.api_url}/api/fingerprints",
                json=fingerprint.to_dict(),
                headers=headers,
                timeout=30
            )

            if response.status_code == 201:
                logger.info("Fingerprint registered successfully")
                return True
            else:
                logger.error(f"Registration failed: {response.status_code}")
                logger.error(response.text)
                return False

        except Exception as e:
            logger.error(f"Failed to register fingerprint: {e}")
            return False

    def update_fingerprint(self, run_id: str, fingerprint) -> bool:
        """Update existing fingerprint."""
        try:
            headers = {
                "Content-Type": "application/json"
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            response = requests.put(
                f"{self.api_url}/api/fingerprints/{run_id}",
                json=fingerprint.to_dict(),
                headers=headers,
                timeout=30
            )

            if response.status_code == 200:
                logger.info("Fingerprint updated successfully")
                return True
            else:
                logger.error(f"Update failed: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Failed to update fingerprint: {e}")
            return False


def main():
    """Integrate with Tellus API."""
    experiment_path = Path("/work/ab0246/a270077/experiments/PI_2284_r1")

    # Generate fingerprint
    watcher = EsmToolsWatcher(experiment_path=experiment_path)
    watcher.discover_experiment()
    watcher.start_monitoring()
    watcher.poll_status()
    fingerprint = watcher.extract_fingerprint()
    watcher.stop_monitoring()

    # Initialize Tellus integration
    tellus = TellusIntegration(
        api_url="http://localhost:8000",
        api_key="your-api-key-here"  # Optional
    )

    # Register fingerprint
    print("\n=== Registering with Tellus ===")
    success = tellus.register_fingerprint(fingerprint)

    if success:
        print(f"Fingerprint registered: {fingerprint.run_id}")
        print(f"Experiment: {fingerprint.experiment_id}")
        print(f"Files: {len(fingerprint.observed_files)}")
    else:
        print("Registration failed")


if __name__ == "__main__":
    main()
```

---

## See Also

- [Implementing Custom Watchers](implementing_watchers.md)
- [Hook Methods Guide](hook_methods.md)
- [Error Detection Guide](error_detection.md)
- [WorkflowWatcher API Reference](../api/workflow_watcher.md)
- [Error Fingerprints API Reference](../api/error_fingerprints.md)
