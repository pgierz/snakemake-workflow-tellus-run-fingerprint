# Testing Configuration

This directory contains test configurations for the Snakemake workflow.

## Usage

To run the workflow with the test configuration, use one of these approaches:

### Option 1: Environment Variable (Recommended)
```bash
export SNAKEMAKE_CONFIG_PATH=".test/config/config.yaml"
snakemake --cores all --use-conda
```

### Option 2: Command-line Override
```bash
snakemake --configfile .test/config/config.yaml --cores all --use-conda
```

## CI/CD Integration

The test configuration is designed to be used in continuous integration workflows. It uses minimal settings and test data paths to ensure fast execution without requiring actual ESM data or HSM access.

## Test Configuration Features

- Small block sizes for faster processing
- Local file system paths instead of HSM
- Simplified component structure
- Testing flags to skip HSM operations