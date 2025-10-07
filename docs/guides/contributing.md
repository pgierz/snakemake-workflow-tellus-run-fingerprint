# Contributing

Thank you for your interest in contributing to the Tellus Run Fingerprinting workflow!

## Development Setup

### 1. Clone the Repository

```bash
git clone https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint.git
cd snakemake-workflow-tellus-run-fingerprint
```

### 2. Install Dependencies

```bash
# Using conda/mamba
mamba env create -f environment.yml
conda activate fingerprinting

# Using pip
pip install -r requirements.txt
```

### 3. Run Tests

```bash
# Unit tests
pytest tests/

# Integration tests
pytest tests/integration/
```

## Adding New Workflow System Support

1. Create a new watcher class:
   ```bash
   cp example_esm_tools_watcher.py my_workflow_watcher.py
   ```

2. Implement abstract methods (see [Implementing Watchers](implementing_watchers.md))

3. Register with factory:

   ```{warning}
   **Factory Function Has Import Bugs**: The `create_watcher()` factory function currently has import bugs. It's recommended to instantiate watcher classes directly in your tests rather than using the factory. See [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md).
   ```

   ```python
   # In workflow_watcher_interface.py
   WATCHER_REGISTRY["my-workflow"] = MyWorkflowWatcher
   ```

4. Add tests:
   ```python
   # tests/test_my_workflow_watcher.py
   from my_workflow_watcher import MyWorkflowWatcher

   def test_my_workflow_discovery():
       # Instantiate directly (factory function has bugs)
       watcher = MyWorkflowWatcher(experiment_path=test_path)
       watcher.discover_experiment()
       assert watcher.fingerprint is not None
   ```

5. Document:
   - Add example to docs/guides/implementing_watchers.md
   - Update README.md

## Code Style

### Python

Follow PEP 8:
```bash
# Format code
black *.py

# Check style
flake8 *.py

# Type checking
mypy *.py
```

### Documentation

- Use MyST markdown for documentation
- Include code examples
- Add cross-references

## Submitting Changes

### 1. Create a Branch

```bash
git checkout -b feature/my-new-feature
```

### 2. Make Changes

- Write clear commit messages
- Add tests for new features
- Update documentation

### 3. Run Tests

```bash
pytest tests/
# Build documentation (Jupyter Book 2.x)
cd docs && jupyter-book start
```

### 4. Submit Pull Request

- Push to your fork
- Create PR on GitHub
- Describe changes clearly
- Link related issues

## Pull Request Guidelines

✅ **Good PR:**
- Single focused change
- Tests included
- Documentation updated
- Clear description

❌ **Avoid:**
- Multiple unrelated changes
- Missing tests
- Breaking changes without discussion
- Incomplete documentation

## Release Process

1. Update version in `__version__.py`
2. Update CHANGELOG.md
3. Create git tag:
   ```bash
   git tag -a v1.1.0 -m "Release v1.1.0"
   git push origin v1.1.0
   ```
4. GitHub Actions creates release

## Questions?

- Open a [Discussion](https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/discussions)
- Ask in [Issues](https://github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/issues)
- Email: paul.gierz@awi.de
