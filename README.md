# snakemake-workflow-tellus-run-fingerprint

> **Early Development**: This project is in early development. Core infrastructure (abstract interfaces, error detection, polling daemon) is implemented, but many Snakemake workflow features are not yet complete. See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for current status.

Non-invasive workflow observation and fingerprinting for Tellus integration.

## Overview

This Snakemake workflow provides a **generic interface for observing external workflow systems** (esm-tools, autosubmit, etc.) and extracting metadata to integrate with [Tellus](https://github.com/pgierz/tellus).

### Key Concepts

- **Non-invasive**: Read-only observation of running workflows without modification
- **Generic Interface**: Abstract base class that adapts to different workflow systems
- **Phased Execution**: Tracks workflow phases (prepare, compute, cleanup, post-process)
- **Idempotent**: Can be run repeatedly to update fingerprints as workflow progresses
- **Tellus Integration**: Maps observed metadata to Tellus domain entities

## Architecture

### Template Method Pattern

The core design uses the **Template Method Pattern** with abstract base classes:

```python
# Abstract interface (workflow_watcher_interface.py)
class WorkflowWatcher(ABC):
    """Base class defining the observation algorithm."""

    # Template methods (orchestrate the workflow)
    def discover_experiment() -> None
    def start_monitoring() -> None
    def poll_status() -> Dict[str, Any]
    def extract_fingerprint() -> RunFingerprint

    # Abstract methods (system-specific implementation)
    @abstractmethod
    def parse_workflow_config() -> Dict[str, Any]

    @abstractmethod
    def identify_phases() -> List[WorkflowPhase]

    @abstractmethod
    def scan_for_new_files() -> List[ObservedFile]

    # ... more abstract methods

# Concrete implementations
class EsmToolsWatcher(WorkflowWatcher):
    """ESM-Tools specific implementation."""

class AutosubmitWatcher(WorkflowWatcher):
    """Autosubmit specific implementation."""
```

### Snakemake Workflow Orchestration

The Snakemake workflow coordinates the observation lifecycle:

```
┌─────────────────────────────────────────────────────┐
│  Snakemake Workflow (workflow/Snakefile)            │
├─────────────────────────────────────────────────────┤
│                                                     │
│  discover_experiment (once)                         │
│         ↓                                           │
│  start_monitoring (setup)                           │
│         ↓                                           │
│  poll_status (periodic, e.g., via cron)            │
│         ↓                                           │
│  extract_fingerprint (on completion or snapshot)    │
│         ↓                                           │
│  register_with_tellus (Tellus API integration)      │
│                                                     │
└─────────────────────────────────────────────────────┘
         │
         │  Uses
         ↓
┌─────────────────────────────────────────────────────┐
│  WorkflowWatcher Interface                          │
│  (workflow_watcher_interface.py)                    │
├─────────────────────────────────────────────────────┤
│                                                     │
│  • WorkflowWatcher (ABC)                            │
│  • RunFingerprint (data structure)                  │
│  • WorkflowPhase                                    │
│  • ObservedFile                                     │
│  • LocationMapping                                  │
│                                                     │
└─────────────────────────────────────────────────────┘
         │
         │  Implemented by
         ↓
┌──────────────────────┬──────────────────────┬────────┐
│  EsmToolsWatcher     │  AutosubmitWatcher   │  ...   │
│  (esm-tools)         │  (autosubmit)        │        │
└──────────────────────┴──────────────────────┴────────┘
```

## Features

### 1. Workflow Phase Tracking

- Define phases (prepare, compute, cleanup, post-process)
- Track phase status (PENDING, RUNNING, COMPLETED, FAILED)
- Support cyclical execution via Snakemake checkpoints
- Idempotent phase re-execution

### 2. File Observation

- Non-invasive filesystem scanning
- Semantic file classification (OUTPUT, RESTART, CONFIG, LOG, etc.)
- Temporal metadata extraction from filenames
- Component-aware organization (echam6, fesom, mpiom, etc.)

### 3. Log Monitoring

- Poll mechanism for log files
- Named pipe support for continuous log streaming
- Phase transition detection via log patterns
- Error/warning extraction

### 4. Tellus Integration

- Map to `SimulationEntity`
- Associate with `LocationEntity` (multiple storage locations)
- Create `WorkflowEntity` describing execution pattern
- Feed into data version control (icechunk/zarr)

## Usage

### 1. Install Dependencies

```bash
# Create environment with pixi (recommended)
pixi install

# Or with conda/mamba
conda env create -f environment.yml
conda activate tellus-fingerprint
```

### 2. Configure Experiments

Edit `config/config.yaml`:

```yaml
experiments:
  my_esm_experiment:
    workflow_system: "esm-tools"
    path: "/work/experiments/PI_control_r1"
    description: "Pre-industrial control run"

# Note: Only esm-tools has an example implementation currently
# AutosubmitWatcher is planned but not yet implemented
```

### 3. Run Workflow

```bash
# Discover all configured experiments (WORKS)
snakemake --cores 1 discover_all

# The following commands are defined but scripts not yet implemented:
# snakemake --cores 1 start_monitoring        # Script missing
# snakemake --cores 1 poll_status_all         # Script missing
# snakemake --cores 1 extract_all             # Script missing
# snakemake --cores 1 register_with_tellus    # Script missing

# See IMPLEMENTATION_STATUS.md for details
```

### 4. Set Up Periodic Polling

```bash
# Generate cron entry
snakemake schedule_periodic_polling

# Install to crontab
crontab config/polling_crontab.txt
```

## Implementation Guide

### Adding a New Workflow System

1. **Create watcher class** in `workflow_system_watcher.py`:

```python
from workflow_watcher_interface import WorkflowWatcher

class MyWorkflowWatcher(WorkflowWatcher):
    def get_workflow_system_name(self) -> str:
        return "my-workflow-system"

    def validate_experiment_path(self) -> bool:
        # Check for expected directory structure
        return (self.experiment_path / "config.yml").exists()

    def parse_workflow_config(self) -> Dict[str, Any]:
        # Parse system-specific config files
        ...

    # Implement all abstract methods
```

2. **Register in factory** (`workflow_watcher_interface.py`):

> **WARNING: Factory Function Has Import Bugs**
> The `create_watcher()` factory function currently has import bugs (attempts to import `esm_tools_watcher` and `autosubmit_watcher` modules that don't exist). It's recommended to instantiate watcher classes directly instead of using the factory function. See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for details.

```python
# Example of factory registration (has bugs - not recommended)
def create_watcher(workflow_system: str, ...):
    if workflow_system == "my-workflow-system":
        from my_workflow_watcher import MyWorkflowWatcher
        return MyWorkflowWatcher(...)

# Recommended approach: Instantiate directly
from my_workflow_watcher import MyWorkflowWatcher
watcher = MyWorkflowWatcher(experiment_path=path)
```

3. **Add workflow-specific rules** (optional):

```snakemake
# workflow/rules/my_workflow_specific.smk
rule my_workflow_special_handling:
    ...
```

## Output Format

### RunFingerprint Structure

```yaml
run_id: "PI_control_r1_abc12345"
workflow_system: "esm-tools"
experiment_id: "PI_control_r1"
observation_start: "2025-01-06T10:00:00"
observation_end: "2025-01-06T18:30:00"

simulation_start_date: "0800-01-01"
simulation_end_date: "0899-12-31"

phases:
  - phase_id: "prepare"
    name: "Preparation"
    status: "COMPLETED"
    start_time: "2025-01-06T10:05:00"
    end_time: "2025-01-06T10:15:00"

  - phase_id: "compute"
    name: "Model Computation"
    status: "RUNNING"
    start_time: "2025-01-06T10:20:00"
    log_files:
      - "run_20250106/PI_control_compute_20250106_12345.log"

observed_files:
  - path: "outdata/echam6/PI_control_echam6_080001.nc"
    classification: "OUTPUT"
    component: "echam6"
    size_bytes: 1048576000
    temporal_info:
      format: "monthly"
      year: 800
      month: 1
    location_name: "experiment_local"

locations:
  - location_name: "experiment_local"
    protocol: "file"
    base_path: "/work/experiments/PI_control_r1"

  - location_name: "archive"
    protocol: "sftp"
    base_path: "/archive/climate/PI_control_r1"
    host: "archive.dkrz.de"

model_components:
  - echam6
  - fesom
  - jsbach

workflow_config:
  # Full parsed workflow configuration
  ...
```

## Design Principles

1. **Non-invasive**: Never modify workflow files or interfere with execution
2. **Read-only**: Only observe filesystem and logs
3. **Idempotent**: Can run multiple times safely
4. **Extensible**: Easy to add new workflow systems
5. **Tellus-Native**: Designed to integrate with Tellus domain model
6. **Snakemake-Driven**: Leverage Snakemake for orchestration and checkpoints

## Deployment Options

This workflow supports **two deployment patterns**:

### 1. Per-Simulation Deployment (Recommended for HPC)

Attach fingerprinting directly to each experiment using **snakedeploy**:

```bash
# On HPC: Attach to an experiment
cd /work/ab0246/a270077/experiments/PI_2284_r1

snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting \
  --tag v1.0.0

# Configure to watch parent directory
cd .fingerprinting
vim config/config.yaml  # Set path: ".."

# Central polling daemon asks each experiment to fingerprint itself
python ~/.tellus-polling-daemon/poll.py --mode continuous
```

**Structure**:

```
experiments/
├── PI_2284_r1/
│   ├── config/
│   ├── outdata/
│   └── .fingerprinting/     # Deployed here
│       └── fingerprints/
├── CMIP6_historical/
│   └── .fingerprinting/     # Each has its own
└── .tellus-polling-daemon/  # Central orchestration
    ├── known_simulations.yaml
    └── poll.py
```

**See**: [docs/deployment/per_simulation.md](docs/deployment/per_simulation.md) for full guide.

### 2. Module Composition (For Complex Workflows)

Use this workflow as a **module** in larger projects:

```bash
# Deploy from GitHub with version pinning
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  modules/fingerprinting \
  --tag v1.0.0
```

Then import in your workflow:
```python
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
    config: config["fingerprinting"]

use rule * from fingerprinting as fp_*
```

### Pattern Comparison

| Pattern | Best For | Snakedeploy | Polling | Central Config |
|---------|----------|-------------|---------|----------------|
| **Per-Simulation** | HPC experiments, long-lived sims | ✅ Yes (per-exp) | Daemon | Distributed |
| **Module Composition** | Complex pipelines, multi-stage workflows | ✅ Yes (module) | In workflow | In workflow |

**See detailed guides**:
- [docs/deployment/per_simulation.md](docs/deployment/per_simulation.md) - Per-simulation pattern
- [docs/deployment/snakedeploy.md](docs/deployment/snakedeploy.md) - Module composition
- [docs/deployment/strategies.md](docs/deployment/strategies.md) - Complete comparison
- [docs/index.md](docs/index.md) - Full documentation

## Related Projects

- [Tellus](https://github.com/pgierz/tellus) - Semantic climate simulation management
- [snakemake-workflow-esm-archival](https://github.com/pgierz/snakemake-workflow-esm-archival) - ESM data archival workflows
- ESM-Tools - Earth System Model workflow manager
- Autosubmit - Climate experiment workflow manager
