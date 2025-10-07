# Quick Start Guide

Get started with workflow fingerprinting in minutes. This guide walks you through the simplest deployment pattern: attaching fingerprinting directly to an existing experiment on your HPC system.

```{note}
**What is fingerprinting?** Fingerprinting is the process of automatically observing and cataloging a running workflow - tracking which files are created, which computation phases complete, and detecting any errors - all without modifying your original workflow.
```

```{warning}
**Early Development**: This project is in early development. The core infrastructure (abstract interfaces, error detection, polling daemon) is implemented, but many Snakemake workflow features are not yet complete. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md) for details on what's currently working.
```

## What You'll Need

Before starting, make sure you have:
- Access to an HPC system (like Levante, Mistral, or similar)
- An existing experiment directory (e.g., an ESM-Tools simulation)
- Python 3.9 or later
- Basic familiarity with command line operations

## Step 1: Install Dependencies

On your HPC system, install the required tools:

```bash
pip install snakedeploy pyyaml
```

Verify installation:
```bash
snakedeploy --version  # Should show version number
```

## Step 2: Deploy to Your Experiment

Navigate to your experiment directory and deploy the fingerprinting workflow. The workflow will be placed in a hidden `.fingerprinting` subdirectory, keeping it separate from your experiment files:

```bash
# Go to your experiment directory
# (Replace with your actual experiment path)
cd /work/experiments/PI_2284_r1

# Deploy fingerprinting workflow using snakedeploy
# This downloads the workflow from GitHub and sets it up locally
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting \
  --tag v1.0.0

# Enter the fingerprinting directory
cd .fingerprinting
```

What just happened? You've downloaded a complete Snakemake workflow into `.fingerprinting/` that can observe your experiment without touching any of your original files.

## Step 3: Configure the Watcher

Edit the configuration file to tell the fingerprinting workflow where to look:

```bash
vim config/config.yaml  # or use your favorite editor
```

Set up your configuration. Here's a minimal working example:

```yaml
# Basic configuration - tells the watcher where to look
experiments:
  PI_2284_r1:                     # Name of your experiment
    workflow_system: "esm-tools"  # What type of workflow (currently only esm-tools is fully supported)
    path: ".."                    # Parent directory (the experiment root)
    description: "My experiment"  # Human-readable description

# Where to save fingerprints (output files)
output_dir: "fingerprints"

# Required setting: must be false (remote deployment not yet implemented)
enable_remote_deployment: false
```

**What each field means:**
- `experiments`: Dictionary of experiments to watch (you can watch multiple)
- `workflow_system`: Type of workflow system (`"esm-tools"` is currently the only complete implementation)
- `path`: Where to find your experiment (use `".."` to watch the parent directory)
- `output_dir`: Where fingerprint files will be saved
- `enable_remote_deployment`: Must be `false` for now

**Optional settings** you can add:
```yaml
state_dir: ".watcher_state"           # Where to track internal state
log_dir: "logs"                       # Where to save log files
tellus_api_url: "http://localhost:8000"  # Tellus server URL (if using Tellus)
tellus_enabled: false                 # Enable Tellus integration (not yet implemented)
poll_interval_seconds: 300            # How often to check for changes (seconds)
```

## Step 4: Test It Out

Run the discovery step to verify everything works:

```bash
snakemake --cores 1 discover_all
```

**What does this do?** The `discover_all` command scans your experiment directory, parses configuration files, and creates an initial fingerprint. If successful, you should see output indicating files were discovered.

**Expected output:** You should see Snakemake processing the discovery rule, and fingerprint files will appear in the `fingerprints/` directory.

**Troubleshooting:** If this fails, check:
- Is your experiment path correct in `config/config.yaml`?
- Does your experiment have the expected structure (e.g., `finished_config.yaml` for ESM-Tools)?
- See [troubleshooting guide](troubleshooting.md) for common issues

## Step 5: Set Up Continuous Monitoring (Optional)

For long-running experiments, you'll want automated monitoring. This uses a "polling daemon" - a background process that periodically checks your experiment:

**5a. Create the polling daemon directory:**
```bash
# Create a central location for the daemon
mkdir -p ~/.tellus-polling-daemon
cd ~/.tellus-polling-daemon
```

**5b. Download the daemon scripts:**
```bash
# Download the polling script
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/poll.py

# Download the configuration template
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/known_simulations.yaml
```

**5c. Register your experiment:**

Edit `known_simulations.yaml` to add your experiment:
```bash
vim known_simulations.yaml
```

Add an entry like this (replace paths with your actual paths):
```yaml
simulations:
  - name: "PI_2284_r1"                                              # Friendly name
    path: "/work/experiments/PI_2284_r1"                           # Experiment location
    workflow_system: "esm-tools"                                    # Workflow type
    fingerprinting_path: "/work/experiments/PI_2284_r1/.fingerprinting"  # Where we deployed
    active: true                                                    # Monitor this experiment?
    poll_interval: 300                                              # Check every 5 minutes
```

**5d. Test the daemon:**
```bash
# Run once to test
python poll.py --mode once

# If that works, run continuously
python poll.py --mode continuous --interval 60
```

**What's the daemon doing?** Every 60 seconds, it checks each active simulation in your registry. If enough time has passed (based on `poll_interval`), it runs the discovery process to update the fingerprint.

## What You've Accomplished

Congratulations! You've successfully:
1. Installed the fingerprinting tools
2. Deployed the workflow to your experiment
3. Configured it to watch your experiment
4. Tested discovery to create your first fingerprint
5. (Optionally) Set up continuous monitoring

## Understanding Your Fingerprints

Your fingerprints are saved in the `fingerprints/` directory inside `.fingerprinting/`. Each fingerprint contains:
- List of files created by your experiment
- Status of workflow phases (preparation, computation, etc.)
- Temporal information (simulation dates, observation times)
- Any errors or warnings detected

You can view them directly:
```bash
# View the latest fingerprint
cat fingerprints/PI_2284_r1/fingerprint.yaml
```

## Next Steps

Now that you have basic fingerprinting working, you can:

**Learn more about the system:**
- [Core Concepts](concepts.md) - Understand how fingerprinting works
- [Deployment Strategies](../deployment/strategies.md) - Learn about different deployment patterns
- [Error Detection](error_detection.md) - How automatic error scanning works

**Customize your setup:**
- [Workflow Watcher Interface](workflow_watcher_interface.md) - Understand the observation system
- [Implementing Watchers](implementing_watchers.md) - Create watchers for other workflow systems

**Integrate with other tools:**
- [Tellus Integration](tellus_integration.md) - Connect to the Tellus metadata system (see below)
- [Troubleshooting](troubleshooting.md) - Solutions to common problems

## Optional: Enable Tellus Integration

Tellus is a metadata tracking system that stores and manages fingerprints from multiple experiments. If you have Tellus running, you can automatically upload fingerprints.

### Step 1: Start Tellus Server

If you have Tellus installed:

```bash
# Using Docker
docker-compose up -d tellus

# Or using Python
python -m tellus.server --port 1968
```

Verify it's running:

```bash
curl http://localhost:1968/api/v0a3/health
# Expected: {"status":"healthy"}
```

### Step 2: Enable in Configuration

Add Tellus configuration to `config/config.yaml`:

```yaml
# Your existing configuration
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."
    description: "My experiment"

output_dir: "fingerprints"
enable_remote_deployment: false

# Add Tellus integration
tellus:
  enabled: true
  server_url: "http://localhost:1968/api/v0a3"
```

For authentication (optional):

```bash
export TELLUS_API_KEY="your-api-key-here"
```

### Step 3: Upload Fingerprint

Create a simple upload script `upload_to_tellus.py`:

```python
#!/usr/bin/env python3
"""Upload fingerprint to Tellus."""
import sys
import yaml
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus
)

# Load config and fingerprint
with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

expid = sys.argv[1]
with open(f'fingerprints/{expid}/fingerprint.yaml') as f:
    fingerprint = yaml.safe_load(f)

# Upload
tellus_config = load_tellus_config(config)
api = create_client_from_config(tellus_config)

result = upload_fingerprint_to_tellus(api, expid, fingerprint)
print(f"Uploaded to Tellus: {result['status']}")
```

Run it:

```bash
python upload_to_tellus.py PI_2284_r1
```

### What Gets Uploaded?

The upload includes:
- Complete fingerprint data (compressed if large)
- Key metrics as searchable attributes
- Timestamped snapshots for history
- File counts and error summaries

### Verify Upload

Check in Tellus:

```python
from workflow.scripts.tellus_client import TellusClient, TellusSimulationAPI

with TellusClient(base_url="http://localhost:1968/api/v0a3") as client:
    api = TellusSimulationAPI(client)
    sim = api.find_simulation_by_expid("PI_2284_r1")
    if sim:
        print(f"Found simulation: {sim['uid']}")
        attrs = api.get_simulation_attributes(sim['simulation_id'])
        print(f"Files: {attrs['fingerprint_file_count']}")
        print(f"Errors: {attrs['fingerprint_error_count']}")
```

### Learn More

- [Tellus Usage Guide](tellus_usage.md) - Complete usage instructions
- [Tellus Integration](tellus_integration.md) - Technical details and configuration

**Advanced deployment:**
- [Per-Simulation Deployment](../deployment/per_simulation.md) - Detailed guide for HPC environments
- [Module Composition](../deployment/snakedeploy.md) - Use as part of larger workflows
