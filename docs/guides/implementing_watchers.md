# Implementing Custom Watchers

This guide shows how to implement custom workflow watchers for different workflow systems.

## Overview

To add support for a new workflow system, you need to:
1. Create a new class that inherits from `WorkflowWatcher`
2. Implement **all 9 required abstract methods**
3. Optionally register the watcher with the factory function (see warnings below)

## Important Notes

### Reference Implementation

The file `example_esm_tools_watcher.py` provides a complete reference implementation showing all required methods. This is example code demonstrating the interface, not production code. Use it as a template when creating your own watcher.

**Note:** There is a missing import in `example_esm_tools_watcher.py` line 11. The typing import should include `Set`:
```python
from typing import Dict, List, Optional, Any, Set
```

### Factory Function Warning

The `create_watcher()` factory function in `workflow_watcher_interface.py` (lines 793-816) has known import bugs:
- It tries to import `esm_tools_watcher` and `autosubmit_watcher` modules that don't exist
- The actual example file is `example_esm_tools_watcher.py`
- **Recommendation:** Instantiate watcher classes directly instead of using the factory function

```python
# DON'T use factory function (has import bugs)
# watcher = create_watcher("esm-tools", path)  # Will fail!

# DO instantiate directly
from example_esm_tools_watcher import EsmToolsWatcher
watcher = EsmToolsWatcher(experiment_path=path)
```

## Step-by-Step Guide

### 1. Create a New Watcher Class

```python
from workflow_watcher_interface import (
    WorkflowWatcher,
    WorkflowPhase,
    PhaseStatus,
    ObservedFile,
    FileClassification,
    LocationMapping,
)
from pathlib import Path
from typing import Dict, List, Any, Optional

class MyWorkflowWatcher(WorkflowWatcher):
    """Watcher for MyWorkflow system."""

    def __init__(self, experiment_path: Path, **kwargs):
        super().__init__(experiment_path, **kwargs)
        # Add your initialization here

    # Must implement all 9 abstract methods below...
```

### 2. Implement All Required Abstract Methods

You **must** implement these 9 methods:

#### 2.1 Basic Configuration

```python
def get_workflow_system_name(self) -> str:
    """Return workflow system name (e.g., 'my-workflow')."""
    return "my-workflow"

def validate_experiment_path(self) -> bool:
    """Check if path contains valid workflow structure."""
    # Check for expected files/directories
    config_file = self.experiment_path / "config.yaml"
    return config_file.exists()

def parse_workflow_config(self) -> Dict[str, Any]:
    """Parse workflow configuration files."""
    # Parse your config format (YAML, INI, JSON, etc.)
    config_file = self.experiment_path / "config.yaml"
    with open(config_file) as f:
        return yaml.safe_load(f)
```

#### 2.2 Workflow Structure

```python
def identify_phases(self, config: Dict[str, Any]) -> List[WorkflowPhase]:
    """Identify workflow phases from configuration."""
    phases = []
    # Define your workflow phases
    phases.append(WorkflowPhase(
        phase_id="setup",
        name="Setup",
        status=PhaseStatus.PENDING,
        dependencies=[]
    ))
    phases.append(WorkflowPhase(
        phase_id="compute",
        name="Computation",
        status=PhaseStatus.PENDING,
        dependencies=["setup"]
    ))
    return phases

def identify_storage_locations(self, config: Dict[str, Any]) -> List[LocationMapping]:
    """Identify storage locations from configuration."""
    locations = []
    # Define where files are stored
    locations.append(LocationMapping(
        location_name="local",
        protocol="file",
        base_path=self.experiment_path,
        metadata={"type": "experiment_root"}
    ))
    return locations
```

#### 2.3 Runtime Monitoring

```python
def check_phase_status(self, phase: WorkflowPhase) -> PhaseStatus:
    """Check current status of a workflow phase."""
    # Check log files, markers, database, etc.
    log_file = self.experiment_path / f"{phase.phase_id}.log"
    if not log_file.exists():
        return PhaseStatus.PENDING

    # Parse log to determine status
    content = log_file.read_text()
    if "completed successfully" in content:
        return PhaseStatus.COMPLETED
    elif "error" in content.lower():
        return PhaseStatus.FAILED
    else:
        return PhaseStatus.RUNNING

def scan_for_new_files(self) -> List[ObservedFile]:
    """Scan filesystem for newly created files."""
    new_files = []
    output_dir = self.experiment_path / "output"

    if output_dir.exists():
        for file_path in output_dir.rglob("*.nc"):
            # Track modification times to detect new files
            observed = ObservedFile(
                path=file_path,
                classification=self.classify_file(file_path, self.fingerprint.workflow_config),
                size_bytes=file_path.stat().st_size,
            )
            new_files.append(observed)

    return new_files
```

#### 2.4 File Analysis

```python
def classify_file(self, file_path: Path, config: Dict[str, Any]) -> FileClassification:
    """Classify file based on path/name patterns."""
    path_str = str(file_path)

    if "/output/" in path_str:
        return FileClassification.OUTPUT
    elif "/input/" in path_str:
        return FileClassification.INPUT
    elif "/restart/" in path_str:
        return FileClassification.RESTART
    elif file_path.suffix == ".log":
        return FileClassification.LOG
    elif file_path.suffix in [".yaml", ".conf"]:
        return FileClassification.CONFIG
    else:
        return FileClassification.UNKNOWN

def extract_temporal_info(self, file_path: Path) -> Optional[Dict[str, Any]]:
    """Extract temporal information from filename."""
    import re
    filename = file_path.name

    # Example: data_20200101.nc -> extract date
    date_match = re.search(r'(\d{8})', filename)
    if date_match:
        date_str = date_match.group(1)
        year = int(date_str[:4])
        month = int(date_str[4:6])
        day = int(date_str[6:8])
        return {
            "format": "daily",
            "year": year,
            "month": month,
            "day": day,
            "date": f"{year:04d}-{month:02d}-{day:02d}"
        }

    return None
```

### 3. Complete Example

See `example_esm_tools_watcher.py` for a complete, working implementation with:
- All 9 abstract methods implemented
- Additional helper methods
- Real-world ESM-Tools workflow patterns
- Comprehensive file scanning
- Log parsing
- Error handling

## Testing Your Watcher

Write a test script instead of using python -c (more reliable):

```python
# test_my_watcher.py
from pathlib import Path
from my_workflow_watcher import MyWorkflowWatcher

# Instantiate directly (don't use factory function)
watcher = MyWorkflowWatcher(experiment_path=Path('/path/to/experiment'))

# Test discovery
watcher.discover_experiment()
print(f"Found {len(watcher.fingerprint.phases)} phases")

# Test monitoring
watcher.start_monitoring()
status = watcher.poll_status()
print(f"Status: {status}")

# Extract final fingerprint
fingerprint = watcher.extract_fingerprint()
print(f"Observed {len(fingerprint.observed_files)} files")

# Cleanup
watcher.stop_monitoring()
```

Run the test:
```bash
python test_my_watcher.py
```

## Optional Hook Methods

In addition to the 9 required abstract methods, you can override these optional hooks:

- `setup_log_monitoring()` - Set up log file watchers
- `setup_filesystem_monitoring()` - Set up inotify/watchdog
- `parse_log_updates()` - Parse new log entries
- `extract_model_components()` - Extract component names
- `extract_code_version()` - Extract version info
- `extract_temporal_bounds()` - Extract simulation time bounds
- `validate_fingerprint()` - Add validation logic
- `enrich_fingerprint()` - Add computed metadata

See `example_esm_tools_watcher.py` for examples of implementing these hooks.

## See Also

- [Workflow Watcher Interface](workflow_watcher_interface.md) - Detailed interface documentation
- `example_esm_tools_watcher.py` - Complete reference implementation
- `workflow_watcher_interface.py` - Abstract base class source code
