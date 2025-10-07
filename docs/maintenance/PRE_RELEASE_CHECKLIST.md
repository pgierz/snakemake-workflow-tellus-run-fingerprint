# Pre-Release Documentation Checklist

Use this checklist **before creating a new version tag** to ensure documentation is release-ready.

## Critical Blockers (Must Complete Before Release)

### 1. Run Full Documentation Audit

```bash
# Run all 13 agents across 3 iterations
claude-code "Run a comprehensive pre-release documentation audit:
1. Run all 13 documentation audit agents in 3 iterations
2. Focus on accuracy of code examples
3. Verify all links work
4. Check implementation status is current
5. Report any critical issues"
```

**Time estimate:** ~2 hours
**Criteria:** No critical issues reported

---

### 2. Update IMPLEMENTATION_STATUS.md

```bash
# Review what's changed since last release
git log $(git describe --tags --abbrev=0)..HEAD --oneline

# Update IMPLEMENTATION_STATUS.md
vim IMPLEMENTATION_STATUS.md
```

**Check:**
- [ ] "Last Updated" date is today
- [ ] All new features since last release are documented
- [ ] Features moved from "Not Implemented" to "Implemented" if completed
- [ ] Known bugs section is current
- [ ] "What You Can Actually Do Now" section is accurate

---

### 3. Update CHANGELOG.md

```bash
vim docs/changelog.md
```

**Required sections for this release:**
```markdown
## [vX.Y.Z] - YYYY-MM-DD

### Added
- List new features

### Changed
- List changes to existing features

### Fixed
- List bug fixes

### Removed
- List removed features (if any)

### Documentation
- List documentation improvements

[vX.Y.Z]: https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/compare/vX.Y.Z-1...vX.Y.Z
```

---

## Important (Should Complete)

### 4. Verify Code Examples

```bash
# Extract and test code examples from documentation
# (Manual verification - no automated tool yet)
```

**Check key examples in:**
- [ ] `docs/guides/quick_start.md` - Basic deployment example
- [ ] `docs/guides/implementing_watchers.md` - Watcher implementation
- [ ] `docs/api/workflow_watcher.md` - API usage examples
- [ ] `README.md` - Getting started examples

---

### 5. Update Version Numbers

Files that may reference version numbers:
```bash
# Search for old version references
grep -r "v[0-9]\+\.[0-9]\+\.[0-9]\+" docs/ README.md | grep -v "_build"
```

**Update version in:**
- [ ] `README.md` - Example `--tag` usage
- [ ] `docs/guides/quick_start.md` - Deployment examples
- [ ] `docs/deployment/*.md` - Snakedeploy examples
- [ ] `docs/conf.py` - Sphinx `release` variable

---

### 6. Remove Outdated Warnings

```bash
# Find warnings about features that are now implemented
grep -r "NOT YET IMPLEMENTED\|not yet implemented\|Script missing" docs/
```

For each warning found:
- [ ] Verify the feature is actually implemented
- [ ] If implemented: remove or update the warning
- [ ] If not implemented: verify warning is clear

---

### 7. Build Documentation Locally

```bash
# Install build dependencies
pip install jupyter-book

# Build documentation
jupyter-book build docs/

# Check for build errors or warnings
echo "Check output above for errors"

# View locally
open docs/_build/html/index.html  # macOS
# or
xdg-open docs/_build/html/index.html  # Linux
```

**Verify:**
- [ ] No build errors
- [ ] No broken links
- [ ] Autodoc pages render correctly
- [ ] Navigation works
- [ ] Code blocks have proper syntax highlighting

---

## Nice to Have (Time Permitting)

### 8. Check External Links

```bash
# If you have markdown-link-check installed
npx markdown-link-check docs/**/*.md --config .markdown-link-check.json
```

---

### 9. Review Recent Issues

```bash
# Check for documentation-related issues
gh issue list --label documentation --state open
```

**Action:** Consider addressing any quick wins before release

---

### 10. Spell Check

```bash
# Basic spell check (if aspell installed)
find docs -name "*.md" -exec aspell check {} \;
```

---

## Pre-Tag Commands

Once all blockers are resolved:

```bash
# Commit any documentation updates
git add -A
git commit -m "docs: Pre-release documentation audit for vX.Y.Z"

# Push to main
git push origin main

# Create and push tag (this will trigger the automated audit workflow)
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push origin vX.Y.Z
```

**Important:** Pushing the tag will trigger the GitHub Actions workflow which will create a "release-blocker" issue. This is expected! The issue serves as a final checklist verification.

---

## Post-Tag Verification

After tagging, verify the automated systems:

1. **GitHub Actions workflow runs**
   ```bash
   # Check workflow status
   gh run list --workflow="Quarterly Documentation Audit"
   ```

2. **Issue is created with "release-blocker" label**
   ```bash
   gh issue list --label release-blocker
   ```

3. **Close the issue once verified**
   - Review the issue checklist
   - Confirm all items are satisfied
   - Close as "completed"

---

## If You Find Issues After Tagging

If the audit reveals problems after the tag is created:

```bash
# Delete the tag locally and remotely
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z

# Fix the issues
# ... make corrections ...

# Re-tag when ready
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push origin vX.Y.Z
```

---

## Release Readiness Criteria

✅ **Documentation is release-ready when:**
- All blockers above are completed
- Full documentation audit passes with 0 critical issues
- IMPLEMENTATION_STATUS.md is current
- CHANGELOG.md has release notes
- Code examples work with this version
- Documentation builds without errors
- Release-blocker issue (created by tag push) is closed

---

## Time Budget

Allocate this much time for pre-release documentation work:

| Task | Time |
|------|------|
| Full audit (13 agents) | 2 hours |
| Update status/changelog | 30 min |
| Verify examples | 30 min |
| Update version numbers | 15 min |
| Build and review | 30 min |
| **Total** | **~4 hours** |

Plan accordingly and don't rush the release!

---

## Questions?

See [DOCUMENTATION_AUDIT_PROCESS.md](DOCUMENTATION_AUDIT_PROCESS.md) or contact @pgierz.
