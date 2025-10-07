# Quick Documentation Audit Checklist

Use this for monthly quick audits (~15 minutes).

## Pre-Flight Check

```bash
# Are you on the latest main?
git pull origin main

# What changed since last audit?
git log --since="1 month ago" --oneline --stat
```

## 1. Implementation Status (2 minutes)

```bash
# Check if IMPLEMENTATION_STATUS.md is recent
ls -lh IMPLEMENTATION_STATUS.md

# Quick scan for any new .py files
find . -name "*.py" -newer IMPLEMENTATION_STATUS.md | grep -v __pycache__
```

**Action:** If new files found, add them to IMPLEMENTATION_STATUS.md

## 2. Docstring Check (3 minutes)

```bash
# Find Python files without module docstrings
find . -name "*.py" -type f -not -path "*/__pycache__/*" -exec sh -c '
  if ! head -n 10 "$1" | grep -q "\"\"\""; then
    echo "$1: No docstring in first 10 lines"
  fi
' sh {} \;
```

**Action:** If files found, note them for next full audit

## 3. Link Check (5 minutes)

```bash
# Check for broken internal links (basic)
cd docs
grep -r "\](.*\.md)" . | grep -v "_build" | cut -d: -f1 | sort | uniq | while read file; do
  echo "Checking: $file"
  # Extract links and verify files exist
done
```

**Action:** Fix any obviously broken links

## 4. Warning Currency (3 minutes)

```bash
# List files with implementation warnings
grep -r "NOT YET IMPLEMENTED\|not yet implemented" docs/ | wc -l

# Check if any warned-about scripts now exist
grep -r "script.*doesn't exist" docs/ | while IFS=: read -r file line; do
  script=$(echo "$line" | grep -oP "scripts/\K[^'\" ]+")
  if [ -f "workflow/scripts/$script" ]; then
    echo "WARNING NOW OUTDATED: $file mentions $script which now exists!"
  fi
done
```

**Action:** Update warnings if scripts are now implemented

## 5. New Features Check (2 minutes)

```bash
# Check for new Snakemake rules
grep "^rule " workflow/Snakefile | wc -l

# Check for new error scanners
grep "class.*ErrorScanner" esm_tools_error_patterns.py error_fingerprints.py
```

**Action:** Note any new features for documentation in next full audit

## Quick Fix Items

If you find these, fix immediately:

- [ ] Broken internal links (5 min fix)
- [ ] Obviously outdated warnings about now-implemented features (2 min each)
- [ ] Typos in user-facing documentation (1 min each)

## Items for Next Full Audit

Track these for the quarterly full audit:

- [ ] New Python files needing docstrings: _______________
- [ ] New features needing documentation: _______________
- [ ] Warnings that may be outdated: _______________
- [ ] Code examples that may need updating: _______________

## Record Results

```bash
# Add entry to audit log
cat >> docs/maintenance/audit_log.txt << EOF
$(date +%Y-%m-%d) - Quick Audit
- Python files checked: $(find . -name "*.py" | wc -l)
- Broken links: [count]
- Outdated warnings: [count]
- Action items for next full audit: [count]
EOF
```

## Done!

Total time: ~15 minutes

Next quick audit: **1 month from today**
Next full audit: **Quarterly (see DOCUMENTATION_AUDIT_PROCESS.md)**
