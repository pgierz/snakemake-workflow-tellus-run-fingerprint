#!/bin/bash
# Setup script to attach fingerprinting to a simulation

set -e

# Usage info
usage() {
    cat << EOF
Usage: $0 --path /path/to/experiment --workflow-system esm-tools [OPTIONS]

Attach fingerprinting workflow to an existing simulation.

Required Arguments:
  --path PATH              Path to the experiment directory
  --workflow-system SYSTEM Workflow system (currently only "esm-tools" has complete implementation)

Optional Arguments:
  --name NAME              Simulation name (default: directory basename)
  --tag VERSION            Workflow version tag (default: v1.0.0)
  --repo URL               GitHub repository (default: pgierz/snakemake-workflow-tellus-run-fingerprint)
  --fingerprint-dir DIR    Where to deploy fingerprinting (default: .fingerprinting)
  --register               Add to known_simulations.yaml registry
  --help                   Show this help message

Examples:
  # Attach to ESM-Tools experiment
  $0 --path /work/ab0246/a270077/experiments/PI_2284_r1 \\
     --workflow-system esm-tools \\
     --register

  # Attach to Autosubmit experiment
  $0 --path /scratch/autosubmit/a000 \\
     --workflow-system autosubmit \\
     --name a000_test \\
     --register

EOF
    exit 1
}

# Default values
WORKFLOW_TAG="v1.0.0"
REPO_URL="https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint"
FINGERPRINT_DIR=".fingerprinting"
REGISTER=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --path)
            EXPERIMENT_PATH="$2"
            shift 2
            ;;
        --workflow-system)
            WORKFLOW_SYSTEM="$2"
            shift 2
            ;;
        --name)
            SIM_NAME="$2"
            shift 2
            ;;
        --tag)
            WORKFLOW_TAG="$2"
            shift 2
            ;;
        --repo)
            REPO_URL="$2"
            shift 2
            ;;
        --fingerprint-dir)
            FINGERPRINT_DIR="$2"
            shift 2
            ;;
        --register)
            REGISTER=true
            shift
            ;;
        --help)
            usage
            ;;
        *)
            echo "Unknown option: $1"
            usage
            ;;
    esac
done

# Validate required arguments
if [[ -z "$EXPERIMENT_PATH" ]]; then
    echo "Error: --path is required"
    usage
fi

if [[ -z "$WORKFLOW_SYSTEM" ]]; then
    echo "Error: --workflow-system is required"
    usage
fi

# Derive simulation name from path if not provided
if [[ -z "$SIM_NAME" ]]; then
    SIM_NAME=$(basename "$EXPERIMENT_PATH")
fi

# Check experiment exists
if [[ ! -d "$EXPERIMENT_PATH" ]]; then
    echo "Error: Experiment path does not exist: $EXPERIMENT_PATH"
    exit 1
fi

# Get absolute path
EXPERIMENT_PATH=$(cd "$EXPERIMENT_PATH" && pwd)
FINGERPRINTING_PATH="$EXPERIMENT_PATH/$FINGERPRINT_DIR"

echo "========================================="
echo "Setting up fingerprinting for simulation"
echo "========================================="
echo "Simulation:    $SIM_NAME"
echo "Path:          $EXPERIMENT_PATH"
echo "System:        $WORKFLOW_SYSTEM"
echo "Fingerprinting: $FINGERPRINTING_PATH"
echo "Version:       $WORKFLOW_TAG"
echo ""

# Check if snakedeploy is available
if ! command -v snakedeploy &> /dev/null; then
    echo "Error: snakedeploy not found. Install with: pip install snakedeploy"
    exit 1
fi

# Deploy workflow
echo "1. Deploying fingerprinting workflow..."
cd "$EXPERIMENT_PATH"

if [[ -d "$FINGERPRINT_DIR" ]]; then
    echo "   Warning: $FINGERPRINT_DIR already exists. Use --force to overwrite (not implemented yet)"
    read -p "   Remove existing deployment? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$FINGERPRINT_DIR"
    else
        echo "   Skipping deployment"
        exit 1
    fi
fi

snakedeploy deploy-workflow \
    "$REPO_URL" \
    "$FINGERPRINT_DIR" \
    --tag "$WORKFLOW_TAG"

echo "   ✓ Workflow deployed"

# Configure the workflow
echo "2. Configuring fingerprinting..."
cat > "$FINGERPRINTING_PATH/config/config.yaml" << EOF
# Auto-generated configuration for $SIM_NAME
# Generated on: $(date -Iseconds)

experiments:
  $SIM_NAME:
    workflow_system: "$WORKFLOW_SYSTEM"
    path: ".."  # Parent directory (the experiment itself)
    description: "Fingerprinting for $SIM_NAME"

output_dir: "fingerprints"
state_dir: ".watcher_state"
log_dir: "logs"

# Local monitoring (not remote deployment)
enable_remote_deployment: false

# Tellus integration (update with your Tellus instance)
tellus_api_url: "http://localhost:8000"
tellus_enabled: true

# Polling interval (seconds)
poll_interval_seconds: 300
EOF

echo "   ✓ Configuration written"

# Run discovery
echo "3. Running initial discovery..."
cd "$FINGERPRINTING_PATH"

if snakemake --cores 1 discover_all; then
    echo "   ✓ Discovery successful"
else
    echo "   ✗ Discovery failed - check configuration"
    exit 1
fi

# Register with polling daemon
if [[ "$REGISTER" == true ]]; then
    echo "4. Registering with polling daemon..."

    # Find known_simulations.yaml
    DAEMON_DIR=$(dirname "$(readlink -f "$0")")
    REGISTRY="$DAEMON_DIR/known_simulations.yaml"

    if [[ ! -f "$REGISTRY" ]]; then
        echo "   Warning: Registry not found at $REGISTRY"
        echo "   You'll need to manually add this simulation to known_simulations.yaml"
    else
        # Add to registry (basic append - could be improved)
        cat >> "$REGISTRY" << EOF

  - name: "$SIM_NAME"
    path: "$EXPERIMENT_PATH"
    workflow_system: "$WORKFLOW_SYSTEM"
    fingerprinting_path: "$FINGERPRINTING_PATH"
    active: true
    poll_interval: 300
EOF
        echo "   ✓ Added to registry: $REGISTRY"
    fi
fi

echo ""
echo "========================================="
echo "Setup complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "  1. Review config: $FINGERPRINTING_PATH/config/config.yaml"
echo "  2. Test polling:  cd $FINGERPRINTING_PATH && snakemake poll_status_all"
echo "  3. Extract:       cd $FINGERPRINTING_PATH && snakemake extract_all"
echo ""
if [[ "$REGISTER" == true ]]; then
    echo "This simulation will now be polled by the daemon."
else
    echo "To enable automatic polling, add this simulation to known_simulations.yaml"
fi
echo ""
