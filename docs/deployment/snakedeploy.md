# Snakedeploy Integration

```{warning}
**Implementation Status**: While snakedeploy integration is architecturally correct, many Snakemake rules referenced in examples (like `extract_all`, `extract_fingerprint`, `register_with_tellus`) do not have implementing scripts yet. Only `discover_all` and `discover_experiment` currently work. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md).
```

This document explains how to use **snakedeploy** to deploy the fingerprinting workflow and compose it with other workflows.

## What is Snakedeploy?

Snakedeploy is a tool for:
- ✅ Deploying **published Snakemake workflows from GitHub**
- ✅ Using them as **modules** in your own workflows
- ✅ **Version pinning** for reproducibility
- ✅ Managing workflow **dependencies**

**Snakedeploy is NOT** for deploying workflows to remote HPC systems (use SSH/rsync for that).

## Installation

```bash
pip install snakedeploy
# or
conda install -c bioconda snakedeploy
```

## Use Case 1: Deploy This Workflow as a Module

Other users can deploy your workflow and use it in their projects:

```bash
# Deploy the fingerprinting workflow from GitHub
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  my-project/modules/fingerprinting \
  --tag v1.0.0
```

This creates:
```
my-project/
└── modules/
    └── fingerprinting/
        ├── workflow/
        │   └── Snakefile  # Declares the module
        └── config/
            └── config.yaml
```

### Using the Deployed Module

In your main workflow (`my-project/workflow/Snakefile`):

```python
# Import the fingerprinting workflow as a module
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
    config: config["fingerprinting"]

# Use rules from the fingerprinting workflow
use rule * from fingerprinting as fingerprinting_*

# Override configuration
rule all:
    input:
        # Use fingerprinting workflow rules
        rules.fingerprinting_discover_all.output,
        rules.fingerprinting_extract_all.output,
        # Your own rules
        "results/my_analysis.txt"

# Pass configuration to the module
configfile: "config/config.yaml"
```

Configuration (`my-project/config/config.yaml`):
```yaml
fingerprinting:
  experiments:
    my_experiment:
      workflow_system: "esm-tools"  # Only "esm-tools" has complete implementation
      path: "/work/experiments/my_exp"
  output_dir: "fingerprints"
  state_dir: ".watcher_state"
  log_dir: "logs"
  enable_remote_deployment: false  # Must be false (deployment.smk removed)
  tellus_api_url: "http://localhost:8000"
  tellus_enabled: false  # Tellus integration not yet implemented
```

## Use Case 2: Compose Multiple Workflows

Combine fingerprinting with other published workflows:

```bash
cd my-climate-analysis-project

# Deploy fingerprinting workflow
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  modules/fingerprinting \
  --tag v1.0.0

# Deploy ESM archival workflow
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-esm-archival \
  modules/archival \
  --tag v2.1.0

# Deploy analysis workflow
snakedeploy deploy-workflow \
  https://github.com/climate-workflows/analysis-pipeline \
  modules/analysis \
  --tag v3.0.0
```

Main workflow (`workflow/Snakefile`):
```python
# Import all modules
module fingerprinting:
    snakefile: "../modules/fingerprinting/workflow/Snakefile"
    config: config["fingerprinting"]

module archival:
    snakefile: "../modules/archival/workflow/Snakefile"
    config: config["archival"]

module analysis:
    snakefile: "../modules/analysis/workflow/Snakefile"
    config: config["analysis"]

# Use all modules
use rule * from fingerprinting as fingerprinting_*
use rule * from archival as archival_*
use rule * from analysis as analysis_*

# Orchestrate the pipeline
rule all:
    input:
        # 1. Fingerprint experiments
        rules.fingerprinting_extract_all.output,
        # 2. Archive them
        rules.archival_create_all_archives.output,
        # 3. Analyze
        rules.analysis_generate_plots.output

# Chain workflows together
rule process_fingerprint:
    input:
        fingerprint=rules.fingerprinting_extract_fingerprint.output.fingerprint_yaml
    output:
        processed="results/{experiment_id}/processed.json"
    script:
        "scripts/process_fingerprint.py"

rule create_archive_from_fingerprint:
    input:
        fingerprint=rules.fingerprinting_extract_fingerprint.output.fingerprint_yaml,
        processed="results/{experiment_id}/processed.json"
    output:
        archive="archives/{experiment_id}.tar.gz"
    params:
        archival_config=lambda w: config["archival"]
    module: archival
    wrapper:
        "rules/create_archive"
```

## Use Case 3: Publish Your Workflow for Others

To make your workflow snakedeploy-compatible:

### 1. Create Proper Structure

```
snakemake-workflow-tellus-run-fingerprint/
├── workflow/
│   ├── Snakefile           # Main workflow
│   ├── rules/              # Rule modules
│   └── scripts/            # Scripts
├── config/
│   └── config.yaml         # Default config
├── .test/                  # Test data
│   ├── config/
│   └── data/
└── README.md
```

### 2. Add `.snakedeploy.yaml`

```yaml
# .snakedeploy.yaml
deploy:
  # Minimum Snakemake version
  snakemake: ">=7.32.0"

  # Default configuration to copy
  default_config: config/config.yaml

  # Environment specification
  conda: workflow/envs/environment.yaml

  # Wrapper version (optional)
  wrapper_prefix: "v1.0.0"
```

### 3. Version Tag and Release

```bash
git tag -a v1.0.0 -m "First stable release"
git push origin v1.0.0
```

### 4. Document Deployment

In `README.md`:
```markdown
## Deployment with Snakedeploy

Deploy this workflow to your project:

\`\`\`bash
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  path/to/destination \
  --tag v1.0.0
\`\`\`

Then use as a module in your workflow.
```

## Use Case 4: Remote HPC Deployment (Manual)

**Note**: Snakedeploy doesn't deploy TO remote systems. For HPC deployment:

```bash
# ON the HPC system (after SSH)
ssh levante.dkrz.de

# Use snakedeploy to download the workflow
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  /work/ab0246/a270077/tellus-watcher \
  --tag v1.0.0

# Configure
cd /work/ab0246/a270077/tellus-watcher
vim config/config.yaml

# Run
snakemake --profile slurm discover_all
```

Or automate via SSH from your laptop:
```bash
# Deploy script
ssh levante.dkrz.de << 'EOF'
  cd /work/ab0246/a270077
  snakedeploy deploy-workflow \
    https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
    tellus-watcher \
    --tag v1.0.0

  cd tellus-watcher
  snakemake --profile slurm discover_all
EOF
```

## Workflow Module Pattern

The recommended pattern for using deployed workflows:

```
Main Project
├── workflow/
│   └── Snakefile              # Your orchestration workflow
├── config/
│   └── config.yaml            # Your configuration
├── modules/                   # Deployed workflows (gitignored)
│   ├── fingerprinting/        # Deployed via snakedeploy
│   ├── archival/              # Deployed via snakedeploy
│   └── analysis/              # Deployed via snakedeploy
└── .gitignore                 # modules/* (don't commit deployed workflows)
```

`.gitignore`:
```
modules/*
!modules/.gitkeep
```

`Makefile` for setup:
```makefile
.PHONY: setup
setup:
	snakedeploy deploy-workflow \
		https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
		modules/fingerprinting \
		--tag v1.0.0
	snakedeploy deploy-workflow \
		https://github.com/pgierz/snakemake-workflow-esm-archival \
		modules/archival \
		--tag v2.1.0
```

Users run:
```bash
git clone https://github.com/yourname/your-project.git
cd your-project
make setup  # Deploys all workflow modules
snakemake --cores 4
```

## Best Practices

1. **Version Pinning**: Always use `--tag` to ensure reproducibility
   ```bash
   snakedeploy deploy-workflow ... --tag v1.0.0  # Good
   snakedeploy deploy-workflow ...               # Bad (uses latest)
   ```

2. **Module Namespacing**: Use prefixes to avoid rule name conflicts
   ```python
   use rule * from fingerprinting as fp_*
   use rule * from archival as arch_*
   ```

3. **Configuration Isolation**: Pass module configs separately
   ```yaml
   fingerprinting:
     experiments: {...}
   archival:
     experiments: {...}
   ```

4. **Don't Commit Modules**: Add `modules/*` to `.gitignore`

5. **Document Versions**: In your `README.md`, list module versions
   ```markdown
   ## Dependencies
   - fingerprinting: v1.0.0
   - archival: v2.1.0
   ```

## Python API

You can also use snakedeploy programmatically:

```python
from snakedeploy.deploy import deploy

deploy(
    url="https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint",
    dest_path="modules/fingerprinting",
    tag="v1.0.0",
    force=True  # Overwrite existing
)
```

In a setup script:
```python
#!/usr/bin/env python3
"""Setup script to deploy all workflow modules."""

from snakedeploy.deploy import deploy

MODULES = [
    {
        "name": "fingerprinting",
        "url": "https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint",
        "tag": "v1.0.0",
    },
    {
        "name": "archival",
        "url": "https://github.com/pgierz/snakemake-workflow-esm-archival",
        "tag": "v2.1.0",
    },
]

for module in MODULES:
    print(f"Deploying {module['name']}...")
    deploy(
        url=module["url"],
        dest_path=f"modules/{module['name']}",
        tag=module["tag"],
        force=True
    )
    print(f"✓ {module['name']} deployed")

print("\n✨ All modules deployed successfully!")
```

## Comparison: Snakedeploy vs Manual Remote Deployment

| Feature | Snakedeploy | Manual SSH/Rsync |
|---------|-------------|------------------|
| Download from GitHub | ✅ Yes | ❌ Manual git clone |
| Version pinning | ✅ Built-in | ❌ Manual git checkout |
| Module composition | ✅ First-class | ❌ Custom wrapper |
| Remote HPC deployment | ❌ No | ✅ Yes |
| Conda env management | ✅ Yes | ❌ Manual |
| Use case | Workflow composition | Remote execution |

**Recommendation**: Use **both**!
- Snakedeploy for workflow composition and dependency management
- SSH/rsync for deploying to remote HPC systems
