# Deployment Strategies

```{warning}
**Implementation Status**: While both deployment patterns are architecturally designed and documented, many Snakemake workflow features referenced in this guide are not yet implemented. The polling daemon works, and `discover_all` rule works, but most other Snakemake rules lack implementing scripts. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md).
```

This workflow supports **two deployment patterns**, each suited for different use cases.

## Pattern Overview

| Pattern | Use Case | Where It Runs |
|---------|----------|---------------|
| **Per-Simulation** | Monitor experiments on HPC | Each experiment directory on HPC |
| **Module Composition** | Integrate into larger workflows | Your workflow project |

## Pattern 1: Per-Simulation Deployment (Recommended for HPC)

**Use when**: You want to monitor experiments running on HPC systems

### Architecture

```
HPC System (e.g., Levante)
│
├── /work/ab0246/a270077/experiments/PI_2284_r1/
│   ├── config/                      # Original experiment files
│   ├── outdata/
│   ├── restart/
│   └── .fingerprinting/             # Deployed via snakedeploy
│       ├── workflow/Snakefile
│       ├── config/config.yaml       # Points to ".." (parent dir)
│       └── fingerprints/            # Generated fingerprints
│
├── /work/ab0246/a270077/experiments/CMIP6_historical/
│   └── .fingerprinting/             # Each experiment has its own
│
└── ~/.tellus-polling-daemon/        # Central daemon
    ├── poll.py
    └── known_simulations.yaml       # Registry of all experiments
```

### Setup Steps

**1. SSH into your HPC system**
```bash
ssh levante.dkrz.de
```

**2. Navigate to experiment directory**
```bash
cd /work/ab0246/a270077/experiments/PI_2284_r1
```

**3. Deploy fingerprinting workflow with snakedeploy**
```bash
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting \
  --tag v1.0.0
```

**4. Configure to watch parent directory**
```bash
cd .fingerprinting
cat > config/config.yaml << EOF
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"
    path: ".."  # Parent directory
    description: "Pre-industrial control run"

output_dir: "fingerprints"
EOF
```

**5. Test discovery**
```bash
snakemake discover_all
```

**6. (Optional) Register with polling daemon**
```bash
# Create daemon directory
mkdir -p ~/.tellus-polling-daemon
cd ~/.tellus-polling-daemon

# Download daemon files
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/poll.py
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/known_simulations.yaml

# Add experiment to registry
vim known_simulations.yaml
```

### Benefits

✅ **Isolation** - Each experiment has its own watcher instance
✅ **Portability** - Archive experiment with its fingerprints together
✅ **Scalability** - Hundreds of experiments can coexist
✅ **Version Control** - Pin different versions per experiment
✅ **Discoverability** - Easy to see which experiments are monitored

### See Also

Full documentation: [Per-Simulation Deployment](per_simulation.md)

---

## Pattern 2: Module Composition

**Use when**: You want to integrate fingerprinting into a larger Snakemake workflow

### Architecture

```
Your Project Directory
│
├── workflow/
│   └── Snakefile                    ← Your main workflow
├── config/
│   └── config.yaml                  ← Your config
└── modules/                         ← Deployed modules (gitignored)
    ├── fingerprinting/              ← Downloaded via snakedeploy
    │   ├── workflow/Snakefile
    │   └── config/config.yaml
    └── archival/                    ← Other modules
        └── workflow/Snakefile
```

### Setup Steps

**1. Deploy the fingerprinting module**
```bash
cd my-climate-pipeline

snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  modules/fingerprinting \
  --tag v1.0.0
```

**2. Import in your workflow**
```python
# workflow/Snakefile
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
    config: config["fingerprinting"]

# Import all rules with prefix
use rule * from fingerprinting as fp_*

rule all:
    input:
        rules.fp_extract_all.output,  # Fingerprinting output
        "results/my_analysis.txt"      # Your workflow output
```

**3. Configure in your config**
```yaml
# config/config.yaml
fingerprinting:
  experiments:
    my_exp:
      workflow_system: "esm-tools"  # Only "esm-tools" has complete implementation
      path: "/work/experiments/my_exp"
  output_dir: "fingerprints"
  state_dir: ".watcher_state"
  log_dir: "logs"
  enable_remote_deployment: false  # Must be false (deployment.smk removed)
  tellus_api_url: "http://localhost:8000"
  tellus_enabled: false  # Tellus integration not yet implemented
```

**4. Run your workflow**
```bash
snakemake --cores 4
# Runs both fingerprinting and your analysis
```

### Benefits

✅ **Integration** - Combine with archival, analysis, visualization workflows
✅ **Version Pinning** - Use `--tag` for reproducible builds
✅ **Dependency Management** - Snakemake handles execution order
✅ **Configuration** - Override module settings from your config
✅ **Easy Updates** - Redeploy with new tag to update

### Example: Multi-Module Pipeline

Combine fingerprinting with other workflows:

```bash
# Deploy multiple modules
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  modules/fingerprinting --tag v1.0.0

snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-esm-archival \
  modules/archival --tag v2.1.0
```

Use both in your workflow:

```python
# workflow/Snakefile
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
    config: config["fingerprinting"]

module archival:
    snakefile: "../modules/archival/workflow/Snakefile"
    config: config["archival"]

use rule * from fingerprinting as fp_*
use rule * from archival as arch_*

rule all:
    input:
        rules.fp_extract_all.output,    # Fingerprints
        rules.arch_archive_all.output   # Archived data
```

### See Also

Full documentation: [Snakedeploy Integration](snakedeploy.md)

---

## Comparison

| Aspect | Per-Simulation | Module Composition |
|--------|----------------|-------------------|
| **Deployment** | One per experiment (on HPC) | One per project (local or HPC) |
| **Use Case** | Long-lived experiment monitoring | Integrated data pipeline |
| **Location** | Each experiment directory | Project modules/ directory |
| **Configuration** | Local to experiment | Central project config |
| **Scalability** | Hundreds of experiments | Single workflow |
| **Portability** | Archive with experiment | Part of project |
| **Updates** | Per-experiment version pinning | Project-wide version pinning |
| **Orchestration** | Polling daemon | Snakemake workflow |

## Choosing a Pattern

### Use **Per-Simulation** when:
- ✅ Running on HPC with many experiments
- ✅ Experiments are long-lived (months/years)
- ✅ Each experiment needs independent monitoring
- ✅ You want to archive experiments with their fingerprints
- ✅ Different experiments may need different workflow versions

### Use **Module Composition** when:
- ✅ Building an integrated data pipeline
- ✅ Combining fingerprinting with archival/analysis/visualization
- ✅ Running a single experiment or small set
- ✅ You want centralized configuration
- ✅ Fingerprinting is one step in a larger workflow

## Can I Use Both?

**Yes!** You can use both patterns simultaneously:

1. Deploy per-simulation on HPC for monitoring running experiments
2. Use module composition in your analysis pipeline to process fingerprints

Example:
```bash
# On HPC: Monitor experiments with per-simulation pattern
ssh levante.dkrz.de
cd /work/experiments/PI_2284_r1
snakedeploy deploy-workflow ... .fingerprinting

# On laptop: Analysis pipeline with module composition
cd my-analysis-project
snakedeploy deploy-workflow ... modules/fingerprinting
# Your workflow imports fingerprinting module and processes collected fingerprints
```

## Further Reading

- [Per-Simulation Deployment Guide](per_simulation.md)
- [Snakedeploy Integration Guide](snakedeploy.md)
- [Quick Start](../guides/quick_start.md)
