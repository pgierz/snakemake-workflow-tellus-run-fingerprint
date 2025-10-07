# Hook Methods Guide

Hook methods are optional methods in the `WorkflowWatcher` base class that have default implementations but can be overridden to customize behavior. This guide provides comprehensive documentation for all hook methods.

## Overview

The `WorkflowWatcher` class provides 10 optional hook methods organized into categories:

1. **Monitoring Hooks** - Setup and cleanup for log/filesystem monitoring
2. **Metadata Extraction Hooks** - Extract additional metadata from configuration
3. **Enrichment Hooks** - Add computed fields and validation

All hook methods have default no-op or minimal implementations. You only need to override the ones relevant to your workflow system.

## Monitoring Hooks

### setup_log_monitoring()

```python
def setup_log_monitoring(self) -> None:
    """
    Hook: Set up log file monitoring (e.g., named pipes, tail -f).

    Default: No-op. Override to implement log watching.
    """
```

**Purpose:** Initialize log file watchers, parsers, or listeners.

**When Called:** By `start_monitoring()` during monitoring initialization.

**Use Cases:**
- Set up `tail -f` style log watchers
- Open log files for streaming
- Initialize log parsing buffers
- Set up named pipes or FIFO queues
- Start background threads for log monitoring

**Example Implementation:**

```python
def setup_log_monitoring(self) -> None:
    """Set up log file streaming."""
    self._log_positions = {}  # Track read positions

    log_dir = self.experiment_path / "logs"
    if log_dir.exists():
        for log_file in log_dir.glob("*.log"):
            # Track current file position for incremental reads
            self._log_positions[str(log_file)] = log_file.stat().st_size

        logger.info(f"Monitoring {len(self._log_positions)} log files")
```

**With watchdog/inotify:**

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class LogEventHandler(FileSystemEventHandler):
    def __init__(self, watcher):
        self.watcher = watcher

    def on_modified(self, event):
        if event.src_path.endswith('.log'):
            self.watcher._parse_new_log_content(event.src_path)

def setup_log_monitoring(self) -> None:
    """Set up watchdog observer for logs."""
    log_dir = self.experiment_path / "logs"

    self._observer = Observer()
    self._event_handler = LogEventHandler(self)
    self._observer.schedule(self._event_handler, str(log_dir), recursive=False)
    self._observer.start()

    logger.info("Started watchdog log monitoring")
```

---

### cleanup_log_monitoring()

```python
def cleanup_log_monitoring(self) -> None:
    """Hook: Clean up log monitoring resources."""
```

**Purpose:** Release resources allocated during log monitoring.

**When Called:** By `stop_monitoring()` during monitoring shutdown.

**Use Cases:**
- Close log file handles
- Stop background threads
- Shutdown watchdog observers
- Clean up temporary files
- Close network connections

**Example Implementation:**

```python
def cleanup_log_monitoring(self) -> None:
    """Clean up log monitoring."""
    # Close any open file handles
    if hasattr(self, '_log_handles'):
        for handle in self._log_handles.values():
            handle.close()

    # Stop watchdog observer
    if hasattr(self, '_observer'):
        self._observer.stop()
        self._observer.join(timeout=5)

    logger.info("Log monitoring cleaned up")
```

**Best Practice:**
Always implement cleanup if you implement setup to prevent resource leaks.

---

### setup_filesystem_monitoring()

```python
def setup_filesystem_monitoring(self) -> None:
    """
    Hook: Set up filesystem monitoring (e.g., inotify, watchdog).

    Default: No-op. Override for event-driven file detection.
    """
```

**Purpose:** Initialize filesystem watchers for detecting new/modified files.

**When Called:** By `start_monitoring()` after log monitoring setup.

**Use Cases:**
- Set up inotify/watchdog for output directories
- Track file creation/modification events
- Monitor specific directories for changes
- Enable real-time file detection instead of polling

**Example with watchdog:**

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileEventHandler(FileSystemEventHandler):
    def __init__(self, watcher):
        self.watcher = watcher

    def on_created(self, event):
        if not event.is_directory:
            file_path = Path(event.src_path)
            observed = ObservedFile(
                path=file_path,
                classification=self.watcher.classify_file(
                    file_path,
                    self.watcher.fingerprint.workflow_config
                ),
                size_bytes=file_path.stat().st_size
            )
            self.watcher._add_observed_file(observed)
            logger.debug(f"New file detected: {file_path}")

def setup_filesystem_monitoring(self) -> None:
    """Set up watchdog for output directories."""
    self._fs_observer = Observer()
    self._fs_handler = FileEventHandler(self)

    # Monitor output directories
    for dir_name in ["outdata", "restart", "logs"]:
        watch_dir = self.experiment_path / dir_name
        if watch_dir.exists():
            self._fs_observer.schedule(
                self._fs_handler,
                str(watch_dir),
                recursive=True
            )
            logger.info(f"Watching directory: {watch_dir}")

    self._fs_observer.start()
```

**Alternative: inotify (Linux):**

```python
import inotify.adapters

def setup_filesystem_monitoring(self) -> None:
    """Set up inotify for file detection."""
    self._inotify = inotify.adapters.InotifyTree(
        str(self.experiment_path / "outdata")
    )

    # Start background thread to process events
    import threading
    self._inotify_thread = threading.Thread(
        target=self._process_inotify_events,
        daemon=True
    )
    self._inotify_thread.start()

def _process_inotify_events(self):
    """Process inotify events in background thread."""
    for event in self._inotify.event_gen(yield_nones=False):
        (_, type_names, path, filename) = event
        if 'IN_CREATE' in type_names or 'IN_CLOSE_WRITE' in type_names:
            file_path = Path(path) / filename
            # Process new file...
```

---

### cleanup_filesystem_monitoring()

```python
def cleanup_filesystem_monitoring(self) -> None:
    """Hook: Clean up filesystem monitoring resources."""
```

**Purpose:** Release filesystem monitoring resources.

**When Called:** By `stop_monitoring()` after log monitoring cleanup.

**Example:**

```python
def cleanup_filesystem_monitoring(self) -> None:
    """Clean up filesystem monitoring."""
    if hasattr(self, '_fs_observer'):
        self._fs_observer.stop()
        self._fs_observer.join(timeout=5)

    if hasattr(self, '_inotify_thread'):
        # inotify will exit when thread terminates
        pass

    logger.info("Filesystem monitoring cleaned up")
```

---

### parse_log_updates()

```python
def parse_log_updates(self) -> List[Dict[str, Any]]:
    """
    Hook: Parse new log entries since last poll.

    Returns:
        List of log event dictionaries
    """
```

**Purpose:** Extract new log entries since the last poll.

**When Called:** By `poll_status()` during each poll cycle.

**Default:** Returns empty list `[]`.

**Return Format:**
```python
[
    {
        "error": "Out of memory in compute phase",
        "timestamp": "2025-10-06T14:30:00",
        "phase": "compute",
        "component": "echam6"
    },
    {
        "warning": "CFL condition approaching limit",
        "timestamp": "2025-10-06T14:35:00",
        "phase": "compute"
    }
]
```

**Keys:**
- `error` (Optional[str]): Error message (added to `fingerprint.errors`)
- `warning` (Optional[str]): Warning message (added to `fingerprint.warnings`)
- `timestamp` (Optional[str]): When event occurred
- `phase` (Optional[str]): Which workflow phase
- `component` (Optional[str]): Which model component
- Any other custom keys for metadata

**Example Implementation:**

```python
def parse_log_updates(self) -> List[Dict[str, Any]]:
    """Parse new log content since last poll."""
    updates = []

    if not hasattr(self, '_log_positions'):
        return updates

    for log_path_str, last_pos in self._log_positions.items():
        log_path = Path(log_path_str)

        if not log_path.exists():
            continue

        current_size = log_path.stat().st_size
        if current_size <= last_pos:
            continue  # No new content

        # Read only new content
        with open(log_path, 'rb') as f:
            f.seek(last_pos)
            new_content = f.read()

        # Update position
        self._log_positions[log_path_str] = current_size

        # Parse content
        for line in new_content.decode('utf-8', errors='replace').splitlines():
            line = line.strip()

            if 'ERROR' in line.upper():
                updates.append({
                    "error": line,
                    "source_file": str(log_path)
                })
            elif 'WARNING' in line.upper():
                updates.append({
                    "warning": line,
                    "source_file": str(log_path)
                })

    return updates
```

**Best Practice:**
- Only parse new content (track file positions)
- Handle encoding errors gracefully
- Extract structured data when possible
- Return empty list if no updates

---

## Metadata Extraction Hooks

### extract_model_components()

```python
def extract_model_components(self, config: Dict[str, Any]) -> List[str]:
    """
    Hook: Extract model component names from config.

    Returns:
        List of component names (e.g., ["echam6", "fesom", "jsbach"])
    """
```

**Purpose:** Extract names of model components from configuration.

**When Called:** By `discover_experiment()` after parsing config.

**Default:** Returns empty list `[]`.

**Example Implementation:**

```python
def extract_model_components(self, config: Dict[str, Any]) -> List[str]:
    """Extract component names from ESM-Tools config."""
    components = []

    # From config structure
    if "components" in config:
        components.extend(config["components"].keys())
    elif "models" in config:
        components.extend(config["models"].keys())

    # From filesystem
    outdata_dir = self.experiment_path / "outdata"
    if outdata_dir.exists():
        for subdir in outdata_dir.iterdir():
            if subdir.is_dir():
                components.append(subdir.name)

    return sorted(set(components))
```

**Use Cases:**
- Extract from config files
- Detect from directory structure
- Parse from log files
- Query from database

---

### extract_code_version()

```python
def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
    """
    Hook: Extract code version/commit information.

    Returns:
        Version string or None
    """
```

**Purpose:** Extract version information for workflow system and model codes.

**When Called:** By `discover_experiment()` after parsing config.

**Default:** Returns `None`.

**Example Implementation:**

```python
def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
    """Extract version information."""
    versions = []

    # ESM-Tools version
    if "esm_tools_version" in config.get("general", {}):
        versions.append(f"esm-tools={config['general']['esm_tools_version']}")

    # Model component versions
    for component, comp_config in config.get("components", {}).items():
        if "version" in comp_config:
            versions.append(f"{component}={comp_config['version']}")

    # Git commit (if available)
    git_dir = self.experiment_path / ".git"
    if git_dir.exists():
        try:
            import subprocess
            result = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=self.experiment_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                versions.append(f"git={result.stdout.strip()}")
        except Exception as e:
            logger.warning(f"Failed to get git version: {e}")

    return ", ".join(versions) if versions else None
```

**Format Recommendations:**
- `"esm-tools=6.0.0"`
- `"echam6=6.3.05p2, fesom=2.0"`
- `"git=abc1234, autosubmit=4.0.1"`

---

### extract_temporal_bounds()

```python
def extract_temporal_bounds(self) -> Dict[str, Optional[str]]:
    """
    Hook: Extract simulation time bounds from observed files.

    Returns:
        Dictionary with "start" and "end" ISO date strings
    """
```

**Purpose:** Determine the temporal span of the simulation from output files.

**When Called:** By `extract_fingerprint()` during finalization.

**Default:** Returns `{"start": None, "end": None}`.

**Example Implementation:**

```python
def extract_temporal_bounds(self) -> Dict[str, Optional[str]]:
    """Extract start/end dates from observed files."""
    start_dates = []
    end_dates = []

    for obs_file in self.fingerprint.observed_files:
        if obs_file.temporal_info:
            # Extract from single date files
            if "date" in obs_file.temporal_info:
                date_str = obs_file.temporal_info["date"]
                start_dates.append(date_str)
                end_dates.append(date_str)

            # Extract from date range files
            if "start_date" in obs_file.temporal_info:
                start_dates.append(obs_file.temporal_info["start_date"])
            if "end_date" in obs_file.temporal_info:
                end_dates.append(obs_file.temporal_info["end_date"])

    return {
        "start": min(start_dates) if start_dates else None,
        "end": max(end_dates) if end_dates else None,
    }
```

**Expected Return Format:**
```python
{
    "start": "2015-01-01",  # ISO format or None
    "end": "2015-12-31"     # ISO format or None
}
```

**Use Cases:**
- Extract from netCDF file timestamps
- Parse from filename patterns
- Read from model restart files
- Query from database

---

## Enrichment Hooks

### validate_fingerprint()

```python
def validate_fingerprint(self) -> None:
    """
    Hook: Validate fingerprint completeness and consistency.

    Add validation errors/warnings to fingerprint.errors/warnings.
    """
```

**Purpose:** Perform validation checks on the extracted fingerprint.

**When Called:** By `extract_fingerprint()` before returning.

**Default:** No-op (no validation performed).

**Example Implementation:**

```python
def validate_fingerprint(self) -> None:
    """Validate fingerprint data."""

    # Check for required components
    if not self.fingerprint.model_components:
        self.fingerprint.warnings.append(
            "No model components identified"
        )

    # Check for output files
    output_files = [
        f for f in self.fingerprint.observed_files
        if f.classification == FileClassification.OUTPUT
    ]
    if not output_files:
        self.fingerprint.errors.append(
            "No output files found - simulation may have failed"
        )

    # Check phase completion
    completed_phases = [
        p for p in self.fingerprint.phases
        if p.status == PhaseStatus.COMPLETED
    ]
    if len(completed_phases) < len(self.fingerprint.phases):
        self.fingerprint.warnings.append(
            f"Only {len(completed_phases)}/{len(self.fingerprint.phases)} "
            "phases completed"
        )

    # Check temporal consistency
    if self.fingerprint.simulation_start_date and \
       self.fingerprint.simulation_end_date:
        if self.fingerprint.simulation_start_date > \
           self.fingerprint.simulation_end_date:
            self.fingerprint.errors.append(
                "Simulation start date is after end date"
            )

    # Validate file classifications
    unknown_files = [
        f for f in self.fingerprint.observed_files
        if f.classification == FileClassification.UNKNOWN
    ]
    if unknown_files:
        self.fingerprint.warnings.append(
            f"{len(unknown_files)} files could not be classified"
        )
```

**Best Practices:**
- Add to `errors` for critical issues
- Add to `warnings` for non-critical issues
- Check data completeness
- Verify consistency between fields
- Validate against expected patterns

---

### enrich_fingerprint()

```python
def enrich_fingerprint(self) -> None:
    """
    Hook: Add additional metadata or computed fields.

    Example: Calculate total data volume, file counts by type, etc.
    """
```

**Purpose:** Add computed statistics and derived metadata to the fingerprint.

**When Called:** By `extract_fingerprint()` after validation.

**Default:** No-op (no enrichment performed).

**Example Implementation:**

```python
def enrich_fingerprint(self) -> None:
    """Add computed metadata."""

    # Calculate total data volume
    total_bytes = sum(
        f.size_bytes for f in self.fingerprint.observed_files
        if f.size_bytes
    )
    self.fingerprint.metadata["total_data_volume_bytes"] = total_bytes
    self.fingerprint.metadata["total_data_volume_gb"] = total_bytes / (1024**3)

    # Count files by type
    file_counts = {}
    for classification in FileClassification:
        count = sum(
            1 for f in self.fingerprint.observed_files
            if f.classification == classification
        )
        file_counts[classification.name] = count

    self.fingerprint.metadata["file_counts_by_type"] = file_counts

    # Count files by component
    component_counts = {}
    for file in self.fingerprint.observed_files:
        if file.component:
            component_counts[file.component] = \
                component_counts.get(file.component, 0) + 1

    self.fingerprint.metadata["file_counts_by_component"] = component_counts

    # Calculate phase durations
    phase_durations = {}
    for phase in self.fingerprint.phases:
        if phase.start_time and phase.end_time:
            duration = (phase.end_time - phase.start_time).total_seconds()
            phase_durations[phase.phase_id] = {
                "duration_seconds": duration,
                "duration_hours": duration / 3600
            }

    self.fingerprint.metadata["phase_durations"] = phase_durations

    # Add workflow efficiency metrics
    if self.fingerprint.observation_start and self.fingerprint.observation_end:
        observation_duration = (
            self.fingerprint.observation_end - self.fingerprint.observation_start
        ).total_seconds()

        self.fingerprint.metadata["observation_duration_seconds"] = \
            observation_duration
        self.fingerprint.metadata["files_per_hour"] = \
            len(self.fingerprint.observed_files) / (observation_duration / 3600)

    # Add error statistics
    files_with_errors = sum(
        1 for f in self.fingerprint.observed_files
        if f.detected_errors
    )
    self.fingerprint.metadata["files_with_errors"] = files_with_errors

    if self.fingerprint.observed_files:
        self.fingerprint.metadata["error_rate"] = \
            files_with_errors / len(self.fingerprint.observed_files)
```

**Enrichment Ideas:**
- Data volume statistics
- File counts and distributions
- Phase timing information
- Resource usage estimates
- Error rates and statistics
- Completeness scores
- Custom workflow metrics

---

## Hook Method Execution Order

Understanding when hooks are called helps in implementing them correctly:

### During `discover_experiment()`:
1. `validate_experiment_path()` (abstract, not a hook)
2. `parse_workflow_config()` (abstract, not a hook)
3. **`extract_model_components(config)`** ← Hook
4. **`extract_code_version(config)`** ← Hook
5. `identify_storage_locations(config)` (abstract, not a hook)
6. `identify_phases(config)` (abstract, not a hook)

### During `start_monitoring()`:
1. **`setup_log_monitoring()`** ← Hook
2. **`setup_filesystem_monitoring()`** ← Hook

### During `poll_status()`:
1. `check_phase_status(phase)` (abstract, not a hook) - for each phase
2. `scan_for_new_files()` (abstract, not a hook)
3. **`parse_log_updates()`** ← Hook
4. `_process_log_updates()` (helper, uses hook results)

### During `extract_fingerprint()`:
1. **`extract_temporal_bounds()`** ← Hook
2. `poll_status()` (final scan)
3. **`validate_fingerprint()`** ← Hook
4. **`enrich_fingerprint()`** ← Hook

### During `stop_monitoring()`:
1. **`cleanup_log_monitoring()`** ← Hook
2. **`cleanup_filesystem_monitoring()`** ← Hook

---

## Best Practices

### 1. Always Pair Setup/Cleanup

If you implement a setup hook, implement the corresponding cleanup:

```python
# Good
def setup_log_monitoring(self):
    self._observer = Observer()
    self._observer.start()

def cleanup_log_monitoring(self):
    self._observer.stop()
    self._observer.join()

# Bad - resource leak
def setup_log_monitoring(self):
    self._observer = Observer()
    self._observer.start()

# Missing cleanup_log_monitoring()
```

### 2. Handle Exceptions Gracefully

Don't let hook failures crash the entire workflow:

```python
def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
    try:
        # Extract version...
        return version_string
    except Exception as e:
        logger.warning(f"Failed to extract code version: {e}")
        return None
```

### 3. Use Logging

Log hook activities for debugging:

```python
def setup_filesystem_monitoring(self):
    logger.info("Setting up filesystem monitoring")
    # Setup code...
    logger.info(f"Monitoring {len(directories)} directories")
```

### 4. Document Custom Hooks

Document what your hook implementation does:

```python
def enrich_fingerprint(self):
    """
    Add ESM-Tools specific metadata.

    Adds:
    - Total walltime across all phases
    - Node allocation information
    - SLURM job IDs
    """
    # Implementation...
```

### 5. Test Hooks Independently

Test each hook method independently:

```python
def test_extract_model_components():
    watcher = EsmToolsWatcher(path)
    config = {"components": {"echam6": {}, "fesom": {}}}
    components = watcher.extract_model_components(config)
    assert "echam6" in components
    assert "fesom" in components
```

---

## See Also

- [WorkflowWatcher API Reference](../api/workflow_watcher.md)
- [Implementing Custom Watchers](implementing_watchers.md)
- [Helper Methods Reference](../api/helper_methods.md)
