# Troubleshooting

Common issues and solutions for the Tellus Run Fingerprinting workflow.

> **IMPORTANT: Implementation Status**
>
> This workflow is under active development. Some features described in documentation may not yet be fully implemented.
> See specific sections below for warnings about which commands will work vs. which are planned but not yet available.

## Discovery Issues

### Problem: Experiment not discovered

> **Implementation Status:** The `discover_all` rule exists and the implementing script `discover_experiment.py` is available. This command should work.

**Symptoms:**
```bash
$ snakemake discover_all
Error: No workflow configuration found
```

**Solutions:**
1. Verify experiment path exists:
   ```bash
   ls -la /path/to/experiment
   ```

2. Check workflow system configuration:
   ```yaml
   experiments:
     my_exp:
       workflow_system: "esm-tools"  # Must match actual system
       path: "/correct/path"
   ```

3. Check for required config files:
   - ESM-Tools: `finished_config.yaml`
   - Autosubmit: `conf/autosubmit_*.conf`

### Problem: Parsing fails

Check logs (actual log location based on Snakefile configuration):
```bash
# Logs are stored in the configured log_dir (default: logs/)
cat logs/{experiment_id}/discover.log
```

## Polling Issues

> **WARNING: MULTIPLE IMPLEMENTATIONS NOT COMPLETE**
>
> The workflow has TWO polling mechanisms:
> 1. **Snakemake rules** (`poll_status_all`) - Rules exist but implementing scripts are MISSING
> 2. **Standalone daemon** (`polling-daemon/poll.py`) - Fully implemented and operational
>
> **Scripts Status:**
> - `workflow/scripts/poll_status.py` - NOT IMPLEMENTED (will fail)
> - `workflow/scripts/start_monitoring.py` - NOT IMPLEMENTED (will fail)
> - `polling-daemon/poll.py` - IMPLEMENTED (works)

### Problem: Daemon not polling

> **NOTE:** This section refers to the standalone polling daemon (`polling-daemon/poll.py`), which IS implemented.

**Check daemon status:**
```bash
ps aux | grep poll.py
```

**Check daemon logs:**
```bash
# The daemon's log location depends on configuration in known_simulations.yaml
# Default location (check your config for actual path):
tail -f ~/.tellus-polling-daemon/logs/poll.log
```

**Verify simulation is active:**
```yaml
# known_simulations.yaml
simulations:
  - name: "my_exp"
    active: true  # Must be true
```

### Problem: Poll timeout

**Increase timeout:**
```python
# In poll.py
result = subprocess.run(cmd, timeout=600)  # Increase from 300
```

## Deployment Issues

### Problem: Snakedeploy fails

**Check GitHub connectivity:**
```bash
curl -I https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint
```

**Use specific tag:**
```bash
snakedeploy deploy-workflow ... --tag v1.0.0
```

### Problem: SSH deployment fails

**Check SSH keys:**
```bash
ssh -T user@remote-system
```

**Verify remote path:**
```bash
ssh user@remote-system "ls -la /remote/path"
```

## Fingerprint Issues

> **WARNING:** The `extract_fingerprint` rule exists but the implementing script is MISSING.
>
> **Script Status:**
> - `workflow/scripts/extract_fingerprint.py` - NOT IMPLEMENTED (will fail)
>
> Running `snakemake extract_all` will fail with a missing script error.

### Problem: Empty fingerprints

**Check file permissions:**
```bash
ls -la /path/to/experiment/outdata/
```

**Verify watcher has read access:**
```bash
# Run as same user as workflow
cat /path/to/experiment/outdata/some_file.nc
```

### Problem: Missing phases

```{warning}
**Factory Function Has Import Bugs**: The `create_watcher()` factory function has import bugs and will fail with ImportError. Use direct instantiation instead. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md).
```

**Check phase identification (requires concrete watcher implementation):**
```python
# Don't use create_watcher() - it has import bugs
# from workflow_watcher_interface import create_watcher
# watcher = create_watcher("esm-tools", "/path/to/exp")  # This will fail!

# Instead, instantiate directly:
from example_esm_tools_watcher import EsmToolsWatcher
watcher = EsmToolsWatcher(experiment_path=Path("/path/to/exp"))
phases = watcher.identify_phases(watcher.parse_workflow_config())
print([p.name for p in phases])
```

## Tellus Integration Issues

> **WARNING: NOT IMPLEMENTED**
>
> Tellus integration features are planned but not yet implemented.
>
> **Script Status:**
> - `workflow/scripts/register_with_tellus.py` - NOT IMPLEMENTED
> - `workflow/scripts/update_tellus_files.py` - NOT IMPLEMENTED
>
> The `register_with_tellus` and `update_tellus_files` rules will fail with missing script errors.
> See `docs/guides/tellus_integration.md` for more details.

### Problem: Registration fails

> **NOTE:** Since the registration scripts are not yet implemented, this section describes troubleshooting steps for when the feature is available.

**Test API connectivity:**
```bash
curl http://localhost:8000/api/health
```

**Check Tellus is running:**
```bash
docker ps | grep tellus
```

**Check credentials:**
```yaml
tellus:
  api_url: "http://localhost:8000"
  api_token: "your-token"  # If required
```

## Performance Issues

### Problem: Slow polling

> **NOTE:** There are two polling mechanisms - choose the appropriate troubleshooting approach:

**For Snakemake-based polling (NOT YET IMPLEMENTED):**
```bash
# This will fail - scripts not implemented
snakemake poll_status_all --verbose
```

**For standalone daemon polling (IMPLEMENTED - use this):**
```bash
# Check daemon performance
python polling-daemon/poll.py --mode once --verbose
```

**Reduce poll frequency:**
```yaml
# In known_simulations.yaml (for standalone daemon)
simulations:
  - name: "my_exp"
    poll_interval: 600  # Increase from 300 (seconds)
```

## Getting Help

1. Check logs:
   ```bash
   # Snakemake workflow logs (in configured log_dir, default: logs/)
   cat logs/{experiment_id}/discover.log

   # Polling daemon logs (configured in known_simulations.yaml)
   # Default location:
   cat ~/.tellus-polling-daemon/logs/poll.log

   # Snakemake execution logs
   cat .snakemake/log/*.log
   ```

2. Enable verbose mode:
   ```bash
   # For implemented discovery command
   snakemake --verbose discover_all

   # For standalone polling daemon
   python polling-daemon/poll.py --mode once --verbose
   ```

3. Open an issue:
   - [GitHub Issues](https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/issues)
   - Include logs and error messages
   - Describe your deployment pattern
