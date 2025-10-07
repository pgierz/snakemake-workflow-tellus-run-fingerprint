# Error Detection and Fingerprinting

The fingerprinting workflow includes a comprehensive error detection system that scans log files, stderr outputs, and model logs for errors, warnings, and anomalies.

## Overview

Error detection works by:
1. **Pattern Matching**: Regex patterns detect known error signatures
2. **File Type Detection**: Different scanners for different file types (registered in priority order)
3. **Model-Specific Patterns**: Specialized patterns for ECHAM6, FESOM, OpenIFS, etc.
4. **Severity Classification**: Errors categorized by severity (DEBUG, INFO, WARNING, ERROR, CRITICAL, FATAL)
5. **Category Classification**: Errors grouped by type (OOM, timeout, numerical instability, etc.)

### Error Scanning Algorithm

The error scanner follows this algorithm (from `ErrorScanner.scan_file()` in `error_fingerprints.py`):
1. Check if scanner can handle the file using `can_scan()`
2. Verify file exists
3. Check file size against `max_file_size_bytes` limit (default: 100 MB)
4. Call `_scan_file_impl()` to perform actual scanning
5. Return list of `ErrorMatch` objects

For pattern-based scanners using `_match_patterns_in_lines()`:
1. Iterate through each line of the file
2. For each line, check against all error patterns
3. When a pattern matches, extract context lines (before and after)
4. Create an `ErrorMatch` object with location, severity, category, and context
5. Continue scanning remaining lines (does not stop at first match)

## Architecture

### ErrorScanner Base Class

All error scanners inherit from the abstract `ErrorScanner` class:

```python
from error_fingerprints import ErrorScanner, ErrorPattern, ErrorSeverity, ErrorCategory

class MyModelErrorScanner(ErrorScanner):
    def can_scan(self, file_path: Path) -> bool:
        """Check if this scanner can handle the file."""
        return "mymodel" in file_path.name.lower()

    def get_default_patterns(self) -> List[ErrorPattern]:
        """Define error patterns to match."""
        return [
            ErrorPattern(
                pattern=r"FATAL ERROR",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="Model fatal error"
            )
        ]
```

### Error Categories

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
```

## Built-in Scanners

### Generic Scanners

#### LogFileErrorScanner
Scans generic log files (`.log`, `.out`, `.err`) for:
- ERROR, FATAL, CRITICAL keywords
- Out of memory errors
- Disk space errors
- Permission errors
- File not found errors
- Timeout errors

#### StderrErrorScanner
Specialized scanner for stderr output files.

#### ModelLogErrorScanner
Scanner for climate model logs with model-specific patterns:
- CFL condition violations
- Numerical instabilities
- Segmentation faults
- Floating point exceptions
- NaN detection
- Missing variables

### ESM-Tools Specific Scanners

Located in `esm_tools_error_patterns.py`:

#### EsmToolsWorkflowErrorScanner
ESM-Tools workflow errors:
- Configuration errors
- Job scheduling failures (SLURM)
- Missing dependencies (namelists, forcing, restart files)
- Workflow state corruption

#### Echam6ErrorScanner
ECHAM6 atmosphere model errors:
- Model aborts
- Timestep issues
- Physics parameterization errors
- SST boundary condition errors
- Missing forcing data
- Negative moisture values
- Unrealistic state variables

#### FesomErrorScanner
FESOM ocean model errors:
- Model crashes
- CFL violations
- Mesh/grid errors
- Numerical instabilities in ocean variables
- Negative salinity
- Sea ice component errors

#### OifsErrorScanner
OpenIFS atmosphere model errors:
- IFS abort messages
- Spectral transform errors
- Dynamics instabilities
- GRIB file errors

#### RecomErrorScanner
RECOM biogeochemistry model errors:
- Model errors
- Negative tracer concentrations
- Conservation violations

## Usage

### Automatic Error Scanning

```{warning}
**Factory Function Not Working**: The `create_watcher()` factory function has import bugs and will not work currently. You need to implement a concrete watcher class directly. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md).
```

The workflow can automatically scan log and output files during polling (once watcher implementation is complete):

```python
from workflow_watcher_interface import WorkflowWatcher

# Note: You need to implement a concrete watcher class
# The factory function create_watcher() does not work currently
# Example shown for illustration only

class MyWatcher(WorkflowWatcher):
    # Implement all abstract methods
    pass

watcher = MyWatcher(experiment_path)
watcher.discover_experiment()

# Start monitoring (includes automatic error scanning)
watcher.start_monitoring()
watcher.poll_status()

# Scan all observed files for errors
error_summary = watcher.scan_all_files_for_errors()
print(error_summary)
# {
#     "total_files": 150,
#     "files_scanned": 25,
#     "files_with_errors": 3,
#     "total_errors": 8,
#     "error_categories": {"out_of_memory": 2, "cfl_violation": 1, ...}
# }
```

### Manual Error Scanning

Scan a specific file:

```python
from error_fingerprints import scan_for_errors

errors = scan_for_errors(
    Path("/path/to/log/file.log"),
    component="echam6",
    phase="compute"
)

for error in errors:
    print(f"{error.severity.name}: {error.error_message}")
    print(f"  Category: {error.category.value}")
    print(f"  Location: {error.file_path}:{error.line_number}")
```

### Get Error Summary

```python
# Get comprehensive error summary
summary = watcher.get_error_summary()
print(summary)
# {
#     "total_errors": 5,
#     "total_warnings": 12,
#     "files_with_errors": 3,
#     "error_categories": {"cfl_violation": 2, "out_of_memory": 1, ...},
#     "critical_errors": ["FATAL: CFL violation in echam6_log.txt", ...]
# }
```

### Access Errors in ObservedFile

Each observed file tracks its detected errors:

```python
for observed_file in watcher.fingerprint.observed_files:
    if observed_file.detected_errors:
        print(f"\nFile: {observed_file.path}")
        print(f"Errors: {len(observed_file.detected_errors)}")
        for error in observed_file.detected_errors:
            print(f"  - {error['severity']}: {error['error_message']}")
```

### Export Fingerprint with Errors

```python
import json

# Export fingerprint including all error information
fingerprint_dict = watcher.fingerprint.to_dict()

# Contains:
# - fingerprint_dict['errors']: List of critical errors
# - fingerprint_dict['warnings']: List of warnings
# - fingerprint_dict['observed_files'][i]['detected_errors']: Per-file errors

with open("fingerprint_with_errors.json", "w") as f:
    json.dump(fingerprint_dict, f, indent=2)
```

## Creating Custom Error Scanners

### Step 1: Define Error Patterns

```python
from error_fingerprints import ErrorScanner, ErrorPattern, ErrorSeverity, ErrorCategory
from pathlib import Path
from typing import List, Optional

class MyModelErrorScanner(ErrorScanner):
    def can_scan(self, file_path: Path) -> bool:
        """Check if this scanner handles this file type."""
        return "mymodel" in file_path.name.lower()

    def get_default_patterns(self) -> List[ErrorPattern]:
        """Define error patterns."""
        return [
            ErrorPattern(
                pattern=r"MODEL_CRASH",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="Model crash detected",
                context_lines=5  # Include 5 lines before/after (default: 2)
            ),
            ErrorPattern(
                pattern=r"timestep too small",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CFL_VIOLATION,
                description="Timestep CFL violation"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Implementation of file scanning logic."""
        with open(file_path, 'r') as f:
            lines = f.readlines()

        # Use built-in pattern matching
        return self._match_patterns_in_lines(
            file_path, lines, component, phase
        )
```

### Step 2: Register Scanner

```python
from error_fingerprints import register_custom_scanner

# Register globally with the default registry
register_custom_scanner(MyModelErrorScanner())
```

**Scanner Priority:** Scanners are checked in registration order. The first scanner whose `can_scan()` returns True is used. Default registration order (in `ErrorScannerRegistry._register_default_scanners()`):
1. `ModelLogErrorScanner` - Climate model logs (echam, fesom, mpiom, jsbach, oifs, nemo)
2. `StderrErrorScanner` - stderr files
3. `LogFileErrorScanner` - Generic log files (fallback)

Custom scanners are registered after these, so register model-specific scanners early for priority.

### Step 3: Use Automatically

Once registered, the scanner is automatically used:

```python
errors = scan_for_errors(Path("mymodel_log.txt"))
# Uses MyModelErrorScanner automatically
```

## Advanced Features

### Custom Pattern Matching

For more complex logic beyond regex:

```python
class AdvancedErrorScanner(ErrorScanner):
    def _scan_file_impl(self, file_path, component, phase):
        errors = []

        with open(file_path, 'r') as f:
            lines = f.readlines()

        # Custom logic
        for i, line in enumerate(lines):
            if self._detect_error_condition(line, lines[max(0, i-5):i]):
                errors.append(ErrorMatch(
                    file_path=file_path,
                    line_number=i+1,
                    severity=ErrorSeverity.ERROR,
                    category=ErrorCategory.CUSTOM,
                    error_message=line.strip(),
                    context_before=lines[max(0, i-2):i],
                    context_after=lines[i+1:min(len(lines), i+3)]
                ))

        return errors

    def _detect_error_condition(self, line, context):
        # Custom detection logic
        pass
```

### File Size Limits

Control maximum file size to scan (default is 100 MB):

```python
scanner = MyModelErrorScanner(
    max_file_size_mb=50.0  # Skip files larger than 50 MB (default: 100.0)
)
```

**Note:** The default maximum file size is 100.0 MB as defined in `ErrorScanner.__init__()` (line 223 of `error_fingerprints.py`).

### Encoding Handling

Handle different file encodings (default is UTF-8 with "replace" error handling):

```python
scanner = MyModelErrorScanner(
    encoding="latin-1",  # Default: "utf-8"
    errors="ignore"      # or "replace" (default), "strict"
)
```

**Default Values** (from `ErrorScanner.__init__()` lines 211-214 in `error_fingerprints.py`):
- `encoding="utf-8"`
- `errors="replace"` - replaces invalid bytes with replacement character

## Integration with Snakemake Workflow

```{warning}
**Not Yet Implemented**: The Snakemake rule `scan_for_errors` is defined but the implementing script does not exist yet.
```

The error scanning will be integrated into the Snakemake workflow (planned):

```yaml
# config/config.yaml
error_scanning:
  enabled: true
  scan_on_poll: true  # Scan during each poll
  max_file_size_mb: 100
  patterns:
    - "ERROR"
    - "FATAL"
    - "CRITICAL"
```

Snakemake rule (defined but script missing):

```snakemake
rule scan_for_errors:
    input:
        fingerprint_flag=STATE_DIR / "{experiment_id}" / "discovered.flag"
    output:
        error_summary=STATE_DIR / "{experiment_id}" / "errors.json"
    script:
        "scripts/scan_errors.py"  # This script doesn't exist yet
```

## Error Reporting

### Summary Report

Generate error summary report:

```python
summary = watcher.get_error_summary()

print(f"Total Errors: {summary['total_errors']}")
print(f"Files with Errors: {summary['files_with_errors']}")
print("\nError Categories:")
for category, count in summary['error_categories'].items():
    print(f"  {category}: {count}")

print("\nCritical Errors:")
for error in summary['critical_errors']:
    print(f"  - {error}")
```

### Detailed Error Export

Export all errors with full context:

```python
import json

all_errors = []
for observed_file in watcher.fingerprint.observed_files:
    for error in observed_file.detected_errors:
        all_errors.append({
            **error,
            "file": str(observed_file.path),
            "component": observed_file.component,
            "phase": observed_file.created_by_phase
        })

with open("detailed_errors.json", "w") as f:
    json.dump(all_errors, f, indent=2)
```

## Best Practices

1. **Scan Incrementally**: Don't rescan files that haven't changed
2. **Set Size Limits**: Skip very large files that may hang the scanner
3. **Filter by File Type**: Only scan relevant files (logs, stderr)
4. **Custom Patterns**: Add model-specific patterns for your workflows
5. **Context Lines**: Capture enough context to understand errors
6. **Regular Updates**: Update error patterns as you discover new error signatures
7. **Performance**: Balance scanning thoroughness with performance

## Troubleshooting

### Scanner Not Detecting File

Check `can_scan()` implementation:
```python
scanner = MyModelErrorScanner()
print(scanner.can_scan(Path("myfile.log")))  # Should return True
```

### Pattern Not Matching

Test pattern directly:
```python
pattern = ErrorPattern(
    pattern=r"ERROR.*mymodel",
    severity=ErrorSeverity.ERROR,
    category=ErrorCategory.MODEL_CRASH,
    is_regex=True,
    case_sensitive=False
)

line = "ERROR in mymodel component"
print(pattern.matches(line))  # Should return True
```

### Encoding Errors

Use lenient encoding handling:
```python
scanner = MyModelErrorScanner(
    encoding="utf-8",
    errors="replace"  # Replace invalid bytes with �
)
```

## See Also

- [API Reference: Error Fingerprints](../api/error_fingerprints.md)
- [Workflow Watcher Interface](workflow_watcher_interface.md)
- [Implementing Watchers](implementing_watchers.md)
- [Troubleshooting](troubleshooting.md)
