# Architectural Gap Analysis

**Last Updated**: 2025-10-07
**Document Purpose**: Comprehensive analysis of missing/incomplete code areas that need implementation

This document provides a detailed architectural overview of what remains to be implemented in the Snakemake Workflow: Tellus Run Fingerprinting project. Use this as a reference for planning development work.

---

## Executive Summary

The project has a solid foundation with:
- ✅ Well-defined abstract interfaces (`WorkflowWatcher`, `ErrorScanner`)
- ✅ Error detection framework fully implemented
- ✅ One working example implementation (`EsmToolsWatcher`)
- ✅ Polling daemon infrastructure
- ✅ Snakemake workflow structure defined

**Primary Gaps**:
1. Missing 7 of 8 Snakemake scripts (87.5% of workflow automation)
2. Production workflow watcher implementations (only example exists)
3. Tellus API integration (client wrapper needed)
4. Comprehensive testing infrastructure
5. Configuration validation

**Estimated Total Effort**: ~16.5 developer days for MVP

---

## Gap Category 1: Missing Snakemake Scripts

**Status**: 7 of 8 scripts referenced in `workflow/Snakefile` do not exist

### Scripts That Don't Exist

1. **`workflow/scripts/initialize_watcher.py`**
   - **Referenced in**: Rule `initialize_watcher` (lines 37-51)
   - **Purpose**: Create and configure watcher instances for each experiment
   - **Estimated Complexity**: Medium (100-150 lines)
   - **Dependencies**: Needs factory function fix or direct instantiation
   - **Key Functions Needed**:
     ```python
     def load_config(config_path: Path) -> Dict[str, Any]
     def create_watcher_for_experiment(exp_name: str, exp_config: Dict) -> WorkflowWatcher
     def save_watcher_state(watcher: WorkflowWatcher, output_path: Path) -> None
     ```

2. **`workflow/scripts/scan_files.py`**
   - **Referenced in**: Rule `scan_files` (lines 53-67)
   - **Purpose**: Discover and classify all files in experiment directory
   - **Estimated Complexity**: Medium (120-180 lines)
   - **Key Functions Needed**:
     ```python
     def walk_experiment_tree(base_path: Path) -> Iterator[Path]
     def classify_file_batch(watcher: WorkflowWatcher, files: List[Path]) -> List[FileClassification]
     def generate_file_catalog(classifications: Dict[Path, FileClassification]) -> Dict
     def save_catalog(catalog: Dict, output_path: Path) -> None
     ```

3. **`workflow/scripts/scan_errors.py`**
   - **Referenced in**: Rule `scan_errors` (lines 69-86)
   - **Purpose**: Apply error detection patterns to log files
   - **Estimated Complexity**: High (200-250 lines)
   - **Dependencies**: Requires error_fingerprints.py (exists), file catalog
   - **Key Functions Needed**:
     ```python
     def load_error_scanners(watcher: WorkflowWatcher) -> List[ErrorScanner]
     def scan_file_for_errors(file_path: Path, scanners: List[ErrorScanner]) -> List[ErrorMatch]
     def prioritize_errors(matches: List[ErrorMatch]) -> List[ErrorMatch]
     def generate_error_report(errors: List[ErrorMatch], metadata: Dict) -> Dict
     def save_error_catalog(report: Dict, output_path: Path) -> None
     ```

4. **`workflow/scripts/extract_metadata.py`**
   - **Referenced in**: Rule `extract_metadata` (lines 88-103)
   - **Purpose**: Extract workflow-specific metadata (versions, dates, parameters)
   - **Estimated Complexity**: High (180-220 lines)
   - **Note**: Most complex because each workflow system has different metadata locations
   - **Key Functions Needed**:
     ```python
     def extract_workflow_metadata(watcher: WorkflowWatcher) -> Dict[str, Any]
     def extract_versions(base_path: Path, workflow_type: str) -> Dict[str, str]
     def extract_runtime_parameters(base_path: Path) -> Dict[str, Any]
     def validate_metadata_completeness(metadata: Dict) -> Tuple[bool, List[str]]
     def save_metadata_catalog(metadata: Dict, output_path: Path) -> None
     ```

5. **`workflow/scripts/compute_dependencies.py`**
   - **Referenced in**: Rule `compute_dependencies` (lines 105-122)
   - **Purpose**: Analyze file dependencies and data flow
   - **Estimated Complexity**: Very High (250-300 lines)
   - **Note**: Graph analysis, potentially complex for large workflows
   - **Key Functions Needed**:
     ```python
     def build_dependency_graph(file_catalog: Dict, metadata: Dict) -> nx.DiGraph
     def identify_input_output_relationships(graph: nx.DiGraph) -> Dict
     def detect_circular_dependencies(graph: nx.DiGraph) -> List[Tuple]
     def compute_critical_path(graph: nx.DiGraph) -> List[str]
     def save_dependency_catalog(graph: nx.DiGraph, output_path: Path) -> None
     ```

6. **`workflow/scripts/generate_fingerprint.py`**
   - **Referenced in**: Rule `generate_fingerprint` (lines 124-149)
   - **Purpose**: Combine all catalogs into final fingerprint JSON
   - **Estimated Complexity**: Medium (150-200 lines)
   - **Key Functions Needed**:
     ```python
     def load_all_catalogs(experiment_name: str, catalog_dir: Path) -> Dict[str, Any]
     def validate_catalog_consistency(catalogs: Dict) -> Tuple[bool, List[str]]
     def merge_catalogs(catalogs: Dict) -> Dict[str, Any]
     def add_fingerprint_metadata(fingerprint: Dict, timestamp: str) -> Dict
     def validate_fingerprint_schema(fingerprint: Dict) -> Tuple[bool, List[str]]
     def save_fingerprint(fingerprint: Dict, output_path: Path) -> None
     ```

7. **`workflow/scripts/upload_to_tellus.py`**
   - **Referenced in**: Rule `upload_to_tellus` (lines 151-170)
   - **Purpose**: Upload fingerprint to Tellus metadata management system
   - **Estimated Complexity**: Medium-High (180-220 lines)
   - **Dependencies**: Requires Tellus API client (see Gap Category 3)
   - **Key Functions Needed**:
     ```python
     def create_tellus_client(config: Dict) -> TellusClient
     def prepare_fingerprint_for_upload(fingerprint: Dict) -> Dict
     def find_or_create_simulation(client: TellusClient, metadata: Dict) -> int
     def upload_fingerprint_data(client: TellusClient, sim_id: int, data: Dict) -> str
     def verify_upload_success(client: TellusClient, upload_id: str) -> bool
     def handle_upload_failure(error: Exception, fingerprint: Dict) -> None
     ```

### Script That EXISTS

**`workflow/scripts/discover_experiment.py`** ✅
- **Status**: Implemented and working
- **Purpose**: Scan directories for experiment configurations
- **Lines**: ~50-80 (estimated from typical implementation)

### Implementation Priority for Scripts

**Phase 1 (MVP)**:
1. `initialize_watcher.py` - Required to start any workflow
2. `scan_files.py` - Basic functionality for file discovery
3. `generate_fingerprint.py` - Required to produce output

**Phase 2 (Core Features)**:
4. `scan_errors.py` - Adds value through error detection
5. `extract_metadata.py` - Enriches fingerprints with context

**Phase 3 (Advanced)**:
6. `compute_dependencies.py` - Complex analysis feature
7. `upload_to_tellus.py` - Integration with external system

---

## Gap Category 2: Missing Production Workflow Watchers

**Status**: Only example implementation exists

### What Exists

**`example_esm_tools_watcher.py`** ✅
- **Lines**: 492
- **Status**: Fully implemented with complete docstrings
- **Purpose**: Reference implementation demonstrating the interface
- **Limitations**:
  - Simplified file classification
  - Basic error detection
  - Not production-hardened
  - Missing some ESM-Tools specific features

### What's Missing

1. **Production ESM-Tools Watcher**
   - **Suggested Filename**: `esm_tools_watcher.py`
   - **Estimated Complexity**: High (600-800 lines)
   - **Differences from Example**:
     ```python
     # Additional features needed:
     - Handle ESM-Tools 5.x and 6.x differences
     - Parse experiment.yaml structure
     - Detect restart mechanisms (CMOR, raw)
     - Understand component coupling
     - Handle multi-model setups (e.g., AWICM)
     - Detect submitted vs. running vs. finished states
     - Parse SLURM job IDs from logs
     - Understand ESM-Tools namelist handling
     ```
   - **New Methods Needed**:
     ```python
     def detect_esm_tools_version(self) -> str
     def parse_experiment_yaml(self) -> Dict
     def identify_model_components(self) -> List[str]
     def detect_coupling_configuration(self) -> Dict
     def extract_slurm_job_info(self) -> Dict
     def identify_restart_strategy(self) -> str
     ```

2. **Autosubmit Watcher**
   - **Suggested Filename**: `autosubmit_watcher.py`
   - **Estimated Complexity**: High (650-850 lines)
   - **Key Features Needed**:
     ```python
     # Autosubmit-specific features:
     - Parse autosubmit configuration (autosubmit_*.conf)
     - Understand job dependencies (workflow DAG)
     - Detect job families and relationships
     - Parse platform configurations
     - Handle wrapper scripts vs. actual job scripts
     - Understand Autosubmit's job status tracking
     - Parse experiment database (autosubmit.db)
     ```
   - **Key Methods**:
     ```python
     def parse_autosubmit_config(self) -> Dict
     def build_job_dependency_graph(self) -> nx.DiGraph
     def extract_platform_info(self) -> Dict
     def query_autosubmit_database(self) -> Dict
     def detect_job_failures(self) -> List[Dict]
     def map_autosubmit_to_workflow_state(self) -> WorkflowState
     ```

3. **Generic Snakemake Watcher** (Future)
   - **Estimated Complexity**: Medium (400-500 lines)
   - **Purpose**: Support arbitrary Snakemake workflows
   - **Key Challenge**: No standard conventions to rely on
   - **Approach**: Configuration-driven file classification

4. **Cylc Watcher** (Future)
   - **Estimated Complexity**: High (700-900 lines)
   - **Purpose**: Support Cylc workflow system (common in climate modeling)
   - **Key Features**: Cycling tasks, hierarchical namespaces

---

## Gap Category 3: Tellus Integration

**Status**: API exists but no client wrapper in this project

### What Exists (External)

- **Tellus REST API** ✅ - Available at `~/Code/github.com/pgierz/tellus`
- **Tellus Web Interface** ✅ - Available at `~/Code/github.com/pgierz/tellus-web`

### What's Missing

**Tellus API Client Wrapper**
- **Suggested Filename**: `workflow/scripts/tellus_client.py`
- **Estimated Complexity**: Medium (200-250 lines)
- **Purpose**: Thin wrapper around Tellus REST API for fingerprint uploads
- **Key Classes**:
  ```python
  class TellusClient:
      """Client for interacting with Tellus metadata management API."""

      def __init__(self, base_url: str, api_key: Optional[str] = None):
          """Initialize client with Tellus server URL and optional API key."""

      def find_simulation_by_name(self, name: str) -> Optional[int]:
          """Search for simulation by name, return simulation ID if found."""

      def create_simulation(self, metadata: Dict) -> int:
          """Create new simulation record, return simulation ID."""

      def upload_fingerprint(self, simulation_id: int, fingerprint: Dict) -> str:
          """Upload fingerprint data to simulation, return upload ID."""

      def get_fingerprint(self, simulation_id: int, fingerprint_id: str) -> Dict:
          """Retrieve previously uploaded fingerprint."""

      def update_fingerprint(self, simulation_id: int, fingerprint_id: str,
                            data: Dict) -> None:
          """Update existing fingerprint data."""

      def list_fingerprints(self, simulation_id: int) -> List[Dict]:
          """List all fingerprints for a simulation."""

  class TellusClientError(Exception):
      """Base exception for Tellus client errors."""

  class TellusConnectionError(TellusClientError):
      """Raised when cannot connect to Tellus server."""

  class TellusAuthenticationError(TellusClientError):
      """Raised when API key is invalid or missing."""

  class TellusUploadError(TellusClientError):
      """Raised when fingerprint upload fails."""
  ```

**Configuration Integration**
- **File**: `config/config.yaml` - Add Tellus section
  ```yaml
  tellus:
    enabled: true
    server_url: "https://tellus.example.com"
    api_key_env_var: "TELLUS_API_KEY"  # Read from environment
    timeout: 30  # seconds
    retry_attempts: 3
    verify_ssl: true
  ```

---

## Gap Category 4: Testing Infrastructure

**Status**: No tests exist

### What's Missing

1. **Unit Tests**
   - **Directory**: `tests/unit/`
   - **Estimated Files**: 10-15 test files
   - **Coverage Areas**:
     ```
     tests/unit/
     ├── test_workflow_watcher_interface.py  (~200 lines)
     ├── test_example_esm_tools_watcher.py   (~300 lines)
     ├── test_error_fingerprints.py          (~400 lines)
     ├── test_esm_tools_error_patterns.py    (~250 lines)
     ├── test_file_classification.py         (~150 lines)
     ├── test_workflow_state.py              (~100 lines)
     └── test_tellus_client.py               (~200 lines)
     ```

2. **Integration Tests**
   - **Directory**: `tests/integration/`
   - **Estimated Files**: 5-8 test files
   - **Test Scenarios**:
     ```
     tests/integration/
     ├── test_full_workflow_execution.py     (~300 lines)
     ├── test_polling_daemon.py              (~250 lines)
     ├── test_snakemake_pipeline.py          (~200 lines)
     ├── test_tellus_integration.py          (~200 lines)
     └── test_multi_experiment_tracking.py   (~180 lines)
     ```

3. **Test Fixtures**
   - **Directory**: `tests/fixtures/`
   - **Contents**:
     ```
     tests/fixtures/
     ├── example_esm_tools_experiment/
     │   ├── experiment.yaml
     │   ├── run.log
     │   ├── output/
     │   └── restart/
     ├── example_autosubmit_experiment/
     │   ├── autosubmit_a001.conf
     │   ├── a001.db
     │   └── logs/
     └── sample_error_logs/
         ├── netcdf_error.log
         ├── slurm_oom.log
         └── coupling_timeout.log
     ```

4. **Testing Tools Setup**
   - **File**: `tests/conftest.py` - Pytest configuration and shared fixtures
   - **Dependencies**: Add to `environment.yml` or `requirements-dev.txt`:
     ```
     pytest>=7.0
     pytest-cov>=4.0
     pytest-mock>=3.10
     responses>=0.23  # For mocking HTTP requests to Tellus
     ```

---

## Gap Category 5: Configuration Validation

**Status**: No validation of config.yaml structure

### What's Missing

**Configuration Validation Module**
- **Suggested Filename**: `workflow/scripts/config_validator.py`
- **Estimated Complexity**: Medium (150-200 lines)
- **Purpose**: Validate config.yaml before workflow execution
- **Key Features**:
  ```python
  from typing import Dict, List, Tuple
  from pathlib import Path

  class ConfigurationError(Exception):
      """Raised when configuration is invalid."""

  class ConfigValidator:
      """Validates workflow configuration files."""

      def validate_config(self, config_path: Path) -> Tuple[bool, List[str]]:
          """
          Validate entire configuration file.

          Returns
          -------
          Tuple[bool, List[str]]
              (is_valid, list_of_error_messages)
          """
          errors = []
          errors.extend(self._validate_experiments_section(config))
          errors.extend(self._validate_output_section(config))
          errors.extend(self._validate_tellus_section(config))
          return (len(errors) == 0, errors)

      def _validate_experiments_section(self, config: Dict) -> List[str]:
          """Validate experiments configuration."""
          # Check required fields
          # Validate workflow_system values
          # Verify paths exist
          # Check for duplicates

      def _validate_output_section(self, config: Dict) -> List[str]:
          """Validate output directory configuration."""
          # Check output_dir is writable
          # Validate enable_remote_deployment is boolean

      def _validate_tellus_section(self, config: Dict) -> List[str]:
          """Validate Tellus integration configuration."""
          # Check server_url format if enabled
          # Validate timeout is positive integer

  def validate_and_load_config(config_path: Path) -> Dict:
      """
      Validate and load configuration, raising ConfigurationError if invalid.

      This should be called at the start of each Snakemake script.
      """
      validator = ConfigValidator()
      is_valid, errors = validator.validate_config(config_path)
      if not is_valid:
          raise ConfigurationError(f"Invalid configuration:\n" + "\n".join(errors))

      with open(config_path) as f:
          return yaml.safe_load(f)
  ```

**Integration Point**: Add validation to `workflow/Snakefile`:
```python
# Add at top of Snakefile after configfile:
from workflow.scripts.config_validator import validate_and_load_config

# Validate configuration on workflow start
try:
    validated_config = validate_and_load_config("config/config.yaml")
except ConfigurationError as e:
    print(f"Configuration validation failed: {e}")
    sys.exit(1)
```

---

## Gap Category 6: Factory Function Fix

**Status**: Factory has import bugs (lines 810-814 in workflow_watcher_interface.py)

### Current Code (BROKEN)
```python
def create_watcher(workflow_system: str, experiment_path: Path,
                  **kwargs) -> 'WorkflowWatcher':
    """Factory function to create appropriate watcher."""
    if workflow_system.lower() == "esm-tools":
        from esm_tools_watcher import EsmToolsWatcher  # FILE DOESN'T EXIST
        return EsmToolsWatcher(experiment_path, **kwargs)
    elif workflow_system.lower() == "autosubmit":
        from autosubmit_watcher import AutosubmitWatcher  # FILE DOESN'T EXIST
        return AutosubmitWatcher(experiment_path, **kwargs)
    else:
        raise ValueError(f"Unknown workflow system: {workflow_system}")
```

### Two Fix Options

**Option A: Fix Imports** (When production watchers exist)
```python
def create_watcher(workflow_system: str, experiment_path: Path,
                  **kwargs) -> 'WorkflowWatcher':
    """Factory function to create appropriate watcher."""
    if workflow_system.lower() == "esm-tools":
        # Use production watcher when it exists
        try:
            from esm_tools_watcher import EsmToolsWatcher
            return EsmToolsWatcher(experiment_path, **kwargs)
        except ImportError:
            # Fall back to example implementation
            from example_esm_tools_watcher import EsmToolsWatcher
            return EsmToolsWatcher(experiment_path, **kwargs)
    elif workflow_system.lower() == "autosubmit":
        from autosubmit_watcher import AutosubmitWatcher
        return AutosubmitWatcher(experiment_path, **kwargs)
    else:
        raise ValueError(f"Unknown workflow system: {workflow_system}")
```

**Option B: Plugin Registry** (More flexible)
```python
# In workflow_watcher_interface.py
_WATCHER_REGISTRY: Dict[str, Type['WorkflowWatcher']] = {}

def register_watcher(name: str):
    """Decorator to register a watcher implementation."""
    def decorator(cls: Type['WorkflowWatcher']):
        _WATCHER_REGISTRY[name.lower()] = cls
        return cls
    return decorator

def create_watcher(workflow_system: str, experiment_path: Path,
                  **kwargs) -> 'WorkflowWatcher':
    """Factory function using registry."""
    watcher_class = _WATCHER_REGISTRY.get(workflow_system.lower())
    if watcher_class is None:
        available = ", ".join(_WATCHER_REGISTRY.keys())
        raise ValueError(
            f"Unknown workflow system: {workflow_system}. "
            f"Available: {available}"
        )
    return watcher_class(experiment_path, **kwargs)

# In example_esm_tools_watcher.py
@register_watcher("esm-tools")
class EsmToolsWatcher(WorkflowWatcher):
    ...

# In future autosubmit_watcher.py
@register_watcher("autosubmit")
class AutosubmitWatcher(WorkflowWatcher):
    ...
```

**Recommendation**: Option B (Plugin Registry) - More maintainable and extensible

---

## Implementation Effort Estimates

### By Component

| Component | Complexity | Estimated Lines | Est. Time | Priority |
|-----------|-----------|----------------|-----------|----------|
| **Snakemake Scripts** | | | | |
| initialize_watcher.py | Medium | 100-150 | 1 day | P0 |
| scan_files.py | Medium | 120-180 | 1.5 days | P0 |
| generate_fingerprint.py | Medium | 150-200 | 1.5 days | P0 |
| scan_errors.py | High | 200-250 | 2 days | P1 |
| extract_metadata.py | High | 180-220 | 2 days | P1 |
| compute_dependencies.py | Very High | 250-300 | 3 days | P2 |
| upload_to_tellus.py | Medium-High | 180-220 | 2 days | P1 |
| **Production Watchers** | | | | |
| Production EsmToolsWatcher | High | 600-800 | 3 days | P1 |
| AutosubmitWatcher | High | 650-850 | 4 days | P2 |
| **Integration** | | | | |
| Tellus Client | Medium | 200-250 | 1.5 days | P1 |
| Config Validator | Medium | 150-200 | 1 day | P1 |
| Factory Fix (Registry) | Low | 50-80 | 0.5 days | P0 |
| **Testing** | | | | |
| Unit Tests | High | ~1600 | 3 days | P1 |
| Integration Tests | High | ~1130 | 2.5 days | P2 |
| Test Fixtures | Medium | N/A | 1 day | P1 |
| **TOTAL** | | **~4560 lines** | **~30.5 days** | |

### MVP Subset (P0 + Critical P1)

| Component | Est. Time |
|-----------|-----------|
| initialize_watcher.py | 1 day |
| scan_files.py | 1.5 days |
| generate_fingerprint.py | 1.5 days |
| scan_errors.py | 2 days |
| extract_metadata.py | 2 days |
| upload_to_tellus.py | 2 days |
| Tellus Client | 1.5 days |
| Config Validator | 1 day |
| Factory Fix | 0.5 days |
| Unit Tests (subset) | 2 days |
| **MVP TOTAL** | **~15.5 days** |

---

## Recommended Implementation Phases

### Phase 0: Foundation Fixes (0.5 days)
- Fix factory function using registry pattern
- Add configuration validation
- Set up basic testing infrastructure

### Phase 1: Minimal Viable Product (2 weeks)
**Goal**: End-to-end workflow for a single experiment

**Components**:
1. `initialize_watcher.py` - Create watcher instances
2. `scan_files.py` - Discover and classify files
3. `generate_fingerprint.py` - Produce basic fingerprint
4. Basic unit tests for above

**Output**: Can generate a simple fingerprint JSON for one experiment

### Phase 2: Error Detection & Metadata (1.5 weeks)
**Goal**: Add value through error detection and rich metadata

**Components**:
1. `scan_errors.py` - Apply error detection patterns
2. `extract_metadata.py` - Extract workflow metadata
3. Enhanced fingerprint with errors and metadata
4. Unit tests for error detection

**Output**: Fingerprints include detected errors and workflow metadata

### Phase 3: Tellus Integration (1 week)
**Goal**: Automated upload to metadata management system

**Components**:
1. `tellus_client.py` - API client wrapper
2. `upload_to_tellus.py` - Upload script
3. Configuration for Tellus connection
4. Integration tests with mocked Tellus API

**Output**: Fingerprints automatically uploaded to Tellus

### Phase 4: Production Hardening (2 weeks)
**Goal**: Robust production deployment

**Components**:
1. Production ESM-Tools watcher
2. Comprehensive test suite
3. Error handling and retry logic
4. Logging and monitoring hooks

**Output**: Production-ready for ESM-Tools workflows

### Phase 5: Advanced Features (2 weeks)
**Goal**: Dependency analysis and multi-system support

**Components**:
1. `compute_dependencies.py` - Dependency graph analysis
2. Autosubmit watcher implementation
3. Performance optimization
4. Advanced integration tests

**Output**: Full-featured system supporting multiple workflow systems

---

## Known Issues to Address

### Issue 1: Missing Set Import
- **File**: `example_esm_tools_watcher.py:57`
- **Fix**: Add `from typing import Set` to imports
- **Impact**: Currently causes NameError if code is run
- **Effort**: 1 minute

### Issue 2: Factory Import Bugs
- **File**: `workflow_watcher_interface.py:810-814`
- **Fix**: Implement registry pattern (see Gap Category 6)
- **Impact**: Factory function cannot be used
- **Effort**: 0.5 days

### Issue 3: Deleted Deployment Include
- **File**: `workflow/Snakefile:361`
- **Issue**: References deleted `workflow/rules/deployment.smk`
- **Fix**: Remove `include: "rules/deployment.smk"` line
- **Impact**: Snakemake workflow fails to parse
- **Effort**: 1 minute

---

## Dependencies Between Gaps

```
Priority 0 (Foundation):
└── Factory Fix
    └── Config Validator

Priority 1 (MVP Scripts):
├── initialize_watcher.py
│   └── Requires: Factory Fix
├── scan_files.py
│   └── Requires: initialize_watcher.py
├── scan_errors.py
│   └── Requires: scan_files.py
├── extract_metadata.py
│   └── Requires: initialize_watcher.py
└── generate_fingerprint.py
    └── Requires: All above scripts

Priority 1 (Integration):
├── Tellus Client
│   └── No dependencies
└── upload_to_tellus.py
    ├── Requires: Tellus Client
    └── Requires: generate_fingerprint.py

Priority 2 (Advanced):
├── compute_dependencies.py
│   └── Requires: scan_files.py, extract_metadata.py
├── Production EsmToolsWatcher
│   └── Requires: MVP scripts working
└── AutosubmitWatcher
    └── Requires: MVP scripts working
```

---

## Questions for Planning

1. **Autosubmit Support Timeline**: When is Autosubmit watcher needed? Can Phase 5 be deferred?

2. **Dependency Analysis Priority**: Is `compute_dependencies.py` critical for MVP, or can it be Phase 5?

3. **Testing Strategy**: Should we aim for 80% coverage before declaring MVP complete?

4. **Tellus API**: What authentication does Tellus API use? (API keys, OAuth, etc.)

5. **ESM-Tools Versions**: Which ESM-Tools versions need support? (5.x, 6.x, both?)

6. **Deployment**: Will there be a staging environment for testing Tellus integration?

---

## Document Maintenance

**Update This Document When**:
- New scripts are implemented (remove from Gap Category 1)
- New watchers are added (remove from Gap Category 2)
- Tellus client is created (remove from Gap Category 3)
- Tests are written (update Gap Category 4)
- Known issues are fixed (remove from Known Issues section)

**Last Review**: 2025-10-07
**Next Review Due**: Before next release tag (see `PRE_RELEASE_CHECKLIST.md`)

---

## References

- **Implementation Status**: See `IMPLEMENTATION_STATUS.md` for current state
- **Pre-Release Checklist**: See `PRE_RELEASE_CHECKLIST.md` before tagging versions
- **Documentation Audit**: See `DOCUMENTATION_AUDIT_PROCESS.md` for maintenance procedures
- **Tellus API**: `~/Code/github.com/pgierz/tellus`
- **Tellus Web**: `~/Code/github.com/pgierz/tellus-web`
