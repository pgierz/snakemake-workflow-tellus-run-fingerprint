# Snakemake Workflow Tellus Run Fingerprinting

```{warning}
**Project Status**: This project is in **early development**. Core infrastructure (abstract interfaces, error detection, polling daemon) is implemented and functional. However, many Snakemake workflow features and production watcher implementations are not yet complete. See [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) for detailed information on what's working vs. what's planned.
```

```{note}
A **generic, non-invasive workflow observation system** that fingerprints running simulations and integrates with [Tellus](https://github.com/pgierz/tellus), supporting multiple deployment patterns.
```

## Core Architecture

### 1. Generic Watcher Interface (`workflow_watcher_interface.py`)
- **Template Method Pattern** for workflow observation
- Abstract base class `WorkflowWatcher` with lifecycle methods
- Data structures: `RunFingerprint`, `WorkflowPhase`, `ObservedFile`, `LocationMapping`
- Extensible for any workflow system (esm-tools, autosubmit, custom, etc.)

### 2. Concrete Implementation (`example_esm_tools_watcher.py`)
- ESM-Tools specific watcher implementation (example/reference code only)
- Shows how to implement all abstract methods
- File classification, temporal extraction, log parsing

```{note}
`example_esm_tools_watcher.py` is provided as a **reference implementation** showing how to implement the `WorkflowWatcher` interface. It's example code, not production-ready. Other mentioned watchers like `AutosubmitWatcher` are referenced in code but not yet implemented. See [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md).
```

### 3. Snakemake Workflow (`workflow/Snakefile`)
- Local execution: discover → monitor → poll → extract
- Remote deployment: deploy → trigger → collect → aggregate
- Tellus integration: register entities, update file catalogs
- Checkpoint-based completion detection

## Deployment Patterns

### Pattern 1: Per-Simulation (Recommended for HPC)
**Use snakedeploy to attach fingerprinting to each experiment**

```
experiments/
├── PI_2284_r1/
│   └── .fingerprinting/     # Deployed via snakedeploy
├── CMIP6_historical/
│   └── .fingerprinting/     # Each has its own
└── .tellus-polling-daemon/  # Central orchestrator
    ├── known_simulations.yaml
    └── poll.py
```

**Files**:
- `polling-daemon/poll.py` - Daemon that polls all registered simulations
- `polling-daemon/known_simulations.yaml` - Registry of experiments
- `polling-daemon/setup_simulation.sh` - Helper to attach fingerprinting
- [Full documentation](deployment/per_simulation.md)

**Usage**:
```bash
# Attach to experiment
snakedeploy deploy-workflow ... PI_2284_r1/.fingerprinting --tag v1.0.0

# Run daemon
python .tellus-polling-daemon/poll.py --mode continuous
```

### Pattern 2: Module Composition
**Use as a module in larger workflows**

```bash
# Deploy as module
snakedeploy deploy-workflow ... modules/fingerprinting --tag v1.0.0

# Use in workflow
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
```

**Files**:
- [Module usage guide](deployment/snakedeploy.md)

## Key Features

- **Non-invasive** - Read-only observation, no workflow modification
- **Generic Interface** - Works with any workflow system via abstract base class
- **Extensible** - Easy to add new workflow systems
- **Error Detection** - Automatic scanning of logs for errors, crashes, and warnings
- **Multiple Deployment Patterns** - Choose what fits your use case
- **Snakedeploy Integration** - Version pinning, module composition
- **Distributed Execution** - Watchers run locally on HPC where data lives
- **Central Orchestration** - Polling daemon or remote triggers
- **Tellus Native** - Direct integration with domain entities
- **Phased Tracking** - Monitor prepare, compute, cleanup, post-process
- **Idempotent** - Safe to run repeatedly

## File Structure

```
snakemake-workflow-tellus-run-fingerprint/
├── workflow_watcher_interface.py        # Generic interface (ABC)
├── example_esm_tools_watcher.py         # ESM-Tools implementation
├── error_fingerprints.py                # Error detection framework
├── esm_tools_error_patterns.py          # ESM-Tools specific error patterns
│
├── workflow/
│   ├── Snakefile                        # Main workflow
│   └── scripts/
│       ├── discover_experiment.py
│       ├── poll_status.py
│       └── extract_fingerprint.py
│
├── config/
│   └── config.yaml                      # Configuration template
│
├── polling-daemon/
│   ├── poll.py                          # Per-simulation polling daemon
│   ├── known_simulations.yaml           # Simulation registry
│   └── setup_simulation.sh              # Helper script
│
└── docs/
    ├── index.md                         # Main overview (this file)
    ├── guides/                          # User guides
    │   ├── quick_start.md
    │   ├── installation.md
    │   ├── concepts.md
    │   └── workflow_watcher_interface.md
    ├── deployment/                      # Deployment patterns
    │   ├── per_simulation.md            # Per-simulation pattern
    │   ├── snakedeploy.md               # Module composition
    │   └── strategies.md                # Pattern comparison
    ├── api/                             # API reference
    ├── _config.yml                      # Jupyter Book config
    └── _toc.yml                         # Table of contents
```

## Quick Start Examples

### Example 1: Per-Simulation on HPC
```bash
# On Levante
cd /work/experiments/PI_2284_r1
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting --tag v1.0.0

# Setup daemon
python ~/.tellus-polling-daemon/poll.py --mode continuous
```

### Example 2: Module Composition
```bash
# In your project
snakedeploy deploy-workflow ... modules/fingerprinting --tag v1.0.0

# In workflow/Snakefile
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
use rule * from fingerprinting as fp_*
```

### Example 3: Remote Multi-System
```bash
# From laptop
snakemake --configfile config/remote_systems.yaml \
          deploy_and_monitor_all
```

## Design Patterns Used

- **Template Method** - `WorkflowWatcher` defines algorithm, subclasses implement details
- **Strategy** - Different implementations for different workflow systems
- **Observer** - Non-invasive monitoring via filesystem and logs
- **Factory** - `create_watcher()` for instantiation (**Note:** has import bugs, use direct instantiation instead)
- **Repository** - Fingerprints stored and retrieved systematically

## Integration Points

### With Tellus
- Creates/updates `SimulationEntity`
- Registers `LocationEntity` mappings
- Generates `WorkflowEntity` definitions
- Updates file catalog with `ObservedFile` → `SimulationFile`
- Feeds into data version control (icechunk/zarr)

### With Workflow Systems
- **ESM-Tools**: Reads `finished_config.yaml`, parses run directories
- **Autosubmit**: Reads `conf/` files, queries job database
- **Custom**: Implement `WorkflowWatcher` interface

### With HPC Schedulers
- SLURM: Query job status via `squeue`, `sacct`
- Can integrate with PBS, LSF, etc.

## Next Steps

1. **Implement Concrete Watchers**
   - Complete `EsmToolsWatcher` (started in example)
   - Create `AutosubmitWatcher`
   - Add more as needed

2. **Test Deployment**
   - Deploy to a test experiment on HPC
   - Verify polling daemon works
   - Test Tellus integration

3. **Add Features**
   - Named pipe log monitoring
   - Real-time phase detection
   - Advanced error recovery

4. **Publish**
   - Tag v1.0.0 release
   - Make available via snakedeploy
   - Document in Tellus ecosystem

## Getting Started: Learning Path

Follow this path based on your role and goals:

### For First-Time Users

Start here if you want to use fingerprinting with your existing workflows:

1. **[Installation Guide](guides/installation.md)** - Install required tools (15 minutes)
2. **[Quick Start Guide](guides/quick_start.md)** - Deploy and test on your first experiment (30 minutes)
3. **[Core Concepts](guides/concepts.md)** - Understand how fingerprinting works (20 minutes)
4. **[Deployment Strategies](deployment/strategies.md)** - Choose the right deployment pattern (15 minutes)

**Expected outcome:** A working fingerprinting setup monitoring one of your experiments.

### For HPC Users

If you're managing multiple experiments on HPC systems:

1. **[Quick Start Guide](guides/quick_start.md)** - Basic deployment
2. **[Per-Simulation Deployment](deployment/per_simulation.md)** - Detailed HPC deployment guide
3. **[Error Detection](guides/error_detection.md)** - Understanding automatic error scanning
4. **[Troubleshooting](guides/troubleshooting.md)** - Common HPC-specific issues

**Expected outcome:** Automated monitoring of multiple experiments with centralized polling.

### For Workflow Developers

If you're integrating fingerprinting into larger pipelines:

1. **[Core Concepts](guides/concepts.md)** - Understand the architecture
2. **[Snakedeploy Integration](deployment/snakedeploy.md)** - Module composition patterns
3. **[Workflow Watcher Interface](guides/workflow_watcher_interface.md)** - Understanding the interface
4. **[Implementing Watchers](guides/implementing_watchers.md)** - Add support for new workflow systems

**Expected outcome:** Custom watchers for your workflow system or integrated multi-workflow pipelines.

### For System Integrators

If you're connecting fingerprinting to metadata systems:

1. **[Core Concepts](guides/concepts.md)** - Understand data structures
2. **[Tellus Integration](guides/tellus_integration.md)** - Connecting to Tellus
3. **[API Documentation](api/workflow_watcher.md)** - Working with fingerprint data
4. **[Error Fingerprints API](api/error_fingerprints.md)** - Error detection integration

**Expected outcome:** Integration with external metadata management and data cataloging systems.

## Documentation Index

### User Guides

| Document | Purpose | Time to Read |
|----------|---------|--------------|
| [Installation](guides/installation.md) | Install dependencies and verify setup | 15 min |
| [Quick Start](guides/quick_start.md) | Get your first fingerprint working | 30 min |
| [Core Concepts](guides/concepts.md) | Understand how the system works | 20 min |
| [Troubleshooting](guides/troubleshooting.md) | Solutions to common problems | Reference |
| [Contributing](guides/contributing.md) | How to contribute to the project | 10 min |

### Deployment Guides

| Document | Purpose | Time to Read |
|----------|---------|--------------|
| [Deployment Strategies](deployment/strategies.md) | Compare deployment patterns | 15 min |
| [Per-Simulation Deployment](deployment/per_simulation.md) | HPC multi-experiment setup | 30 min |
| [Snakedeploy Integration](deployment/snakedeploy.md) | Module composition for pipelines | 25 min |

### Technical Guides

| Document | Purpose | Time to Read |
|----------|---------|--------------|
| [Workflow Watcher Interface](guides/workflow_watcher_interface.md) | Understanding the watcher interface | 20 min |
| [Implementing Watchers](guides/implementing_watchers.md) | Create custom workflow watchers | 45 min |
| [Error Detection](guides/error_detection.md) | Automatic error scanning system | 30 min |
| [Tellus Integration](guides/tellus_integration.md) | Metadata system integration | 20 min |

### API Reference

| Document | Purpose |
|----------|---------|
| [Workflow Watcher API](api/workflow_watcher.md) | WorkflowWatcher base class reference |
| [Data Structures API](api/data_structures.md) | RunFingerprint, ObservedFile, etc. |
| [Error Fingerprints API](api/error_fingerprints.md) | Error detection framework |
| [Polling Daemon API](api/polling_daemon.md) | Polling daemon implementation |

## Quick Reference

### Common Tasks

**Deploy to an experiment:**
```bash
cd /work/experiments/my_exp
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting --tag v1.0.0
```

**Test discovery:**
```bash
cd .fingerprinting
snakemake --cores 1 discover_all
```

**Set up monitoring:**
```bash
mkdir ~/.tellus-polling-daemon
cd ~/.tellus-polling-daemon
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/poll.py
python poll.py --mode once
```

**View fingerprints:**
```bash
cat .fingerprinting/fingerprints/my_exp/fingerprint.yaml
```

## Glossary

**Fingerprint**: A snapshot of a workflow's state including files, phases, and metadata

**Watcher**: Component that observes an experiment and creates fingerprints

**Polling**: Periodically checking an experiment's status

**Polling Daemon**: Background process that polls multiple experiments

**Snakedeploy**: Tool for deploying Snakemake workflows from GitHub

**Phase**: A stage of workflow execution (prepare, compute, cleanup, etc.)

**Classification**: Category of a file (OUTPUT, RESTART, CONFIG, LOG, etc.)

**Non-invasive**: Read-only observation without modifying workflows

**Template Method Pattern**: Design pattern where base class defines algorithm, subclasses implement details

**Tellus**: Metadata management system for climate simulations

## Credits

Architecture designed for the Tellus ecosystem to enable non-invasive observation of climate model workflows across multiple HPC systems, with seamless integration into semantic data management.
