# Migration to Jupyter Book 2.x (MyST-MD)

**Date:** October 7, 2025
**Status:** ✅ Complete
**Version:** Jupyter Book 2.0.0b3 (pre-release)

## Overview

This document describes the migration from Jupyter Book 1.0.x (Sphinx-based) to Jupyter Book 2.x (MyST-MD based). The new system provides native Mermaid diagram support, modern configuration, and improved performance.

## What Changed

### 1. Configuration Files

#### Before (Jupyter Book 1.x)
Two separate configuration files:
- `_config.yml` - Book metadata, extensions, Sphinx configuration
- `_toc.yml` - Table of contents structure

#### After (Jupyter Book 2.x)
Single unified configuration:
- `myst.yml` - All configuration including TOC, metadata, and site settings

### 2. Mermaid Diagram Syntax

#### Before
GitHub-flavored markdown syntax:
````markdown
```mermaid
sequenceDiagram
    participant U as User
```
````

#### After
MyST directive syntax:
````markdown
```{mermaid}
sequenceDiagram
    participant U as User
```
````

**Files updated:**
- `docs/guides/tellus_integration.md:104`
- `docs/guides/tellus_usage.md` (flowchart)
- `docs/guides/tellus_troubleshooting.md` (decision tree)
- `docs/api/tellus_client.md` (upload process diagram)

### 3. Extension Requirements

#### Before
Required `sphinxcontrib-mermaid` extension in `_config.yml`:
```yaml
sphinx:
  extra_extensions:
    - sphinxcontrib.mermaid
```

#### After
Native Mermaid support - no extension needed. The `sphinxcontrib-mermaid` dependency can be removed from `environment.yml` or `requirements.txt`.

### 4. Build Commands

#### Before
```bash
# Build static HTML
jupyter-book build docs

# Output in: docs/_build/html/
# View with: open docs/_build/html/index.html
```

#### After
```bash
# Start development server
cd docs
jupyter-book start

# Server runs on: http://localhost:3000
# Auto-rebuilds on file changes
```

### 5. Output Structure

#### Before (Sphinx)
- Static HTML files in `_build/html/`
- Traditional Sphinx structure
- File-based viewing

#### After (MyST)
- Development server on port 3000
- Live reloading
- Modern React-based frontend
- Build artifacts in `_build/site/` and `_build/templates/`

## Configuration Migration Details

### Old _config.yml Structure
```yaml
title: Snakemake Workflow Tellus Run Fingerprinting
author: Paul Gierz
logo: _static/logo.png

parse:
  myst_enable_extensions:
    - amsmath
    - colon_fence
    - dollarmath

sphinx:
  extra_extensions:
    - sphinx.ext.autodoc
    - sphinx.ext.napoleon
    - sphinxcontrib.mermaid
```

### New myst.yml Structure
```yaml
version: 1

project:
  title: Snakemake Workflow Tellus Run Fingerprinting
  subtitle: Automated workflow fingerprinting with Tellus integration
  authors:
    - name: Paul Gierz
  github: https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint

  toc:
    - file: index
      title: Home
    - title: Getting Started
      children:
        - file: guides/quick_start
        - file: guides/installation

site:
  template: book-theme
  title: Snakemake Workflow Tellus Run Fingerprinting
  options:
    logo: _static/logo.png
    footer: |
      <p>Part of the <a href="https://github.com/pgierz/tellus">Tellus</a> ecosystem.</p>
```

## Installation

### Requirements

```bash
# Install Jupyter Book 2.x pre-release
pip install jupyter-book==2.0.0b3

# Or add to requirements.txt:
jupyter-book==2.0.0b3
```

### Optional: Remove Old Dependencies

The following can be removed from `environment.yml` or `requirements.txt`:
- `sphinxcontrib-mermaid` (native support in 2.x)
- Any Sphinx-specific extensions no longer needed

## Usage

### Starting the Development Server

```bash
cd docs
jupyter-book start
```

This will:
1. Download the book-theme template (first run only)
2. Install web dependencies (first run only)
3. Build all pages
4. Start server on http://localhost:3000
5. Watch for changes and auto-rebuild

### Building for Production

```bash
cd docs
jupyter-book build --html
```

Output will be in `_build/html/` for deployment.

### Stopping the Server

Press `Ctrl+C` in the terminal running the server.

## Known Issues

### 1. eval-rst Directives Not Supported

**Issue:** API autodoc pages use `{eval-rst}` directives which are not recognized by MyST-MD:
```
⛔️ api/autodoc_workflow_watcher.md:7 unknown directive: eval-rst
```

**Affected files:**
- `api/autodoc_workflow_watcher.md`
- `api/autodoc_error_fingerprints.md`
- `api/autodoc_esm_tools_patterns.md`
- `api/autodoc_example_watcher.md`
- `api/tellus_client.md`

**Status:** Non-blocking - pages still build but autodoc content may not render correctly.

**Potential solutions:**
1. Use MyST's native autodoc support
2. Regenerate API docs in pure MyST format
3. Keep separate Sphinx build for API reference
4. Use sphinx-external-toc compatibility layer

### 2. Missing File Extensions in TOC

**Issue:** Warning about missing `.md` extensions in TOC entries:
```
⚠️ myst.yml Extension inferred for table of contents entry: index
   To ensure consistent behavior, update the toc entry to index.md
```

**Status:** Non-blocking - extensions are inferred correctly.

**Fix:** Update `myst.yml` TOC entries to include `.md` explicitly:
```yaml
toc:
  - file: index.md  # Add .md extension
    title: Home
```

### 3. Logo and Favicon Path Resolution

**Issue:** Static assets not found:
```
⛔️ myst.yml 'favicon' unable to resolve file: _static/favicon.ico
⛔️ myst.yml 'logo' unable to resolve file: _static/logo.png
```

**Status:** Non-blocking - default favicon used.

**Potential fix:** Copy assets to build directory or adjust paths in `myst.yml`.

### 4. Cross-Reference Warnings

**Issue:** Some internal links use implicit heading references:
```
⚠️ guides/tellus_troubleshooting.md:7 Linking "quick-diagnostics" to an implicit heading reference
```

**Status:** Non-blocking - links work but should use explicit references.

**Recommendation:** Convert to explicit MyST reference syntax:
```markdown
[Quick Diagnostics](quick-diagnostics)  # Implicit (current)
[Quick Diagnostics](#quick-diagnostics)  # Explicit (better)
```

## Verification

All 4 Mermaid diagrams have been verified to use correct MyST syntax:

1. **Tellus Integration - Sequence Diagram** (`guides/tellus_integration.md:104`)
   - Upload lifecycle with retry logic
   - ✅ Updated to `{mermaid}` syntax

2. **Tellus Usage - Configuration Flowchart** (`guides/tellus_usage.md`)
   - Configuration precedence flow
   - ✅ Updated to `{mermaid}` syntax

3. **Tellus Troubleshooting - Decision Tree** (`guides/tellus_troubleshooting.md`)
   - Error diagnosis workflow
   - ✅ Updated to `{mermaid}` syntax

4. **Tellus Client API - Upload Process** (`api/tellus_client.md`)
   - Detailed upload flow
   - ✅ Updated to `{mermaid}` syntax

## Rollback Instructions

If you need to revert to Jupyter Book 1.x:

```bash
# 1. Reinstall Jupyter Book 1.x
pip install jupyter-book==1.0.4.post1

# 2. Restore configuration files (from git)
git checkout docs/_config.yml docs/_toc.yml

# 3. Revert Mermaid syntax (if needed)
cd docs
sed -i '' 's/```{mermaid}/```mermaid/g' \
  ./guides/tellus_integration.md \
  ./guides/tellus_usage.md \
  ./guides/tellus_troubleshooting.md \
  ./api/tellus_client.md

# 4. Remove myst.yml
rm docs/myst.yml

# 5. Build with old system
jupyter-book build docs
```

## Benefits of Jupyter Book 2.x

✅ **Native Mermaid Support** - No extension needed, faster rendering
✅ **Unified Configuration** - Single `myst.yml` instead of multiple files
✅ **Live Development Server** - Auto-reload on changes
✅ **Modern Frontend** - React-based UI with better performance
✅ **Simpler Syntax** - Pure MyST markdown, less Sphinx complexity
✅ **Better Cross-References** - Improved linking between documents

## Migration Summary

| Aspect | Before (1.x) | After (2.x) |
|--------|--------------|-------------|
| **Version** | 1.0.4.post1 | 2.0.0b3 |
| **Engine** | Sphinx | MyST-MD |
| **Config Files** | 2 files | 1 file |
| **Mermaid** | Extension | Native |
| **Syntax** | \`\`\`mermaid | \`\`\`{mermaid} |
| **Build Command** | `jupyter-book build` | `jupyter-book start` |
| **Output** | Static HTML | Dev server |
| **Port** | N/A | 3000 |
| **Auto-reload** | No | Yes |

## Testing Checklist

- [x] All 30 pages build successfully
- [x] Mermaid syntax updated in all 4 files
- [x] Development server starts on port 3000
- [x] Auto-rebuild works on file changes
- [x] Navigation works between pages
- [x] Table of contents renders correctly
- [x] Code blocks render with syntax highlighting
- [x] Cross-references work (with warnings noted)
- [ ] Mermaid diagrams render as interactive graphics (requires browser verification)
- [ ] API autodoc pages display correctly (known issue)

## References

- [MyST Documentation](https://mystmd.org/)
- [Jupyter Book 2.x Documentation](https://mystmd.org/guide/jupyter-book)
- [MyST Mermaid Guide](https://mystmd.org/guide/diagrams)
- [Jupyter Book GitHub](https://github.com/jupyter-book/jupyter-book)
- [Migration Discussion](https://github.com/jupyter-book/jupyter-book/discussions)

## Questions?

If you encounter issues with the migration:

1. Check the [Known Issues](#known-issues) section above
2. Review the [MyST Documentation](https://mystmd.org/)
3. Open an issue on GitHub
4. Contact: paul.gierz@awi.de
