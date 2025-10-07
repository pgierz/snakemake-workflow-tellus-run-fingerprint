# Documentation Maintenance

This directory contains guides and tools for maintaining documentation quality over time.

## Overview

Documentation maintenance is automated through:
- **GitHub Actions** - Quarterly automated reminders
- **Agent-based audits** - AI agents that check documentation quality
- **Manual checklists** - For quick monthly checks

## Quick Start

### For Quarterly Full Audits

1. GitHub Actions will automatically create an issue on the first day of each quarter
2. Follow the checklist in the issue
3. Run the full audit using Claude Code:
   ```bash
   claude-code "Run the complete documentation audit as described in DOCUMENTATION_AUDIT_PROCESS.md"
   ```

### For Monthly Quick Checks

Use the quick audit checklist (~15 minutes):
```bash
# Follow the checklist
cat docs/maintenance/QUICK_AUDIT_CHECKLIST.md
```

### Manual Trigger

You can manually trigger the GitHub Actions workflow:
1. Go to Actions tab on GitHub
2. Select "Quarterly Documentation Audit"
3. Click "Run workflow"

## Files in This Directory

- **DOCUMENTATION_AUDIT_PROCESS.md** - Complete guide to running documentation audits
- **QUICK_AUDIT_CHECKLIST.md** - Fast checklist for monthly maintenance
- **audit_log.txt** - Historical log of audits performed (created on first use)

## Why Regular Audits?

As the codebase evolves, documentation can become outdated:
- New features are added without documentation
- Warnings about unimplemented features become outdated when features are completed
- Code examples stop working as APIs change
- Links break as files are moved or renamed

Regular audits catch these issues before they accumulate.

## The Agent-Based Approach

The audit process uses specialized AI agents:
- Each agent focuses on one aspect (docstrings, links, examples, etc.)
- Agents run in parallel for efficiency
- Multiple iterations catch progressively finer issues
- Agents only modify documentation, never code logic

See [DOCUMENTATION_AUDIT_PROCESS.md](DOCUMENTATION_AUDIT_PROCESS.md) for details.

## Maintenance Schedule

**Recommended:**
- **Monthly**: Quick audit using checklist (~15 min)
- **Quarterly**: Full audit with all agents (~2 hours)
- **Pre-release**: Full audit before tagging a new version
- **Post-major-change**: Full audit after significant code changes

## Questions?

See [DOCUMENTATION_AUDIT_PROCESS.md](DOCUMENTATION_AUDIT_PROCESS.md) or contact @pgierz.
