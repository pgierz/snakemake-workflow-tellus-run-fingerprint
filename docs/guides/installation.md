# Installation Guide

This guide covers everything you need to install and verify the fingerprinting workflow system.

## Prerequisites

Before installing, make sure you have:

### System Requirements
- **Operating System**: Linux or macOS (Windows Subsystem for Linux also works)
- **HPC Access**: For production use, you'll typically run this on an HPC system
- **Python**: Version 3.9 or later
- **Internet Access**: Required to download the workflow from GitHub

### Skill Requirements
- Basic command line knowledge
- Familiarity with pip or conda package management
- Basic understanding of your HPC environment (if deploying there)

### What You're Installing

You'll be installing three main components:

1. **Snakemake** (7.32+): Workflow management system that orchestrates the fingerprinting process
2. **snakedeploy**: Tool for deploying Snakemake workflows from GitHub repositories
3. **PyYAML**: Python library for parsing YAML configuration files

## Installation Methods

Choose the method that best fits your environment:

### Method 1: Using pip (Simplest)

This is the quickest method and works in most environments:

```bash
# Install all required packages
pip install snakemake snakedeploy pyyaml

# If you don't have pip, install it first:
# python -m ensurepip --upgrade
```

**When to use pip:**
- You have a modern Python installation
- You're installing in a virtual environment
- You prefer lightweight installations

### Method 2: Using conda/mamba (Recommended for HPC)

Conda provides better dependency management and is commonly used on HPC systems:

```bash
# Using conda
conda install -c conda-forge -c bioconda snakemake snakedeploy pyyaml

# OR using mamba (faster alternative to conda)
mamba install -c conda-forge -c bioconda snakemake snakedeploy pyyaml
```

**When to use conda:**
- Your HPC system uses module environments
- You need reproducible environments
- You want to isolate dependencies

**Creating a dedicated environment (recommended):**
```bash
# Create a new environment
conda create -n fingerprinting -c conda-forge -c bioconda python=3.9 snakemake snakedeploy pyyaml

# Activate it
conda activate fingerprinting

# You can now use the tools
```

### Method 3: Using pixi (Modern alternative)

Pixi is a modern package manager that's becoming popular for HPC workflows:

**Note:** There is currently no `pixi.toml` file in this repository, so you'll need to create one.

**Step 1: Create pixi.toml**
```bash
cd your-project-directory
cat > pixi.toml << 'EOF'
[project]
name = "tellus-fingerprinting"
channels = ["conda-forge", "bioconda"]
platforms = ["linux-64", "osx-arm64"]

[dependencies]
python = ">=3.9"
snakemake = ">=7.32"
snakedeploy = "*"
pyyaml = "*"
EOF
```

**Step 2: Install with pixi**
```bash
pixi install
```

**When to use pixi:**
- You want fast, reproducible environments
- You're familiar with modern Rust-based tools
- You prefer declarative configuration

## Verify Installation

After installation, verify everything works correctly:

```bash
# Check Snakemake
snakemake --version
# Expected: 7.32.0 or higher

# Check snakedeploy
snakedeploy --version
# Expected: Any recent version (e.g., 0.9.0+)

# Check PyYAML
python -c "import yaml; print(f'PyYAML version: {yaml.__version__}')"
# Expected: Any recent version (e.g., 6.0+)
```

**All commands should complete without errors and show version numbers.**

### Troubleshooting Installation

**Problem: "command not found" for snakemake or snakedeploy**
- Solution: Make sure your PATH includes the installation directory
- For pip: `which snakemake` should show the location
- For conda: Make sure your environment is activated

**Problem: Version too old**
- Solution: Upgrade the packages:
  ```bash
  pip install --upgrade snakemake snakedeploy pyyaml
  # or
  conda update snakemake snakedeploy pyyaml
  ```

**Problem: Permission denied**
- Solution: Use `--user` flag with pip:
  ```bash
  pip install --user snakemake snakedeploy pyyaml
  ```

**Problem: Import errors when running Python code**
- Solution: Make sure you're using the same Python that installed the packages:
  ```bash
  which python
  which pip
  # These should be in the same directory
  ```

## HPC-Specific Considerations

If you're installing on an HPC system:

### Using Module Systems

Many HPC systems use environment modules. Check if Snakemake is already available:

```bash
# Search for available modules
module avail snakemake
module avail python

# Load if available
module load snakemake
module load python/3.9
```

### Installing in Home Directory

HPC systems often have limited space in home directories. Consider:

```bash
# Check your quota
quota -s

# Install to a work directory instead
pip install --prefix=/work/your-username/software snakemake snakedeploy pyyaml

# Add to PATH
export PATH="/work/your-username/software/bin:$PATH"
export PYTHONPATH="/work/your-username/software/lib/python3.9/site-packages:$PYTHONPATH"
```

### Creating a Persistent Environment

For long-term use, create a conda environment in your work directory:

```bash
# Create environment in work directory
conda create --prefix /work/your-username/envs/fingerprinting python=3.9 snakemake snakedeploy pyyaml

# Activate it
conda activate /work/your-username/envs/fingerprinting

# Add to your .bashrc for automatic loading
echo "conda activate /work/your-username/envs/fingerprinting" >> ~/.bashrc
```

## Optional Dependencies

These are not required but may be useful:

### For Advanced Error Detection
```bash
pip install chardet  # Better encoding detection for log files
```

### For Development
```bash
pip install pytest black flake8  # Testing and code formatting
```

### For Visualization
```bash
pip install matplotlib pandas  # If you want to visualize fingerprints
```

## What's Next?

Now that you have the tools installed:

1. **Get Started**: Follow the [Quick Start Guide](quick_start.md) to deploy your first fingerprinting workflow
2. **Understand Concepts**: Read [Core Concepts](concepts.md) to understand how it works
3. **Choose Deployment**: Review [Deployment Strategies](../deployment/strategies.md) to pick the right pattern

## Getting Help

If you encounter installation issues:

1. Check the [Troubleshooting Guide](troubleshooting.md)
2. Verify your Python version: `python --version` (must be 3.9+)
3. Check if you're behind a proxy (common on HPC systems)
4. Open an issue on [GitHub](https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/issues)
