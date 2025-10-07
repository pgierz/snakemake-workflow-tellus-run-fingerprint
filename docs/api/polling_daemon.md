# Polling Daemon API Reference

API reference for the per-simulation polling daemon.

## SimulationPoller

Main daemon class for polling multiple simulations.

```python
class SimulationPoller:
    """Daemon that polls multiple simulation fingerprinting instances."""
```

### Constructor

```python
def __init__(self, config_path: Path = Path("known_simulations.yaml"))
```

**Parameters:**
- `config_path` (Path): Path to simulation registry YAML file

**Example:**
```python
poller = SimulationPoller(
    config_path=Path("~/.tellus-polling-daemon/known_simulations.yaml")
)
```

### Methods

#### reload_config()

```python
def reload_config(self) -> None:
    """Reload configuration (for picking up new simulations)."""
```

Reloads the configuration from the YAML file. Useful for picking up newly registered simulations.

**Example:**
```python
# Configuration is automatically loaded on initialization
poller = SimulationPoller(config_path)

# Later, reload to pick up new simulations
poller.reload_config()
```

#### get_active_simulations()

```python
def get_active_simulations(self) -> List[Dict[str, Any]]:
    """Get list of active simulations to poll."""
```

**Returns:** List of simulation configuration dictionaries

**Example:**
```python
simulations = poller.get_active_simulations()
print(f"Found {len(simulations)} active simulations")
```

#### should_poll()

```python
def should_poll(self, simulation: Dict[str, Any]) -> bool:
    """
    Check if simulation should be polled now based on interval.
    """
```

**Parameters:**
- `simulation` (Dict): Simulation configuration dictionary

**Returns:** True if enough time has passed since last poll

#### poll_simulation()

```python
def poll_simulation(self, simulation: Dict[str, Any]) -> bool:
    """Poll a single simulation by triggering its fingerprinting workflow."""
```

**Parameters:**
- `simulation` (Dict): Simulation configuration dictionary

**Returns:** True if poll succeeded, False otherwise

**Implementation Details:**
- Runs `snakemake --directory {fingerprinting_path} --cores 1 poll_status_all`
- Has a 5-minute (300 second) timeout for the subprocess
- Optionally collects fingerprints to central repo if `daemon.collect_on_poll` is enabled

**Example:**
```python
simulation = {
    "name": "PI_2284_r1",
    "path": "/work/.../PI_2284_r1",
    "fingerprinting_path": "/work/.../PI_2284_r1/.fingerprinting",
    "workflow_system": "esm-tools",
    "active": True,
    "poll_interval": 300  # seconds
}

success = poller.poll_simulation(simulation)
```

#### poll_once()

```python
def poll_once(self) -> Dict[str, int]:
    """Poll all active simulations once."""
```

**Returns:** Statistics dictionary with:
- `total`: Total number of active simulations
- `polled`: Number actually polled this cycle
- `skipped`: Number skipped (interval not reached)
- `succeeded`: Number of successful polls
- `failed`: Number of failed polls

**Example:**
```python
stats = poller.poll_once()
print(f"Polled {stats['succeeded']}/{stats['polled']} simulations successfully")
print(f"Skipped: {stats['skipped']}, Failed: {stats['failed']}")
```

#### poll_continuous()

```python
def poll_continuous(self, cycle_interval: int = 60) -> None:
    """Poll continuously in a loop."""
```

**Parameters:**
- `cycle_interval` (int): Seconds between poll cycles (default 60)

**Implementation Details:**
- Runs forever, polling all active simulations on each cycle
- Reloads configuration every 10 cycles to pick up new simulations (see line 298-299 of `poll.py`)
- Handles `KeyboardInterrupt` for graceful shutdown

**Example:**
```python
# Run forever, polling every minute
poller.poll_continuous(cycle_interval=60)
```

#### register_with_tellus()

```python
def register_with_tellus(self, simulation: Dict[str, Any]) -> None:
    """Register simulation fingerprints with Tellus."""
```

**Parameters:**
- `simulation` (Dict): Simulation configuration dictionary

**Implementation Details:**
- Only runs if `daemon.tellus_auto_register` is enabled in configuration
- Runs `snakemake --directory {fingerprinting_path} --cores 1 register_with_tellus`
- Has a 60 second timeout for the subprocess

## Configuration Schema

### known_simulations.yaml

```yaml
daemon:
  central_repository: "/path/to/central/fingerprints"
  log_dir: "/path/to/logs"
  tellus_api_url: "http://localhost:8000"
  tellus_auto_register: false
  collect_on_poll: false

simulations:
  - name: "PI_2284_r1"
    path: "/work/ab0246/a270077/experiments/PI_2284_r1"
    workflow_system: "esm-tools"
    fingerprinting_path: "/work/.../PI_2284_r1/.fingerprinting"
    active: true
    poll_interval: 300  # seconds
    metadata:
      description: "Pre-industrial control"
      priority: "high"
```

**Fields:**

#### daemon (Dict)
- `central_repository` (str): Path to store aggregated fingerprints
- `log_dir` (str): Path to log directory
- `tellus_api_url` (str): Tellus API endpoint (optional)
- `tellus_auto_register` (bool): Auto-register with Tellus (default: false)
- `collect_on_poll` (bool): Copy fingerprints to central repo on each poll (default: false)

#### simulations (List[Dict])
Each simulation entry:
- `name` (str): Unique simulation identifier
- `path` (str): Path to experiment directory
- `workflow_system` (str): Workflow system name
- `fingerprinting_path` (str): Path to .fingerprinting directory
- `active` (bool): Whether to poll this simulation (default: true)
- `poll_interval` (int): Minimum seconds between polls (default: 300)
- `metadata` (Dict): Additional metadata (optional)

## Command-Line Interface

### poll.py

```bash
python poll.py [OPTIONS]
```

**Options:**

- `--config PATH`: Path to configuration file (default: known_simulations.yaml in script directory)
- `--mode {once,continuous}`: Run mode (default: once)
- `--interval SECONDS`: Cycle interval in seconds for continuous mode (default: 60)
- `--verbose`: Enable verbose logging (DEBUG level)

**Examples:**

```bash
# Single poll
python poll.py --mode once

# Continuous daemon
python poll.py --mode continuous --interval 60

# With custom config
python poll.py --config /path/to/config.yaml --verbose

# Verbose mode
python poll.py --mode continuous --verbose
```

**Exit Codes:**
- `0`: Success (all polls succeeded in once mode)
- `1`: Failure (one or more polls failed in once mode)

### setup_simulation.sh

**Note:** This script is referenced in the documentation but may not be implemented yet. Check the `polling-daemon/` directory for actual implementation status.

## Daemon Management

### Systemd Service

```ini
[Unit]
Description=Tellus Simulation Polling Daemon
After=network.target

[Service]
Type=simple
WorkingDirectory=%h/.tellus-polling-daemon
ExecStart=/usr/bin/python3 poll.py --mode continuous --interval 60
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

**Commands:**

```bash
# Start
systemctl --user start tellus-polling

# Stop
systemctl --user stop tellus-polling

# Status
systemctl --user status tellus-polling

# Logs
journalctl --user -u tellus-polling -f
```

### Cron Job

```cron
# Poll every 30 minutes
*/30 * * * * cd ~/.tellus-polling-daemon && python poll.py --mode once >> logs/cron.log 2>&1
```

## Logging

### Log Format

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/poll.log'),
        logging.StreamHandler()
    ]
)
```

### Log Levels

- **DEBUG**: Detailed polling information
- **INFO**: Poll start/completion, changes detected
- **WARNING**: Poll failures, timeouts
- **ERROR**: Critical failures, configuration errors

**Example Log:**

```
2025-10-06 12:00:00 - SimulationPoller - INFO - Starting poll cycle
2025-10-06 12:00:01 - SimulationPoller - INFO - Polling PI_2284_r1
2025-10-06 12:00:05 - SimulationPoller - INFO - Poll completed: PI_2284_r1 (success)
2025-10-06 12:00:05 - SimulationPoller - INFO - Changes detected: 15 new files
2025-10-06 12:00:05 - SimulationPoller - INFO - Poll cycle complete (5.2s)
```

## Error Handling

The polling daemon handles errors gracefully by logging them and continuing with the next simulation. Common error scenarios:

### File/Directory Not Found

If a simulation's fingerprinting path doesn't exist, the poll is skipped and an error is logged.

### Subprocess Timeout

Snakemake commands have different timeouts depending on the operation:
- **poll_simulation()**: 5-minute (300 seconds) timeout for the `poll_status_all` command (line 136 of `poll.py`)
- **register_with_tellus()**: 60 seconds timeout for the `register_with_tellus` command (line 220 of `poll.py`)

If a timeout is exceeded, the operation fails and the daemon continues with the next simulation.

### Subprocess Failures

If Snakemake returns a non-zero exit code, stdout and stderr are logged for debugging.

**Note:** The code does not define custom exception classes like `PollingError`, `SimulationNotFoundError`, etc. All errors are caught as generic exceptions and logged.

## See Also

- [Per-Simulation Deployment](../deployment/per_simulation.md)
- [WorkflowWatcher API](workflow_watcher.md)
- [Troubleshooting](../guides/troubleshooting.md)
