# WorkflowWatcher API Reference

Complete API reference for the `WorkflowWatcher` abstract base class.

## Class: WorkflowWatcher

```python
class WorkflowWatcher(ABC):
    """Abstract base class for workflow observation systems."""
```

### Constructor

```python
def __init__(
    self,
    experiment_path: Path,
    **kwargs
)
```

**Parameters:**
- `experiment_path` (Path): Path to the experiment directory
- `**kwargs`: Additional workflow-system-specific parameters

### Abstract Methods

#### get_workflow_system_name()

```python
@abstractmethod
def get_workflow_system_name(self) -> str:
    """Return the name of the workflow system (e.g., 'esm-tools', 'autosubmit')."""
```

**Returns:** String identifier for the workflow system

**Example:**
```python
def get_workflow_system_name(self) -> str:
    return "esm-tools"
```

#### parse_workflow_config()

```python
@abstractmethod
def parse_workflow_config(self) -> Dict[str, Any]:
    """Parse workflow configuration files."""
```

**Returns:** Dictionary containing parsed configuration

**Example:**
```python
def parse_workflow_config(self) -> Dict[str, Any]:
    config_file = self.experiment_path / "finished_config.yaml"
    with open(config_file) as f:
        return yaml.safe_load(f)
```

#### identify_phases()

```python
@abstractmethod
def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
    """Identify workflow phases from configuration."""
```

**Parameters:**
- `config` (Dict[str, Any]): Parsed configuration from `parse_workflow_config()`

**Returns:** List of `WorkflowPhase` objects

**Example:**
```python
def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
    return [
        WorkflowPhase(
            phase_id="prepare",
            name="Preparation phase",
            status=PhaseStatus.PENDING
        ),
        WorkflowPhase(
            phase_id="compute",
            name="Main computation",
            status=PhaseStatus.PENDING
        )
    ]
```

#### identify_storage_locations()

```python
@abstractmethod
def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
    """Identify storage locations referenced by the workflow."""
```

**Parameters:**
- `config` (Dict[str, Any]): Parsed configuration from `parse_workflow_config()`

**Returns:** List of `LocationMapping` objects

**Example:**
```python
def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
    return [
        LocationMapping(
            location_name="outdata",
            protocol="file",
            base_path=Path("/work/experiments/PI_2284_r1/outdata"),
            host=None
        )
    ]
```

#### check_phase_status()

```python
@abstractmethod
def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
    """Check current status of a workflow phase."""
```

**Parameters:**
- `phase` (WorkflowPhase): The phase to check

**Returns:** Current `PhaseStatus`

**Example:**
```python
def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
    # Check if phase log file exists and parse status
    log_file = self.experiment_path / f"{phase.phase_id}.log"
    if not log_file.exists():
        return PhaseStatus.PENDING
    # Parse log to determine status
    return PhaseStatus.RUNNING
```

#### scan_for_new_files()

```python
@abstractmethod
def scan_for_new_files(self) -> List[ObservedFile]:
    """Scan filesystem for newly created files."""
```

**Returns:** List of `ObservedFile` objects for new files since last scan

**Example:**
```python
def scan_for_new_files(self) -> List[ObservedFile]:
    new_files = []
    for file_path in self.experiment_path.rglob("*"):
        if file_path.is_file() and self._is_new_file(file_path):
            new_files.append(
                ObservedFile(
                    path=file_path,
                    classification=self.classify_file(file_path, self.fingerprint.workflow_config)
                )
            )
    return new_files
```

#### classify_file()

```python
@abstractmethod
def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
    """Classify a file based on path/name patterns."""
```

**Parameters:**
- `file_path` (Path): Path to the file
- `config` (Dict[str, Any]): Workflow configuration for pattern matching

**Returns:** `FileClassification` enum value (INPUT, OUTPUT, RESTART, CONFIG, LOG, FORCING, ANALYSIS, TEMPORARY, UNKNOWN)

**Example (from `example_esm_tools_watcher.py`):**
```python
def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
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
```

**Note:** Classification is based on path patterns and file extensions. The example shows ESM-Tools conventions.

#### extract_temporal_info()

```python
@abstractmethod
def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
    """Extract temporal information from filename."""
```

**Parameters:**
- `file_path` (Path): Path to the file

**Returns:** Dictionary with temporal metadata (year, month, date_range, etc.) or None

**Example:**
```python
def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
    # Extract from filename pattern like "echam6_201501.nc"
    match = re.search(r'(\d{4})(\d{2})', file_path.name)
    if match:
        return {
            "year": int(match.group(1)),
            "month": int(match.group(2))
        }
    return None
```

### Template Methods

#### discover_experiment()

```python
def discover_experiment(self) -> None:
    """Main discovery workflow (Template Method)."""
```

Orchestrates the discovery process:
1. Validate experiment path using `validate_experiment_path()`
2. Parse workflow configuration using `parse_workflow_config()`
3. Extract model components using `extract_model_components(config)`
4. Extract code version using `extract_code_version(config)`
5. Identify storage locations using `identify_storage_locations(config)`
6. Identify workflow phases using `identify_phases(config)`
7. Set `_discovered` flag to True

**Raises:**
- `ValueError`: If experiment path is invalid (when `validate_experiment_path()` returns False)

**Usage:**
```python
watcher = EsmToolsWatcher(experiment_path=Path("/work/experiments/PI_2284_r1"))
watcher.discover_experiment()
```

#### start_monitoring()

```python
def start_monitoring(self) -> None:
    """Start non-invasive monitoring."""
```

Sets up log watchers and filesystem observers. Must call `discover_experiment()` first.

**Usage:**
```python
watcher.discover_experiment()
watcher.start_monitoring()
```

#### poll_status()

```python
def poll_status(self) -> Dict[str, Any]:
    """Poll current status (called periodically)."""
```

**Returns:** Status summary dictionary with phase progress and file counts

**Algorithm (Template Method):**
1. Update phase statuses by calling `check_phase_status()` for each PENDING or RUNNING phase
2. Scan for new files by calling `scan_for_new_files()`
3. Parse log updates by calling `parse_log_updates()`
4. Process log updates (extract errors and warnings)
5. Return status summary with phase counts, file counts, and error counts

**Usage:**
```python
status = watcher.poll_status()
print(f"Total files: {status['total_files']}")
print(f"Errors: {status['errors']}")
print(f"Phase status: {status['phase_status']}")
```

#### extract_fingerprint()

```python
def extract_fingerprint(self) -> RunFingerprint:
    """Extract final fingerprint."""
```

**Returns:** Complete `RunFingerprint` ready for Tellus ingestion

**Usage:**
```python
fingerprint = watcher.extract_fingerprint()
fingerprint_dict = fingerprint.to_dict()
```

#### stop_monitoring()

```python
def stop_monitoring(self) -> None:
    """Stop monitoring and cleanup."""
```

**Usage:**
```python
watcher.stop_monitoring()
```

### Error Scanning Methods

#### scan_file_for_errors()

```python
def scan_file_for_errors(
    self,
    file_path: Path,
    component: Optional[str] = None,
    phase: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Scan a single file for errors using error fingerprinting system."""
```

**Parameters:**
- `file_path` (Path): Path to file to scan
- `component` (Optional[str]): Component name (e.g., "echam6", "fesom")
- `phase` (Optional[str]): Workflow phase name

**Returns:** List of detected error dictionaries

#### scan_observed_file_for_errors()

```python
def scan_observed_file_for_errors(self, observed_file: ObservedFile) -> None:
    """Scan an ObservedFile for errors and update its detected_errors field."""
```

**Parameters:**
- `observed_file` (ObservedFile): ObservedFile instance to scan

**Algorithm:**
1. Check if file was already scanned (`error_scanned` flag)
2. Resolve full path relative to experiment path
3. Verify file exists
4. Only scan LOG and OUTPUT files (skips other classifications)
5. Call `scan_file_for_errors()` with component and phase information
6. Update `detected_errors` field with results
7. Set `error_scanned` flag to True
8. Add critical errors (CRITICAL, FATAL, ERROR severity) to fingerprint error list

#### scan_all_files_for_errors()

```python
def scan_all_files_for_errors(self, force_rescan: bool = False) -> Dict[str, Any]:
    """Scan all observed files for errors."""
```

**Parameters:**
- `force_rescan` (bool): If True, rescan files that were already scanned

**Returns:** Summary dictionary with error counts

#### get_error_summary()

```python
def get_error_summary(self) -> Dict[str, Any]:
    """Get comprehensive error summary for this workflow."""
```

**Returns:** Dictionary with error statistics and details

### Hook Methods (Optional Overrides)

The following methods have default implementations that can be overridden:

- `setup_log_monitoring()`: Set up log file monitoring
- `cleanup_log_monitoring()`: Clean up log monitoring resources
- `setup_filesystem_monitoring()`: Set up filesystem monitoring
- `cleanup_filesystem_monitoring()`: Clean up filesystem monitoring
- `parse_log_updates()`: Parse new log entries since last poll
- `extract_model_components()`: Extract model component names from config
- `extract_code_version()`: Extract code version/commit information
- `extract_temporal_bounds()`: Extract simulation time bounds
- `validate_fingerprint()`: Validate fingerprint completeness
- `enrich_fingerprint()`: Add additional metadata

### Properties

#### fingerprint

```python
self.fingerprint -> RunFingerprint
```

Current run fingerprint object (always available after `__init__`)

## Factory Function

```{warning}
**DO NOT USE - Has Import Bugs**: The `create_watcher()` factory function has import bugs (lines 872-904 in workflow_watcher_interface.py). It tries to import modules `esm_tools_watcher` and `autosubmit_watcher` that don't exist. The actual example implementation is in `example_esm_tools_watcher.py`. **Always instantiate watcher classes directly instead.**
```

```python
def create_watcher(
    workflow_system: str,
    experiment_path: Path,
    **kwargs
) -> WorkflowWatcher:
    """
    Factory function to create workflow-specific watchers.

    WARNING: This function has import bugs and will fail with ImportError.
    Use direct instantiation instead.
    """
```

**Parameters:**
- `workflow_system` (str): Name of workflow system ("esm-tools" or "autosubmit")
- `experiment_path` (Path): Path to experiment
- `**kwargs`: Additional parameters

**Returns:** Concrete `WorkflowWatcher` instance

**Raises:**
- `ValueError`: If workflow_system is not recognized
- `ImportError`: Will fail because imported modules don't exist

**Correct Usage - Direct Instantiation:**
```python
# DON'T use factory function (will fail with ImportError):
# watcher = create_watcher("esm-tools", path)  # BROKEN!

# DO instantiate directly:
from pathlib import Path
from example_esm_tools_watcher import EsmToolsWatcher

watcher = EsmToolsWatcher(
    experiment_path=Path("/work/experiments/PI_2284_r1")
)
watcher.discover_experiment()
watcher.start_monitoring()
```

## See Also

- [Data Structures](data_structures.md)
- [Implementing Watchers](../guides/implementing_watchers.md)
