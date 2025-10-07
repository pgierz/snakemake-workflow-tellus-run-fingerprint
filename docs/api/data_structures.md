# Data Structures API Reference

Core data structures used in the fingerprinting workflow.

## RunFingerprint

Complete snapshot of a workflow run.

```python
@dataclass
class RunFingerprint:
    """Complete fingerprint of a workflow run."""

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

    # Tellus Integration
    simulation_entity_id: Optional[str] = None
    workflow_entity_id: Optional[str] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
```

**Attributes:**

**Identity:**
- `run_id` (str): Unique run identifier (auto-generated)
- `workflow_system` (str): Name of workflow system (e.g., "esm-tools")
- `experiment_id` (str): Experiment identifier

**Temporal:**
- `observation_start` (datetime): When observation started
- `observation_end` (Optional[datetime]): When observation ended
- `simulation_start_date` (Optional[str]): Simulation start date (ISO format or CF convention)
- `simulation_end_date` (Optional[str]): Simulation end date

**Structure:**
- `phases` (List[WorkflowPhase]): Identified workflow phases
- `observed_files` (List[ObservedFile]): All observed files
- `locations` (List[LocationMapping]): Tellus location mappings

**Provenance:**
- `workflow_config` (Dict[str, Any]): Parsed workflow configuration
- `model_components` (List[str]): Model component names
- `code_version` (Optional[str]): Code version/commit

**Tellus Integration:**
- `simulation_entity_id` (Optional[str]): Tellus simulation entity ID
- `workflow_entity_id` (Optional[str]): Tellus workflow entity ID

**Metadata:**
- `metadata` (Dict[str, Any]): Additional metadata
- `errors` (List[str]): Detected errors
- `warnings` (List[str]): Detected warnings

**Methods:**

### to_dict()

```python
def to_dict(self) -> Dict[str, Any]:
    """Serialize to dictionary for JSON/YAML export."""
```

Converts the RunFingerprint to a dictionary with proper serialization of datetime objects and enums.

**Example:**
```python
fingerprint = RunFingerprint(
    run_id="PI_2284_r1_abc12345",
    workflow_system="esm-tools",
    experiment_id="PI_2284_r1",
    observation_start=datetime.now()
)

# Export to dictionary
data = fingerprint.to_dict()

# Save as YAML
import yaml
with open("fingerprint.yaml", "w") as f:
    yaml.dump(data, f)

# Save as JSON
import json
with open("fingerprint.json", "w") as f:
    json.dump(data, f, indent=2)
```

## WorkflowPhase

Represents a phase in the workflow lifecycle.

```python
@dataclass
class WorkflowPhase:
    """Represents a single phase of workflow execution."""

    phase_id: str
    name: str
    status: PhaseStatus = PhaseStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    dependencies: List[str] = field(default_factory=list)
    log_files: List[Path] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
```

**Attributes:**
- `phase_id` (str): Phase identifier (e.g., "prepare", "compute", "cleanup")
- `name` (str): Human-readable name
- `status` (PhaseStatus): Current status (PENDING, RUNNING, COMPLETED, FAILED, SKIPPED)
- `start_time` (Optional[datetime]): When phase started
- `end_time` (Optional[datetime]): When phase ended
- `dependencies` (List[str]): List of phase IDs this phase depends on
- `log_files` (List[Path]): Paths to log files for this phase
- `metadata` (Dict[str, Any]): Additional phase metadata

**Example:**
```python
phase = WorkflowPhase(
    phase_id="compute",
    name="Main model computation phase",
    status=PhaseStatus.COMPLETED,
    start_time=datetime(2025, 10, 1, 10, 0),
    end_time=datetime(2025, 10, 1, 14, 30),
    dependencies=["prepare"],
    log_files=[Path("logs/compute_echam6.log"), Path("logs/compute_fesom.log")],
    metadata={"walltime": "4h 30m", "nodes": 8}
)
```

## ObservedFile

Metadata about an observed file.

```python
@dataclass
class ObservedFile:
    """Represents a file observed during workflow execution."""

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

**Attributes:**
- `path` (Path): File path (relative or absolute)
- `classification` (FileClassification): File classification (INPUT, OUTPUT, RESTART, CONFIG, LOG, etc.)
- `component` (Optional[str]): Model component name (e.g., "echam6", "fesom", "mpiom")
- `size_bytes` (Optional[int]): File size in bytes
- `checksum` (Optional[str]): File checksum
- `temporal_info` (Optional[Dict]): Temporal metadata (year, month, date range)
- `metadata` (Dict[str, Any]): Additional file metadata
- `created_by_phase` (Optional[str]): Workflow phase that created this file
- `location_name` (Optional[str]): Maps to Tellus LocationEntity
- `detected_errors` (List[Dict[str, Any]]): Error fingerprints detected in this file
- `error_scanned` (bool): Whether file has been scanned for errors

**Example:**
```python
observed_file = ObservedFile(
    path=Path("outdata/echam6/echam6_201501.nc"),
    classification=FileClassification.OUTPUT,
    component="echam6",
    size_bytes=1024000,
    temporal_info={
        "year": 2015,
        "month": 1,
        "date_range": "2015-01-01 to 2015-01-31"
    },
    checksum="sha256:abc123...",
    created_by_phase="compute",
    location_name="outdata",
    detected_errors=[],
    error_scanned=True
)
```

## LocationMapping

Maps workflow paths to Tellus LocationEntity references.

```python
@dataclass
class LocationMapping:
    """Maps workflow paths to Tellus LocationEntity references."""

    location_name: str
    protocol: str  # file, sftp, ssh, s3, etc.
    base_path: Path
    host: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
```

**Attributes:**
- `location_name` (str): Logical location name (e.g., "outdata", "restart")
- `protocol` (str): Protocol type (e.g., "file", "sftp", "ssh", "s3")
- `base_path` (Path): Base filesystem path
- `host` (Optional[str]): Hostname for remote locations
- `metadata` (Dict[str, Any]): Additional location metadata

**Example:**
```python
# Local filesystem location
location_mapping = LocationMapping(
    location_name="outdata",
    protocol="file",
    base_path=Path("/work/experiments/PI_2284_r1/outdata"),
    host=None,
    metadata={
        "total_size_gb": 150.5,
        "file_count": 1234
    }
)

# Remote location
remote_location = LocationMapping(
    location_name="archive",
    protocol="sftp",
    base_path=Path("/archive/experiments/PI_2284_r1"),
    host="archive.hpc.example.com",
    metadata={"archived_date": "2025-10-01"}
)
```

## Enumerations

### PhaseStatus

```python
class PhaseStatus(Enum):
    """Status of a workflow phase."""
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    SKIPPED = auto()
```

**Values:**
- `PENDING`: Phase has not started yet
- `RUNNING`: Phase is currently executing
- `COMPLETED`: Phase finished successfully
- `FAILED`: Phase failed with errors
- `SKIPPED`: Phase was skipped

### FileClassification

```python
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
```

**Values:**
- `INPUT`: Input data files
- `OUTPUT`: Model output files
- `RESTART`: Restart/checkpoint files
- `CONFIG`: Configuration files
- `LOG`: Log files
- `FORCING`: Forcing data
- `ANALYSIS`: Analysis/diagnostic files
- `TEMPORARY`: Temporary files
- `UNKNOWN`: Unknown or unclassified files

## See Also

- [WorkflowWatcher API](workflow_watcher.md)
- [Polling Daemon API](polling_daemon.md)
