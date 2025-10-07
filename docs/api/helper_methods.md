# Helper Methods Reference

This document provides complete reference documentation for helper methods available in the WorkflowWatcher and ErrorScanner classes.

## WorkflowWatcher Helper Methods

These helper methods are available to all subclasses of `WorkflowWatcher`. They are implemented in the base class and can be used directly in your implementations.

### Private Helper Methods

#### _generate_run_id()

```python
def _generate_run_id(self) -> str:
    """
    Generate unique run ID.

    Returns
    -------
    str
        Unique run identifier in format: {experiment_name}_{uuid_hex}

    Example
    -------
    >>> watcher._generate_run_id()
    'PI_2284_r1_abc12345'
    """
```

Called automatically during `__init__()`. Generates a unique identifier for this observation run by combining the experiment directory name with a short UUID.

**Implementation:**
```python
import uuid
return f"{self.experiment_path.name}_{uuid.uuid4().hex[:8]}"
```

**Usage:**
- Automatically called during initialization
- Creates unique IDs for each observation session
- Useful for tracking multiple observation runs of the same experiment

---

#### _extract_experiment_id()

```python
def _extract_experiment_id(self) -> str:
    """
    Extract experiment ID from path (can be overridden).

    Returns
    -------
    str
        Experiment identifier

    Example
    -------
    >>> watcher._extract_experiment_id()
    'PI_2284_r1'
    """
```

Default implementation returns the experiment directory name. Override this if your workflow system uses a different experiment identification scheme.

**Default Implementation:**
```python
return self.experiment_path.name
```

**When to Override:**
- If experiment ID is stored in a config file
- If experiment ID follows a specific naming convention
- If ID needs to be extracted from a database

**Example Override:**
```python
def _extract_experiment_id(self) -> str:
    # Extract from config file instead of directory name
    config = self.parse_workflow_config()
    return config.get("experiment_id", self.experiment_path.name)
```

---

#### _update_phase_status()

```python
def _update_phase_status(
    self,
    phase: WorkflowPhase,
    new_status: PhaseStatus
) -> None:
    """
    Update phase status with timestamp logging.

    Parameters
    ----------
    phase : WorkflowPhase
        The phase to update
    new_status : PhaseStatus
        New status for the phase

    Notes
    -----
    - Automatically sets start_time when transitioning to RUNNING
    - Automatically sets end_time when transitioning to COMPLETED or FAILED
    - Logs status transitions at INFO level

    Example
    -------
    >>> phase = self.fingerprint.phases[0]
    >>> self._update_phase_status(phase, PhaseStatus.RUNNING)
    # Logs: Phase 'prepare' transitioned: PENDING -> RUNNING
    """
```

Call this method instead of directly setting `phase.status` to ensure proper timestamp tracking and logging.

**Automatic Timestamp Behavior:**
- `PENDING` → `RUNNING`: Sets `phase.start_time = datetime.now()`
- `RUNNING` → `COMPLETED`: Sets `phase.end_time = datetime.now()`
- `RUNNING` → `FAILED`: Sets `phase.end_time = datetime.now()`

**Example Usage:**
```python
def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
    new_status = self._determine_status_from_logs(phase)
    if new_status != phase.status:
        self._update_phase_status(phase, new_status)
    return new_status
```

---

#### _add_observed_file()

```python
def _add_observed_file(self, file_info: ObservedFile) -> None:
    """
    Add file to observation list with automatic deduplication.

    Parameters
    ----------
    file_info : ObservedFile
        File information to add

    Notes
    -----
    - Automatically checks if file is already in observed_files list
    - Skips duplicate files (based on path comparison)
    - Logs new file observations at DEBUG level

    Example
    -------
    >>> observed = ObservedFile(
    ...     path=Path("outdata/echam6/output.nc"),
    ...     classification=FileClassification.OUTPUT
    ... )
    >>> self._add_observed_file(observed)
    # Logs: Observed new file: outdata/echam6/output.nc
    """
```

**Deduplication Logic:**
- Compares `file_info.path` against all existing `observed_files`
- Only adds file if path is not already present
- Prevents duplicate entries from repeated scans

**Best Practice:**
Always use this method instead of directly appending to `self.fingerprint.observed_files` to ensure deduplication.

```python
# Good
for file_path in new_files:
    observed = ObservedFile(path=file_path, ...)
    self._add_observed_file(observed)

# Bad - may create duplicates
self.fingerprint.observed_files.append(observed)
```

---

#### _process_log_updates()

```python
def _process_log_updates(self, log_updates: List[Dict[str, Any]]) -> None:
    """
    Process log updates and update fingerprint metadata.

    Parameters
    ----------
    log_updates : List[Dict[str, Any]]
        List of log update dictionaries

    Notes
    -----
    Processes log entries and extracts:
    - Errors (key: "error") -> added to fingerprint.errors
    - Warnings (key: "warning") -> added to fingerprint.warnings

    Example
    -------
    >>> updates = [
    ...     {"error": "Out of memory in echam6"},
    ...     {"warning": "CFL condition approaching limit"},
    ...     {"info": "Timestep completed"}
    ... ]
    >>> self._process_log_updates(updates)
    # Adds 1 error and 1 warning to fingerprint
    """
```

**Expected Log Update Format:**
```python
{
    "error": str,      # Optional: error message
    "warning": str,    # Optional: warning message
    "timestamp": str,  # Optional: when event occurred
    "phase": str,      # Optional: which phase generated this
    # ... other fields ignored
}
```

**Usage with parse_log_updates():**
```python
def parse_log_updates(self) -> List[Dict[str, Any]]:
    """Hook: Parse new log entries."""
    updates = []
    # Parse log files...
    updates.append({"error": "Job failed"})
    return updates

# Called automatically by poll_status()
```

---

#### _get_status_summary()

```python
def _get_status_summary(self) -> Dict[str, Any]:
    """
    Get current monitoring status summary.

    Returns
    -------
    Dict[str, Any]
        Status summary with:
        - experiment_id: str
        - monitoring_duration: float (seconds)
        - phase_status: Dict[str, int] (counts by status)
        - file_counts: Dict[str, int] (counts by classification)
        - total_files: int
        - errors: int
        - warnings: int

    Example
    -------
    >>> summary = self._get_status_summary()
    >>> print(summary)
    {
        'experiment_id': 'PI_2284_r1',
        'monitoring_duration': 3600.5,
        'phase_status': {
            'PENDING': 0,
            'RUNNING': 1,
            'COMPLETED': 2,
            'FAILED': 0,
            'SKIPPED': 0
        },
        'file_counts': {
            'INPUT': 10,
            'OUTPUT': 45,
            'RESTART': 12,
            'LOG': 8,
            ...
        },
        'total_files': 75,
        'errors': 2,
        'warnings': 5
    }
    """
```

Called automatically by `poll_status()` to generate return value. Can also be called manually for status checks.

**Usage:**
```python
# Automatic (during poll)
status = watcher.poll_status()  # Calls _get_status_summary() internally

# Manual
summary = watcher._get_status_summary()
if summary['errors'] > 0:
    logger.warning(f"Detected {summary['errors']} errors")
```

---

#### _summarize_error_categories()

```python
def _summarize_error_categories(self) -> Dict[str, int]:
    """
    Summarize detected errors by category.

    Returns
    -------
    Dict[str, int]
        Dictionary mapping error categories to counts

    Example
    -------
    >>> categories = self._summarize_error_categories()
    >>> print(categories)
    {
        'out_of_memory': 2,
        'cfl_violation': 1,
        'model_crash': 1,
        'file_not_found': 3
    }
    """
```

Counts all errors across all observed files, grouping by `ErrorCategory.value`.

**Usage in Error Reporting:**
```python
def get_error_report(self):
    categories = self._summarize_error_categories()

    print("Error Summary by Category:")
    for category, count in sorted(categories.items()):
        print(f"  {category}: {count}")
```

---

### Public Properties

#### fingerprint

```python
self.fingerprint: RunFingerprint
```

The current run fingerprint object. Always available after `__init__()`.

**Available After:**
- `__init__()`: Empty fingerprint created
- `discover_experiment()`: Populated with phases, locations, config
- `poll_status()`: Updated with new files, phase statuses
- `extract_fingerprint()`: Finalized with temporal bounds

**Common Usage:**
```python
# Access phases
for phase in self.fingerprint.phases:
    print(f"{phase.name}: {phase.status}")

# Access observed files
for file in self.fingerprint.observed_files:
    if file.detected_errors:
        print(f"Errors in {file.path}")

# Access configuration
config = self.fingerprint.workflow_config
components = self.fingerprint.model_components
```

---

#### experiment_path

```python
self.experiment_path: Path
```

Path to the experiment directory. Set during `__init__()`.

---

#### config

```python
self.config: Dict[str, Any]
```

Keyword arguments passed to `__init__()`. Use for workflow-specific configuration.

**Example:**
```python
watcher = EsmToolsWatcher(
    experiment_path=path,
    poll_interval=300,
    enable_inotify=True
)

# Access in methods
if self.config.get("enable_inotify"):
    self.setup_filesystem_monitoring()
```

---

## ErrorScanner Helper Methods

### Protected Helper Methods

#### _match_patterns_in_lines()

```python
def _match_patterns_in_lines(
    self,
    file_path: Path,
    lines: List[str],
    component: Optional[str] = None,
    phase: Optional[str] = None
) -> List[ErrorMatch]:
    """
    Helper method to match patterns against lines of text.

    Parameters
    ----------
    file_path : Path
        Path to source file
    lines : List[str]
        Lines of text to scan
    component : Optional[str], optional
        Optional component name
    phase : Optional[str], optional
        Optional workflow phase

    Returns
    -------
    List[ErrorMatch]
        List of ErrorMatch objects for all pattern matches

    Notes
    -----
    - Iterates through all lines
    - Tests each line against all patterns (from patterns or get_default_patterns())
    - Extracts context lines before/after matches
    - Creates ErrorMatch objects with full metadata

    Example
    -------
    >>> def _scan_file_impl(self, file_path, component, phase):
    ...     with open(file_path) as f:
    ...         lines = f.readlines()
    ...     return self._match_patterns_in_lines(
    ...         file_path, lines, component, phase
    ...     )
    """
```

**Context Extraction:**
The method automatically extracts context lines based on `ErrorPattern.context_lines`:

```python
pattern = ErrorPattern(
    pattern=r"ERROR",
    context_lines=2,  # 2 lines before and after
    ...
)

# If error found at line 100, ErrorMatch will include:
# - context_before: lines[98:99]  (lines 98-99)
# - error_message: lines[99]       (line 100)
# - context_after: lines[100:101]  (lines 101-102)
```

**Best Practice:**
Most scanner implementations should use this helper method for consistency:

```python
class MyScanner(ErrorScanner):
    def _scan_file_impl(self, file_path, component, phase):
        # Read file
        with open(file_path, encoding=self.encoding, errors=self.errors) as f:
            lines = f.readlines()

        # Use helper for pattern matching
        return self._match_patterns_in_lines(
            file_path, lines, component, phase
        )
```

---

### Public Properties

#### patterns

```python
self.patterns: List[ErrorPattern]
```

List of error patterns to match. Set during `__init__()` or defaults to `get_default_patterns()`.

---

#### max_file_size_bytes

```python
self.max_file_size_bytes: int
```

Maximum file size to scan in bytes. Files exceeding this are skipped with a warning.

**Default:** 100 MB (104,857,600 bytes)

**Configuration:**
```python
scanner = MyScanner(max_file_size_mb=50.0)  # 50 MB limit
```

---

#### encoding

```python
self.encoding: str
```

File encoding to use when reading files.

**Default:** "utf-8"

---

#### errors

```python
self.errors: str
```

How to handle encoding errors. Passed to Python's `open()` function.

**Options:**
- `"strict"`: Raise exception on encoding errors (default Python behavior)
- `"replace"`: Replace invalid bytes with replacement character (�)
- `"ignore"`: Ignore invalid bytes

**Default:** "replace"

---

## See Also

- [WorkflowWatcher API Reference](workflow_watcher.md)
- [Error Fingerprints API Reference](error_fingerprints.md)
- [Implementing Custom Watchers](../guides/implementing_watchers.md)
- [Error Detection Guide](../guides/error_detection.md)
