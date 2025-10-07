# Core Concepts

This guide explains the fundamental concepts behind the workflow fingerprinting system. Understanding these concepts will help you use the system effectively and troubleshoot issues.

## What is Workflow Fingerprinting?

**Workflow fingerprinting** is the process of automatically observing and documenting a running computational workflow without interfering with it. Think of it as creating a detailed logbook that records:

- What files were created, when, and where
- Which computation phases completed (or failed)
- How long each phase took
- What errors or warnings occurred
- Temporal information (simulation dates vs. real-world observation times)

### Why Fingerprinting?

Traditional climate model workflows often lack comprehensive metadata about what actually happened during execution. You might know you ran a simulation, but answering questions like "Which files were created in December 2023?" or "Did the restart phase complete successfully?" requires manual investigation of logs and directories.

Fingerprinting solves this by automatically creating a **machine-readable catalog** of your workflow's execution.

## Fingerprint Components

A complete fingerprint contains several key pieces of information:

### 1. Identity Information
- **run_id**: Unique identifier for this workflow run
- **experiment_id**: Name of the experiment (e.g., "PI_2284_r1")
- **workflow_system**: Type of system (e.g., "esm-tools")

### 2. Temporal Information
- **observation_start/end**: When fingerprinting started and ended
- **simulation_start/end_date**: Simulation time range (e.g., "1850-01-01" to "1900-12-31")

### 3. Workflow Phases
Each phase represents a distinct stage of your workflow:
- **prepare**: Initial setup, creating namelists, linking inputs
- **compute**: Running the actual model
- **cleanup**: Post-processing, archiving
- **post-process**: Analysis, visualization

Each phase tracks:
- Current status (PENDING, RUNNING, COMPLETED, FAILED)
- Start and end times
- Associated log files
- Dependencies on other phases

### 4. Observed Files
Complete catalog of files created or used by the workflow:
- Full file path
- Classification (OUTPUT, RESTART, CONFIG, LOG, etc.)
- Size in bytes
- Temporal information extracted from filename
- Component that created it (e.g., "echam6", "fesom")
- Any errors detected in the file
- Storage location

### 5. Storage Locations
Maps logical location names to physical storage:
- Local experiment directory
- Archive systems
- Remote storage (S3, tape, etc.)

### 6. Provenance Information
- Workflow configuration used
- Model components involved
- Code versions (if available)

## Non-Invasive Observation

A core principle of this system is **non-invasiveness**: the fingerprinting system observes your workflow without modifying it or interfering with its execution.

### What "Non-Invasive" Means:

**Read-Only Operations:**
- Only reads files, never writes to your experiment directory
- Watches log files but doesn't modify them
- Observes the filesystem without changing permissions or timestamps

**No Workflow Modification:**
- Doesn't inject code into your workflow
- Doesn't require changes to your configuration files
- Doesn't affect job scheduling or resource allocation

**Safe to Run:**
- Can be started or stopped without affecting your simulation
- Can run multiple times on the same experiment
- Won't corrupt data or cause crashes

### How It Works:

The system uses several observation techniques:

1. **Filesystem Scanning**: Periodically checks directories for new files
2. **Log File Monitoring**: Reads log files to detect phase transitions and errors
3. **Configuration Parsing**: Reads workflow configuration files to understand structure
4. **Pattern Matching**: Uses filename patterns to classify files and extract metadata

All of these operations are read-only.

## Template Method Pattern

The system uses a software design pattern called the **Template Method Pattern** to support different workflow systems while maintaining consistent behavior.

### The Pattern:

Think of it like a recipe:
- The **base class** (`WorkflowWatcher`) defines the recipe steps (discover → monitor → poll → extract)
- **Subclasses** (like `EsmToolsWatcher`) fill in the specific details for each step

### How It Works:

```
WorkflowWatcher (Abstract Base Class)
├── Template methods (implemented by base class)
│   ├── discover_experiment() - orchestrates discovery
│   ├── start_monitoring() - sets up monitoring
│   ├── poll_status() - performs periodic checks
│   └── extract_fingerprint() - generates final fingerprint
│
└── Abstract methods (must be implemented by subclasses)
    ├── parse_workflow_config() - how to read config files
    ├── identify_phases() - what phases exist
    ├── classify_file() - how to categorize files
    └── ... (6 more methods)
```

**Why This Matters:**
- Adding support for a new workflow system (like Autosubmit) only requires implementing 9 methods
- The overall algorithm remains consistent across all workflow systems
- Each workflow system can have its own logic for finding files, parsing configs, etc.

See the [Workflow Watcher Interface](workflow_watcher_interface.md) guide for implementation details.

## Deployment Patterns

The fingerprinting workflow can be deployed in two main ways, each suited for different use cases:

### Pattern 1: Per-Simulation Deployment

**Best for:** Multiple long-running experiments on HPC systems

In this pattern, each experiment gets its own fingerprinting instance:

```
/work/experiments/
├── PI_2284_r1/
│   ├── config/              # Original experiment
│   ├── outdata/
│   └── .fingerprinting/     # Its own watcher
├── CMIP6_historical/
│   └── .fingerprinting/     # Separate watcher
└── .tellus-polling-daemon/  # Central coordinator
```

**Advantages:**
- Each experiment is self-contained
- Easy to archive experiment with its fingerprints
- Can use different fingerprinting versions per experiment
- Clear 1:1 relationship

**Use when:**
- Running multiple experiments that might be moved or archived
- Want independent monitoring of each experiment
- Need different poll intervals for different experiments

### Pattern 2: Module Composition

**Best for:** Integrated data pipelines and complex workflows

In this pattern, fingerprinting is one module in a larger Snakemake workflow:

```
my-project/
├── workflow/Snakefile       # Your main workflow
└── modules/
    ├── fingerprinting/      # Deployed module
    ├── archival/            # Another module
    └── analysis/            # Another module
```

Your workflow orchestrates all modules together.

**Advantages:**
- Integrated into your data pipeline
- Snakemake handles dependencies
- Single configuration file
- Fingerprinting → archival → analysis in one workflow

**Use when:**
- Building a complete data processing pipeline
- Want fingerprinting as one step in a larger process
- Need tight integration with other workflows

See [Deployment Strategies](../deployment/strategies.md) for detailed comparison and examples.

## Key Terminology

**Experiment**: A single workflow run (e.g., one climate model simulation)

**Watcher**: The component that observes an experiment and creates fingerprints

**Polling**: Periodically checking an experiment's status (e.g., every 5 minutes)

**Polling Daemon**: Background process that polls multiple experiments

**Snakedeploy**: Tool for deploying Snakemake workflows from GitHub

**Phase**: A stage of workflow execution (prepare, compute, cleanup, etc.)

**Classification**: Category of a file (OUTPUT, RESTART, CONFIG, LOG, etc.)

**Location**: Physical or logical storage location (local disk, archive, cloud, etc.)

**Tellus**: Metadata management system that fingerprints integrate with

## Next Steps

Now that you understand the core concepts:

**For Users:**
- [Quick Start](quick_start.md) - Get fingerprinting working on your system
- [Installation](installation.md) - Detailed installation instructions
- [Deployment Strategies](../deployment/strategies.md) - Choose your deployment pattern

**For Developers:**
- [Workflow Watcher Interface](workflow_watcher_interface.md) - Understand the implementation
- [Implementing Watchers](implementing_watchers.md) - Add support for new workflow systems
- [Error Detection](error_detection.md) - How automatic error scanning works

**For Integration:**
- [Tellus Integration](tellus_integration.md) - Connect to metadata management
- [Troubleshooting](troubleshooting.md) - Common issues and solutions
