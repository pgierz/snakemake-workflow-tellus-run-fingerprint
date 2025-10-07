# Error Fingerprints API Reference

API reference for the error detection and fingerprinting system.

## Module: error_fingerprints

### Classes

#### ErrorSeverity (Enum)

```python
class ErrorSeverity(Enum):
    DEBUG = auto()
    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CRITICAL = auto()
    FATAL = auto()
```

Severity levels for detected errors.

#### ErrorCategory (Enum)

```python
class ErrorCategory(Enum):
    # System errors
    OUT_OF_MEMORY = "out_of_memory"
    OUT_OF_DISK_SPACE = "out_of_disk_space"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"

    # Workflow errors
    JOB_FAILED = "job_failed"
    DEPENDENCY_MISSING = "dependency_missing"
    CONFIGURATION_ERROR = "configuration_error"

    # Model errors
    MODEL_CRASH = "model_crash"
    NUMERICAL_INSTABILITY = "numerical_instability"
    CONVERGENCE_FAILURE = "convergence_failure"
    CFL_VIOLATION = "cfl_violation"

    # Data errors
    FILE_NOT_FOUND = "file_not_found"
    CORRUPT_FILE = "corrupt_file"
    INVALID_DATA = "invalid_data"
    MISSING_VARIABLE = "missing_variable"

    # Generic
    UNKNOWN = "unknown"
    CUSTOM = "custom"
```

Categories of errors that can be detected.

### Data Classes

#### ErrorMatch

```python
@dataclass
class ErrorMatch:
    file_path: Path
    line_number: Optional[int] = None
    timestamp: Optional[datetime] = None
    severity: ErrorSeverity = ErrorSeverity.ERROR
    category: ErrorCategory = ErrorCategory.UNKNOWN
    matched_pattern: Optional[str] = None
    error_message: str = ""
    context_before: List[str] = field(default_factory=list)
    context_after: List[str] = field(default_factory=list)
    component: Optional[str] = None
    phase: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
```

Represents a single detected error instance.

**Methods:**

- `to_dict() -> Dict[str, Any]`: Serialize to dictionary
- `__str__() -> str`: Human-readable string representation

**Example:**
```python
error = ErrorMatch(
    file_path=Path("log.txt"),
    line_number=42,
    severity=ErrorSeverity.ERROR,
    category=ErrorCategory.CFL_VIOLATION,
    error_message="CFL condition violated",
    component="echam6"
)
```

#### ErrorPattern

```python
@dataclass
class ErrorPattern:
    pattern: str
    severity: ErrorSeverity
    category: ErrorCategory
    description: str = ""
    context_lines: int = 2
    is_regex: bool = True
    case_sensitive: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
```

Defines a pattern to match against file content.

**Methods:**

- `matches(line: str) -> bool`: Check if line matches this pattern

**Example:**
```python
pattern = ErrorPattern(
    pattern=r"ERROR.*timeout",
    severity=ErrorSeverity.ERROR,
    category=ErrorCategory.TIMEOUT,
    description="Timeout error detected",
    context_lines=3,  # Capture 3 lines before and after match (default: 2)
    is_regex=True,
    case_sensitive=False
)
```

**Context Extraction:** When a pattern matches, the `_match_patterns_in_lines()` helper extracts:
- `context_before`: Lines from `max(0, line_num - context_lines - 1)` to `line_num - 1`
- `context_after`: Lines from `line_num` to `min(len(lines), line_num + context_lines)`

### Abstract Base Class

#### ErrorScanner

```python
class ErrorScanner(ABC):
    def __init__(
        self,
        patterns: Optional[List[ErrorPattern]] = None,
        max_file_size_mb: float = 100.0,
        encoding: str = "utf-8",
        errors: str = "replace"
    )
```

Abstract base class for error detection in files.

**Abstract Methods:**

##### can_scan()

```python
@abstractmethod
def can_scan(self, file_path: Path) -> bool:
    """Check if this scanner can handle the given file."""
```

**Parameters:**
- `file_path` (Path): Path to file

**Returns:** True if scanner can process the file

##### get_default_patterns()

```python
@abstractmethod
def get_default_patterns(self) -> List[ErrorPattern]:
    """Get default error patterns for this scanner type."""
```

**Returns:** List of ErrorPattern objects

**Methods:**

##### scan_file()

```python
def scan_file(
    self,
    file_path: Path,
    component: Optional[str] = None,
    phase: Optional[str] = None
) -> List[ErrorMatch]:
    """Scan a file for errors."""
```

**Parameters:**
- `file_path` (Path): Path to file to scan
- `component` (Optional[str]): Component name
- `phase` (Optional[str]): Workflow phase

**Returns:** List of detected ErrorMatch objects

**Example Implementation:**
```python
class MyScanner(ErrorScanner):
    def can_scan(self, file_path: Path) -> bool:
        return file_path.suffix == ".log"

    def get_default_patterns(self) -> List[ErrorPattern]:
        return [
            ErrorPattern(
                pattern=r"ERROR",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.UNKNOWN
            )
        ]

    def _scan_file_impl(self, file_path, component, phase):
        with open(file_path) as f:
            lines = f.readlines()
        return self._match_patterns_in_lines(
            file_path, lines, component, phase
        )
```

### Concrete Scanner Implementations

#### LogFileErrorScanner

Scans generic log files (`.log`, `.out`, `.err`).

**Default Patterns:**
- ERROR, FATAL, CRITICAL, WARNING keywords
- Out of memory errors
- Disk space errors
- Permission errors
- File not found errors
- Timeout errors

#### StderrErrorScanner

Specialized scanner for stderr output files. Inherits from `LogFileErrorScanner`.

#### ModelLogErrorScanner

Scanner for climate model logs with model-specific patterns.

**Additional Patterns:**
- CFL condition violations
- Numerical instabilities
- Segmentation faults
- Floating point exceptions
- NaN detection
- Missing variables

### Registry

#### ErrorScannerRegistry

```python
class ErrorScannerRegistry:
    def register(self, scanner: ErrorScanner) -> None:
        """Register a new error scanner."""

    def get_scanner(self, file_path: Path) -> Optional[ErrorScanner]:
        """Get appropriate scanner for a file."""

    def scan_file(
        self,
        file_path: Path,
        component: Optional[str] = None,
        phase: Optional[str] = None
    ) -> List[ErrorMatch]:
        """Scan a file using appropriate scanner."""
```

Global registry for managing error scanner implementations.

### Convenience Functions

#### scan_for_errors()

```python
def scan_for_errors(
    file_path: Path,
    component: Optional[str] = None,
    phase: Optional[str] = None
) -> List[ErrorMatch]:
    """
    Scan a file for errors using the global scanner registry.
    """
```

**Parameters:**
- `file_path` (Path): Path to file to scan
- `component` (Optional[str]): Component name
- `phase` (Optional[str]): Workflow phase

**Returns:** List of detected ErrorMatch objects

**Example:**
```python
from error_fingerprints import scan_for_errors
from pathlib import Path

errors = scan_for_errors(
    Path("/path/to/log.txt"),
    component="echam6",
    phase="compute"
)

for error in errors:
    print(f"{error.severity.name}: {error.error_message}")
```

#### register_custom_scanner()

```python
def register_custom_scanner(scanner: ErrorScanner) -> None:
    """
    Register a custom error scanner with the global registry.
    """
```

**Parameters:**
- `scanner` (ErrorScanner): ErrorScanner instance to register

**Example:**
```python
from error_fingerprints import register_custom_scanner

scanner = MyCustomScanner()
register_custom_scanner(scanner)

# Now automatically used by scan_for_errors()
```

## Module: esm_tools_error_patterns

ESM-Tools and climate model specific error scanners.

### Scanners

#### EsmToolsWorkflowErrorScanner

Detects ESM-Tools workflow-level errors.

**Patterns:**
- ESM-Tools configuration errors
- SLURM job failures
- Missing dependencies
- Workflow state corruption

#### Echam6ErrorScanner

Detects ECHAM6 atmosphere model errors.

**Patterns:**
- Model aborts
- Timestep issues
- Physics errors
- SST errors
- Missing forcing
- Negative moisture
- Unrealistic state variables

#### FesomErrorScanner

Detects FESOM ocean model errors.

**Patterns:**
- Model crashes
- CFL violations
- Mesh/grid errors
- Ocean variable instabilities
- Negative salinity
- Sea ice errors

#### OifsErrorScanner

Detects OpenIFS atmosphere model errors.

**Patterns:**
- IFS aborts
- Spectral transform errors
- Dynamics instabilities
- GRIB file errors

#### RecomErrorScanner

Detects RECOM biogeochemistry model errors.

**Patterns:**
- Model errors
- Negative concentrations
- Conservation violations

### Registration

```python
def register_esm_tools_scanners() -> None:
    """Register all ESM-Tools specific error scanners."""
```

Called automatically on module import.

## See Also

- [Error Detection Guide](../guides/error_detection.md)
- [WorkflowWatcher API](workflow_watcher.md)
- [Implementing Custom Watchers](../guides/implementing_watchers.md)
