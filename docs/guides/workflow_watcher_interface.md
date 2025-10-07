# Workflow Watcher Interface

The `WorkflowWatcher` abstract base class defines the interface for all workflow observation systems.

## Class Hierarchy

```
WorkflowWatcher (ABC)
├── EsmToolsWatcher (in example_esm_tools_watcher.py)
├── AutosubmitWatcher (not yet implemented)
└── YourCustomWatcher (implement your own)
```

**Note:** The reference implementation is in `example_esm_tools_watcher.py`, which demonstrates all required methods.

## Template Methods

These methods are implemented in the base class and orchestrate the workflow observation process. You typically don't need to override these:

### Discovery and Setup

```python
def discover_experiment(self) -> None:
    """
    Discover and parse experiment configuration.

    Orchestrates system-specific discovery using abstract methods.
    """

def start_monitoring(self) -> None:
    """
    Start non-invasive monitoring.

    Sets up log watchers and filesystem observers.
    """

def stop_monitoring(self) -> None:
    """
    Stop monitoring and cleanup.

    Cleans up monitoring resources.
    """
```

### Polling and Observation

```python
def poll_status(self) -> Dict[str, Any]:
    """
    Poll current status (called periodically).

    Returns status summary with phase progress and file counts.
    """

def extract_fingerprint(self) -> RunFingerprint:
    """
    Extract final fingerprint.

    Returns complete RunFingerprint ready for Tellus ingestion.
    """
```

## Abstract Methods (Required)

You **must** implement all 9 of these abstract methods in your custom watcher:

### Basic Configuration (3 methods)

```python
@abstractmethod
def get_workflow_system_name(self) -> str:
    """
    Return the name of the workflow system.

    Examples: "esm-tools", "autosubmit", "snakemake"

    Returns:
        str: Workflow system name
    """

@abstractmethod
def validate_experiment_path(self) -> bool:
    """
    Validate that the experiment path contains a valid workflow.

    Check for expected directory structure, configuration files, etc.

    Returns:
        bool: True if path contains expected structure/files
    """

@abstractmethod
def parse_workflow_config(self) -> Dict[str, Any]:
    """
    Parse workflow configuration files.

    Parse YAML, INI, JSON, or other config formats specific to your
    workflow system.

    Returns:
        Dict[str, Any]: Dictionary with parsed configuration
    """
```

### Workflow Structure (2 methods)

```python
@abstractmethod
def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
    """
    Identify workflow phases from configuration.

    Args:
        config: Parsed workflow configuration

    Returns:
        List[WorkflowPhase]: List of workflow phases with dependencies
    """

@abstractmethod
def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
    """
    Identify storage locations referenced by the workflow.

    Args:
        config: Parsed workflow configuration

    Returns:
        List[LocationMapping]: List of storage locations (local, remote, archive)
    """
```

### Runtime Monitoring (2 methods)

```python
@abstractmethod
def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
    """
    Check current status of a workflow phase.

    Examine log files, marker files, database entries, or other indicators
    to determine if a phase is pending, running, completed, or failed.

    Args:
        phase: The phase to check

    Returns:
        PhaseStatus: Current status (PENDING, RUNNING, COMPLETED, FAILED, SKIPPED)
    """

@abstractmethod
def scan_for_new_files(self) -> List[ObservedFile]:
    """
    Scan filesystem for newly created files.

    Track modification times to detect files created since last scan.

    Returns:
        List[ObservedFile]: List of newly observed files
    """
```

### File Analysis (2 methods)

```python
@abstractmethod
def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
    """
    Classify a file based on path/name patterns.

    Determine whether file is input, output, restart, config, log, etc.

    Args:
        file_path: Path to the file
        config: Workflow configuration for pattern matching

    Returns:
        FileClassification: Classification enum value (INPUT, OUTPUT, RESTART, etc.)
    """

@abstractmethod
def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
    """
    Extract temporal information from filename.

    Parse dates, year/month, or date ranges from filename patterns.

    Args:
        file_path: Path to the file

    Returns:
        Optional[Dict[str, Any]]: Dictionary with temporal metadata or None

    Example return value:
        {
            "format": "daily",
            "year": 2020,
            "month": 1,
            "day": 15,
            "date": "2020-01-15"
        }
    """
```

## Hook Methods (Optional)

These methods have default implementations but can be overridden for system-specific behavior:

### Monitoring Hooks

```python
def setup_log_monitoring(self) -> None:
    """Set up log file monitoring (e.g., tail -f, named pipes)."""

def cleanup_log_monitoring(self) -> None:
    """Clean up log monitoring resources."""

def setup_filesystem_monitoring(self) -> None:
    """Set up filesystem monitoring (e.g., inotify, watchdog)."""

def cleanup_filesystem_monitoring(self) -> None:
    """Clean up filesystem monitoring resources."""

def parse_log_updates(self) -> List[Dict[str, Any]]:
    """
    Parse new log entries since last poll.

    Returns:
        List[Dict[str, Any]]: List of log event dictionaries
    """
```

### Metadata Extraction Hooks

```python
def extract_model_components(self, config: Dict[str, Any]) -> List[str]:
    """
    Extract model component names from config.

    Returns:
        List[str]: Component names (e.g., ["echam6", "fesom", "jsbach"])
    """

def extract_code_version(self, config: Dict[str, Any]) -> Optional[str]:
    """
    Extract code version/commit information.

    Returns:
        Optional[str]: Version string or None
    """

def extract_temporal_bounds(self) -> Dict[str, Optional[str]]:
    """
    Extract simulation time bounds from observed files.

    Returns:
        Dict[str, Optional[str]]: Dictionary with "start" and "end" ISO dates
    """
```

### Validation and Enrichment Hooks

```python
def validate_fingerprint(self) -> None:
    """
    Validate fingerprint completeness and consistency.

    Add validation errors/warnings to fingerprint.errors/warnings.
    """

def enrich_fingerprint(self) -> None:
    """
    Add additional metadata or computed fields.

    Example: Calculate total data volume, file counts by type, etc.
    """
```

## Data Structures

### WorkflowPhase

```python
@dataclass
class WorkflowPhase:
    phase_id: str
    name: str
    status: PhaseStatus = PhaseStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    dependencies: List[str] = field(default_factory=list)
    log_files: List[Path] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
```

### ObservedFile

```python
@dataclass
class ObservedFile:
    path: Path
    classification: FileClassification
    component: Optional[str] = None
    size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    temporal_info: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_by_phase: Optional[str] = None
    location_name: Optional[str] = None
    detected_errors: List[Dict[str, Any]] = field(default_factory=list)
    error_scanned: bool = False
```

### LocationMapping

```python
@dataclass
class LocationMapping:
    location_name: str
    protocol: str  # file, sftp, ssh, s3, etc.
    base_path: Path
    host: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
```

### RunFingerprint

```python
@dataclass
class RunFingerprint:
    # Identity
    run_id: str
    workflow_system: str
    experiment_id: str

    # Temporal
    observation_start: datetime
    observation_end: Optional[datetime] = None
    simulation_start_date: Optional[str] = None
    simulation_end_date: Optional[str] = None

    # Structure
    phases: List[WorkflowPhase] = field(default_factory=list)
    observed_files: List[ObservedFile] = field(default_factory=list)
    locations: List[LocationMapping] = field(default_factory=list)

    # Provenance
    workflow_config: Dict[str, Any] = field(default_factory=dict)
    model_components: List[str] = field(default_factory=list)
    code_version: Optional[str] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
```

## Enums

### PhaseStatus

```python
class PhaseStatus(Enum):
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    SKIPPED = auto()
```

### FileClassification

```python
class FileClassification(Enum):
    INPUT = auto()
    OUTPUT = auto()
    RESTART = auto()
    CONFIG = auto()
    LOG = auto()
    FORCING = auto()
    ANALYSIS = auto()
    TEMPORARY = auto()
    UNKNOWN = auto()
```

## Factory Function (Has Known Bugs)

**Warning:** The `create_watcher()` factory function in `workflow_watcher_interface.py` has import bugs (lines 810-814). It tries to import modules that don't exist.

```python
# DON'T use this - has import bugs
def create_watcher(workflow_system: str, experiment_path: Path, **kwargs) -> WorkflowWatcher:
    if workflow_system == "esm-tools":
        from esm_tools_watcher import EsmToolsWatcher  # Module doesn't exist!
        return EsmToolsWatcher(experiment_path, **kwargs)
    # ...
```

**Workaround:** Instantiate watcher classes directly:

```python
from example_esm_tools_watcher import EsmToolsWatcher

watcher = EsmToolsWatcher(experiment_path=Path('/path/to/experiment'))
```

## Complete Example

See `example_esm_tools_watcher.py` for a complete, working implementation that demonstrates:
- All 9 required abstract methods
- Several optional hook methods
- Real-world workflow patterns
- File scanning and classification
- Log parsing
- Error handling

## See Also

- [Implementing Custom Watchers](implementing_watchers.md) - Step-by-step implementation guide
- `example_esm_tools_watcher.py` - Complete reference implementation
- `workflow_watcher_interface.py` - Source code with detailed docstrings
