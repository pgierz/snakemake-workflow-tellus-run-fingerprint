# Per-Simulation Deployment Pattern

```{warning}
**Implementation Status**: The per-simulation deployment pattern is partially implemented. The polling daemon (`poll.py`) exists and works. However, many Snakemake rules referenced in this document (like `poll_status_all`, `register_with_tellus`) do not have implementing scripts yet. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md) for current status.
```

This document describes the **per-simulation deployment** pattern where each experiment has its own fingerprinting instance, and a central polling daemon orchestrates them all.

## Architecture Overview

```
HPC System (e.g., Levante)
│
├── Experiment 1
│   ├── config/                      # Original experiment files
│   ├── outdata/
│   ├── restart/
│   └── .fingerprinting/             # Deployed via snakedeploy
│       ├── workflow/Snakefile
│       ├── config/config.yaml       # Points to ".." (parent dir)
│       ├── .watcher_state/
│       └── fingerprints/            # This experiment's fingerprints
│           ├── experiment_1/
│           │   ├── fingerprint.yaml
│           │   └── fingerprint.json
│           └── ...
│
├── Experiment 2
│   ├── config/
│   ├── outdata/
│   └── .fingerprinting/             # Its own watcher instance
│       └── fingerprints/
│
├── Experiment 3
│   └── .fingerprinting/
│
└── .tellus-polling-daemon/          # Central orchestration
    ├── known_simulations.yaml       # Registry of all experiments
    ├── poll.py                      # Polling script
    ├── logs/                        # Daemon logs
    └── central_fingerprints/        # Optional: aggregated copies
        ├── experiment_1/
        ├── experiment_2/
        └── experiment_3/
```

## Workflow

### 1. Per-Simulation Deployment

Each experiment gets its own fingerprinting instance:

```bash
# For each experiment on the HPC:
cd /work/ab0246/a270077/experiments/PI_2284_r1

# Deploy fingerprinting workflow
snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting \
  --tag v1.0.0

# Configure to watch parent directory
cd .fingerprinting
cat > config/config.yaml << EOF
# Per-simulation deployment config schema
# (Different from the config/config.yaml template for HSM archival)
experiments:
  PI_2284_r1:
    workflow_system: "esm-tools"  # Only "esm-tools" has complete implementation
    path: ".."  # Parent directory
    description: "Pre-industrial control run"

output_dir: "fingerprints"
state_dir: ".watcher_state"
log_dir: "logs"
enable_remote_deployment: false  # Must be false (deployment.smk removed)
EOF

# Test discovery
snakemake discover_all
```

### 2. Register with Polling Daemon

Add the experiment to the central registry:

```yaml
# .tellus-polling-daemon/known_simulations.yaml
simulations:
  - name: "PI_2284_r1"
    path: "/work/ab0246/a270077/experiments/PI_2284_r1"
    workflow_system: "esm-tools"
    fingerprinting_path: "/work/ab0246/a270077/experiments/PI_2284_r1/.fingerprinting"
    active: true
    poll_interval: 300  # Poll every 5 minutes

  - name: "CMIP6_historical"
    path: "/work/ab0246/a270077/experiments/CMIP6_historical"
    workflow_system: "esm-tools"
    fingerprinting_path: "/work/ab0246/a270077/experiments/CMIP6_historical/.fingerprinting"
    active: true
    poll_interval: 300

  # ... more experiments
```

### 3. Run Polling Daemon

The daemon loops through all registered simulations:

```bash
# One-time poll
python .tellus-polling-daemon/poll.py --mode once

# Continuous daemon (runs forever)
python .tellus-polling-daemon/poll.py --mode continuous --interval 60

# Or via cron (hourly)
0 * * * * cd /work/ab0246/a270077/.tellus-polling-daemon && python poll.py --mode once
```

**What the daemon does**:
1. Reads `known_simulations.yaml`
2. For each active simulation:
   - Checks if poll interval has elapsed
   - If yes: `cd <fingerprinting_path> && snakemake discover_all` (or custom command)
   - Optionally copies fingerprints to central repository
   - Optionally registers with Tellus (when implemented)
3. Sleeps and repeats

## Automated Setup Script

We provide a helper script to automate deployment:

```bash
# Setup single simulation
./polling-daemon/setup_simulation.sh \
  --path /work/ab0246/a270077/experiments/PI_2284_r1 \
  --workflow-system esm-tools \
  --register

# What it does:
# 1. Runs snakedeploy to deploy workflow
# 2. Generates config pointing to experiment
# 3. Runs initial discovery
# 4. Adds to known_simulations.yaml (if --register)
```

Batch setup for multiple experiments:

```bash
# setup_all_experiments.sh
for exp_dir in /work/ab0246/a270077/experiments/*/; do
    ./polling-daemon/setup_simulation.sh \
        --path "$exp_dir" \
        --workflow-system esm-tools \
        --register
done
```

## Benefits of This Pattern

### ✅ Isolation
- Each experiment has its own watcher instance
- Configuration is local to the experiment
- No interference between experiments

### ✅ Discoverability
- `ls experiments/*/`.fingerprinting` shows all monitored experiments
- Easy to see which experiments are being tracked
- Clear 1:1 relationship

### ✅ Flexibility
- Different workflows can have different polling intervals
- Can pause/resume monitoring per-simulation (set `active: false`)
- Easy to add/remove experiments from monitoring

### ✅ Scalability
- Daemon only polls active experiments
- Each watcher is lightweight (just reads local files)
- Can run hundreds of watchers on same system

### ✅ Portability
- Entire experiment (including fingerprinting) can be moved/archived together
- `tar czf experiment.tar.gz experiment/` includes fingerprints

## Example: Full Setup on HPC

```bash
# SSH to HPC
ssh levante.dkrz.de

# Create daemon directory
mkdir -p ~/.tellus-polling-daemon
cd ~/.tellus-polling-daemon

# Download daemon files
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/poll.py
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/known_simulations.yaml
wget https://raw.githubusercontent.com/pgierz/snakemake-workflow-tellus-run-fingerprint/main/polling-daemon/setup_simulation.sh
chmod +x poll.py setup_simulation.sh

# Configure daemon
vim known_simulations.yaml  # Set central_repository path, Tellus URL, etc.

# Attach fingerprinting to experiments
./setup_simulation.sh \
  --path /work/ab0246/a270077/experiments/PI_2284_r1 \
  --workflow-system esm-tools \
  --register

./setup_simulation.sh \
  --path /work/ab0246/a270077/experiments/CMIP6_historical \
  --workflow-system esm-tools \
  --register

# Test daemon
python poll.py --mode once --verbose

# Set up cron job
crontab -e
# Add:
# */30 * * * * cd ~/.tellus-polling-daemon && python poll.py --mode once >> logs/cron.log 2>&1
```

## Comparison: Per-Simulation vs Central Watcher

| Aspect | Per-Simulation (This) | Central Watcher |
|--------|----------------------|-----------------|
| Deployment | One per experiment | One for all experiments |
| Configuration | Local to experiment | Central config with all experiments |
| Discoverability | Easy (check `.fingerprinting/`) | Must check central config |
| Isolation | Full isolation | Shared state |
| Portability | Move experiment with fingerprints | Fingerprints separate from data |
| Complexity | Slightly higher (multiple instances) | Lower (single instance) |
| Use Case | **Long-lived experiments** | **Temporary monitoring** |

## Monitoring and Management

### Check Daemon Status

```bash
# Is daemon running?
ps aux | grep poll.py

# Check logs
tail -f ~/.tellus-polling-daemon/logs/poll.log

# Check last poll times
python -c "
import yaml
with open('known_simulations.yaml') as f:
    cfg = yaml.safe_load(f)
for sim in cfg['simulations']:
    print(f\"{sim['name']}: active={sim.get('active', True)}\")
"
```

### Pause/Resume Monitoring

```bash
# Pause specific experiment
vim known_simulations.yaml
# Set: active: false

# Resume
# Set: active: true
```

### View Fingerprints

```bash
# View fingerprints for specific experiment
ls /work/ab0246/a270077/experiments/PI_2284_r1/.fingerprinting/fingerprints/

# View central aggregated fingerprints
ls ~/.tellus-polling-daemon/central_fingerprints/

# View latest fingerprint
cat /work/.../experiments/PI_2284_r1/.fingerprinting/fingerprints/PI_2284_r1/fingerprint.yaml
```

### Update Workflow Version

```bash
# Update fingerprinting workflow for single experiment
cd /work/ab0246/a270077/experiments/PI_2284_r1
rm -rf .fingerprinting

snakedeploy deploy-workflow \
  https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint \
  .fingerprinting \
  --tag v1.1.0  # New version

# Update for all experiments
for exp in /work/ab0246/a270077/experiments/*/; do
    cd "$exp"
    if [[ -d .fingerprinting ]]; then
        rm -rf .fingerprinting
        snakedeploy deploy-workflow ... .fingerprinting --tag v1.1.0
    fi
done
```

## Integration with Tellus

The daemon can automatically register fingerprints with Tellus:

```yaml
# known_simulations.yaml
daemon:
  tellus_api_url: "http://localhost:8000"
  tellus_auto_register: true  # Enable auto-registration
```

When enabled (and implemented), after each successful poll, the daemon will:
1. Trigger `snakemake register_with_tellus` in the fingerprinting workflow
2. Create/update `SimulationEntity` in Tellus
3. Register `LocationEntity` mappings
4. Update file catalog

**Note**: Tellus integration scripts are not yet implemented.

## Systemd Service (Alternative to Cron)

For production use, run daemon as systemd service:

```ini
# ~/.config/systemd/user/tellus-polling.service
[Unit]
Description=Tellus Simulation Polling Daemon
After=network.target

[Service]
Type=simple
WorkingDirectory=%h/.tellus-polling-daemon
ExecStart=/usr/bin/python3 %h/.tellus-polling-daemon/poll.py --mode continuous --interval 60
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

Enable and start:
```bash
systemctl --user daemon-reload
systemctl --user enable tellus-polling.service
systemctl --user start tellus-polling.service

# Check status
systemctl --user status tellus-polling.service

# View logs
journalctl --user -u tellus-polling.service -f
```

## Best Practices

1. **Consistent Naming**: Use consistent experiment names across registry and fingerprinting config
2. **Version Pinning**: Always use `--tag` with snakedeploy
3. **Regular Updates**: Periodically update to newer workflow versions
4. **Monitor Logs**: Check daemon logs for failed polls
5. **Backup Registry**: Keep `known_simulations.yaml` under version control
6. **Test First**: Always test with `--mode once` before enabling continuous mode
7. **Resource Limits**: Don't poll too frequently (< 1 minute per experiment)

## Troubleshooting

### Problem: Experiment not being polled

```bash
# Check it's in registry
grep -A5 "experiment_name" ~/.tellus-polling-daemon/known_simulations.yaml

# Check it's active
# Should see: active: true

# Check daemon is running
ps aux | grep poll.py

# Manually trigger poll (use discover_all for now)
cd /path/to/experiment/.fingerprinting
snakemake discover_all
```

### Problem: Fingerprinting path not found

```bash
# Verify deployment
ls -la /path/to/experiment/.fingerprinting/

# Re-deploy if missing
./polling-daemon/setup_simulation.sh --path /path/to/experiment --workflow-system esm-tools
```

### Problem: Poll timing out

```bash
# Increase timeout in poll.py
# Or check what's slow:
cd /path/to/experiment/.fingerprinting
time snakemake discover_all --verbose
```

## Summary

The **per-simulation deployment pattern** is ideal when:
- ✅ You have multiple long-lived experiments
- ✅ You want clear experiment → fingerprint mapping
- ✅ Experiments may be archived/moved together
- ✅ Different experiments need different poll intervals
- ✅ You want isolation between experiments

Use **central watcher** pattern instead when:
- You have many temporary experiments
- You want simpler configuration management
- All experiments can use same polling schedule
- Centralized state management preferred
