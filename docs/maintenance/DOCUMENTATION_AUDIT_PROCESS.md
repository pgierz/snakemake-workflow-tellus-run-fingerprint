# Documentation Audit Process

This document describes the process for conducting regular documentation audits of the snakemake-workflow-tellus-run-fingerprint project.

## Purpose

Regular documentation audits ensure:
- Documentation stays synchronized with code changes
- New features are properly documented
- Warnings about unimplemented features are updated when features are completed
- Code examples remain accurate
- User experience stays high quality

## Frequency

**Recommended schedule:**
- **Quarterly (every 3 months)**: Full comprehensive audit with all agents
- **Monthly**: Quick audit checking for obvious issues
- **After major releases**: Full audit before tagging a release
- **When requested**: Ad-hoc audits for specific concerns

## Automated Triggers

The repository includes a GitHub Actions workflow (`.github/workflows/documentation-audit.yml`) that:
- Runs automatically on the first day of each quarter (Jan 1, Apr 1, Jul 1, Oct 1)
- Can be manually triggered from the Actions tab
- Creates a GitHub issue with an audit checklist

## Audit Levels

### Quick Audit (~15 minutes)

Focuses on obvious issues that can be quickly detected:

```bash
# Check for Python files without docstrings
find . -name "*.py" -exec grep -L "\"\"\"" {} \;

# Check for broken internal links
grep -r "\[.*\](.*\.md)" docs/ | grep -v "_build"

# Verify IMPLEMENTATION_STATUS.md is recent
ls -lh IMPLEMENTATION_STATUS.md
```

**Agent approach:**
```python
# Use 2 agents in parallel
# Agent 1: Check for missing docstrings
# Agent 2: Verify internal links
```

### Standard Audit (~45 minutes)

Uses 5 core agents:

1. **Python Docstring Checker** - Ensures all Python files have NumPy-style docstrings
2. **Code Examples Validator** - Verifies all code examples in docs match implementation
3. **Link Checker** - Validates all internal and external links
4. **Implementation Status Updater** - Updates status based on code changes
5. **Warning Reviewer** - Checks if warnings about unimplemented features are still accurate

### Full Audit (~2 hours)

Uses all 13 specialized agents in 3 iterations:

**Iteration 1: Foundation (5 agents)**
- API Reference Auditor
- Implementation Guides Auditor
- Integration & Troubleshooting Auditor
- Config & Installation Auditor
- Python Docstring & Type Hint Specialist

**Iteration 2: Accuracy (4 agents)**
- Code Examples Verification
- Cross-References Check
- Terminology Consistency
- Warning Completeness

**Iteration 3: Quality (4 agents)**
- Documentation Completeness
- Technical Accuracy Review
- User Experience Review
- Final Polish

## Running the Audit

### Using Claude Code (Recommended)

The easiest way is to use Claude Code with the documented agent prompts:

```bash
# Quick audit
claude-code "Run a quick documentation audit:
1. Check for Python files without NumPy-style docstrings
2. Verify internal documentation links work
3. Report any new features that need documentation"

# Standard audit
claude-code "Run a standard documentation audit using 5 core agents in parallel:
1. Python Docstring Checker
2. Code Examples Validator
3. Link Checker
4. Implementation Status Updater
5. Warning Reviewer
Report findings and make necessary corrections."

# Full audit
claude-code "Run the complete documentation audit as described in DOCUMENTATION_AUDIT_PROCESS.md with all 13 agents across 3 iterations. Make all necessary corrections to documentation (no code changes except docstrings/type hints)."
```

### Manual Process

If running manually without Claude Code:

1. **Update IMPLEMENTATION_STATUS.md**
   ```bash
   # Review code changes since last audit
   git log --since="3 months ago" --name-only --pretty=format: | sort | uniq

   # Update IMPLEMENTATION_STATUS.md with new features/fixes
   ```

2. **Check Python docstrings**
   ```bash
   # Find files with missing/incomplete docstrings
   python scripts/check_docstrings.py  # (create this helper)
   ```

3. **Validate documentation examples**
   ```bash
   # Extract and test code examples
   python scripts/test_doc_examples.py  # (create this helper)
   ```

4. **Check links**
   ```bash
   # Use markdown-link-check or similar
   npx markdown-link-check docs/**/*.md
   ```

5. **Review user feedback**
   ```bash
   # Check GitHub issues labeled "documentation"
   gh issue list --label documentation
   ```

## Agent Prompt Templates

### Python Docstring Checker

```
You are the Python Docstring Checker. Check all Python files for:
1. Missing module-level docstrings
2. Missing class docstrings
3. Missing function/method docstrings
4. Incorrect docstring format (should be NumPy style)
5. Missing type hints

Files to check: [list all .py files]
Report: List of files with issues and what needs to be added.
Action: Add missing docstrings and type hints in NumPy format.
```

### Implementation Status Updater

```
You are the Implementation Status Updater.

1. Read IMPLEMENTATION_STATUS.md
2. Read all Snakemake rule definitions in workflow/Snakefile
3. Check if scripts exist for each rule
4. Read all Python files to identify new classes/functions
5. Update IMPLEMENTATION_STATUS.md with current status:
   - Move items from "Not Implemented" to "Implemented" if completed
   - Add new features to appropriate sections
   - Update "Last Updated" date
6. Update documentation warnings if features are now implemented

Report changes made.
```

### Warning Reviewer

```
You are the Warning Reviewer.

1. Read IMPLEMENTATION_STATUS.md to know what's not implemented
2. Search all documentation for warnings about unimplemented features
3. For each warning:
   - Verify the feature is still not implemented
   - If implemented: remove or update the warning
   - If still not implemented: verify warning is clear and accurate
4. Check for missing warnings (unimplemented features without warnings)

Report warnings updated/removed/added.
```

## Checklist

Use this checklist for each audit:

### Before Audit
- [ ] Pull latest changes from main branch
- [ ] Note the current date for "Last Updated" fields
- [ ] Review recent commits for major changes
- [ ] Check GitHub issues for documentation requests

### During Audit
- [ ] Run appropriate audit level (quick/standard/full)
- [ ] Review agent reports for issues
- [ ] Apply agent-recommended fixes
- [ ] Verify fixes don't break existing documentation
- [ ] Update IMPLEMENTATION_STATUS.md

### After Audit
- [ ] Build documentation locally to verify (if using Sphinx/Jupyter Book)
- [ ] Commit changes with descriptive message
- [ ] Update the audit GitHub issue with results
- [ ] Tag with audit completion date

### Post-Audit Actions
- [ ] If major issues found: create follow-up issues
- [ ] If new features documented: announce in project updates
- [ ] If patterns identified: update this process document

## Metrics to Track

Track these metrics over time to measure documentation health:

```yaml
audit_date: 2025-10-07
metrics:
  python_docstring_coverage: 100%
  type_hint_coverage: 100%
  documentation_accuracy: 99%
  broken_links: 0
  code_examples_working: 100%
  warnings_up_to_date: 100%
  new_features_undocumented: 0

  # Detailed metrics
  total_python_files: 8
  files_with_docstrings: 8
  total_documentation_files: 25
  pages_with_warnings: 12
  api_methods_documented: 90
```

## Continuous Improvement

After each audit:

1. **Update this process**: Did you discover a better way? Document it.
2. **Create helpers**: Repetitive tasks → scripts
3. **Improve agent prompts**: Refine based on results
4. **Update automation**: Make the process smoother

## Tools and Resources

- **Claude Code**: For running agents
- **markdown-link-check**: For link validation
- **Sphinx**: For API documentation generation
- **Jupyter Book**: For building documentation
- **GitHub Actions**: For automated triggers

## Questions?

If you're unsure about something during the audit:

1. Check the previous audit issue for how it was handled
2. Look at `IMPLEMENTATION_STATUS.md` for current state
3. Consult with the project maintainer (@pgierz)
4. Document your decision for future reference

## History

| Date | Type | Agent Count | Issues Found | Time Taken |
|------|------|-------------|--------------|------------|
| 2025-10-07 | Full | 13 | 50+ documentation gaps, 10 technical inaccuracies | 2 hours |
| (future) | | | | |
