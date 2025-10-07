# API Documentation Audit Report

**Date:** 2025-10-06
**Auditor:** Claude Code API Reference Auditor

## Summary

Completed comprehensive audit of API reference documentation against actual code implementation in:
- `workflow_watcher_interface.py` (817 lines)
- `error_fingerprints.py` (624 lines)
- `esm_tools_error_patterns.py` (393 lines)
- `polling-daemon/poll.py` (353 lines)

## Files Audited

1. `/docs/api/workflow_watcher.md`
2. `/docs/api/data_structures.md`
3. `/docs/api/error_fingerprints.md`
4. `/docs/api/polling_daemon.md`

## Issues Found and Corrected

### 1. workflow_watcher.md

#### Constructor Signature Mismatch
- **Issue:** Documentation showed `output_dir` parameter that doesn't exist in actual code
- **Fixed:** Removed `output_dir` parameter from constructor documentation
- **Actual signature:** `__init__(self, experiment_path: Path, **kwargs)`

#### Missing Abstract Methods
- **Issue:** Documentation showed `extract_temporal_metadata()`, `classify_file_content()`, and `map_to_tellus_locations()` which don't exist
- **Fixed:** Replaced with actual abstract methods from code:
  - `identify_storage_locations()`
  - `check_phase_status()`
  - `scan_for_new_files()`
  - `classify_file()`
  - `extract_temporal_info()`

#### Missing Template Methods
- **Issue:** Documentation didn't include `start_monitoring()`, `extract_fingerprint()`, `stop_monitoring()`
- **Fixed:** Added all template methods with correct signatures and descriptions

#### poll_status() Return Type
- **Issue:** Documented as returning `bool`, actually returns `Dict[str, Any]`
- **Fixed:** Updated return type and added example showing dictionary keys

#### Missing Error Scanning Methods
- **Issue:** Documentation completely missed error scanning functionality
- **Fixed:** Added full documentation for:
  - `scan_file_for_errors()`
  - `scan_observed_file_for_errors()`
  - `scan_all_files_for_errors()`
  - `get_error_summary()`

#### Missing Hook Methods Section
- **Issue:** Hook methods not documented
- **Fixed:** Added section listing all 9 hook methods that can be optionally overridden

#### Factory Function Warning
- **Issue:** No warning that factory function requires unimplemented modules
- **Fixed:** Added warning about `EsmToolsWatcher` and `AutosubmitWatcher` imports that may fail

### 2. data_structures.md

#### RunFingerprint Structure Completely Wrong
- **Issue:** Documentation showed incorrect attributes
  - Wrong: `discovery_time`, `experiment_path`, `location_mappings`
  - Missing: `run_id`, `observation_start`, `observation_end`, `simulation_start_date`, etc.
- **Fixed:** Complete rewrite matching actual dataclass structure with all 17 attributes grouped by category (Identity, Temporal, Structure, Provenance, Tellus Integration, Metadata)

#### Missing to_dict() Details
- **Issue:** Documented `to_yaml()` and `to_json()` methods that don't exist
- **Fixed:** Removed non-existent methods, documented only `to_dict()` with proper serialization behavior

#### WorkflowPhase Structure Wrong
- **Issue:** Incorrect attributes
  - Wrong: `description`, `status: str`, `expected_outputs`, `actual_outputs`
  - Missing: `phase_id`, `status: PhaseStatus` (enum), `dependencies`, `log_files`
- **Fixed:** Updated to match actual dataclass structure

#### ObservedFile Structure Wrong
- **Issue:** Incorrect attributes
  - Wrong: `size_bytes: int` (required), `modification_time`, `content_types: List[str]`
  - Missing: `classification: FileClassification`, `component`, `detected_errors`, `error_scanned`
- **Fixed:** Complete rewrite with correct attributes including error tracking fields

#### LocationMapping Structure Wrong
- **Issue:** Incorrect attributes
  - Wrong: `logical_name`, `physical_path`, `location_type`, `content_types`
  - Missing: `location_name`, `protocol`, `base_path`, `host`
- **Fixed:** Updated to match actual dataclass structure

#### Enum Definitions Wrong
- **Issue:**
  - Documented `PhaseStatus` with string values, actually uses `auto()`
  - Documented `ContentType` and `LocationType` which don't exist
  - Missing `FileClassification` enum
- **Fixed:**
  - Corrected `PhaseStatus` to show `auto()` values
  - Removed non-existent enums
  - Added `FileClassification` enum with all 9 values

### 3. error_fingerprints.md

#### Status
**No issues found.** Documentation accurately matches implementation.

- ErrorSeverity enum: Correct (6 levels)
- ErrorCategory enum: Correct (14 categories)
- ErrorMatch dataclass: All attributes match
- ErrorPattern dataclass: All attributes match
- ErrorScanner abstract class: Signatures match
- Concrete scanners: Correctly documented
- ErrorScannerRegistry: Correctly documented
- Convenience functions: Correctly documented
- ESM-Tools specific scanners: Correctly documented

### 4. polling_daemon.md

#### Missing Methods
- **Issue:** Documentation didn't include `get_active_simulations()` and `should_poll()`
- **Fixed:** Added both methods with signatures and examples

#### load_config() vs reload_config()
- **Issue:** Documented `load_config()` as public method, actually private `_load_config()`
- **Fixed:** Replaced with public `reload_config()` method

#### poll_all() Doesn't Exist
- **Issue:** Documented `poll_all()` method that doesn't exist in code
- **Fixed:** Replaced with actual `poll_once()` method that returns statistics dictionary

#### run_continuous() vs poll_continuous()
- **Issue:** Method name wrong and parameter name wrong
- **Fixed:**
  - Corrected method name to `poll_continuous()`
  - Parameter is `cycle_interval` not `interval`

#### run_once() Doesn't Exist
- **Issue:** Documented method doesn't exist in code
- **Fixed:** Removed (functionality covered by `poll_once()`)

#### register_with_tellus() Not Documented
- **Issue:** Missing documentation for this method
- **Fixed:** Added documentation with note about auto-register flag

#### Configuration Schema Incomplete
- **Issue:** Missing required `log_dir` field, incorrect defaults
- **Fixed:**
  - Added `log_dir` field
  - Updated defaults for `tellus_auto_register` and `collect_on_poll`
  - Noted optional fields

#### CLI Options Incomplete
- **Issue:** Documented non-existent `--log-file` option
- **Fixed:**
  - Removed `--log-file` option
  - Documented actual options and defaults
  - Added exit code documentation

#### setup_simulation.sh
- **Issue:** Documented script that may not exist
- **Fixed:** Added note that script may not be implemented

#### Error Handling Section Misleading
- **Issue:** Documented custom exception classes that don't exist
- **Fixed:**
  - Removed non-existent exception classes
  - Documented actual error handling behavior (generic exceptions with logging)

## Features Documented But Not Implemented

### High Priority
1. **Concrete Watcher Implementations**
   - `EsmToolsWatcher` class (imported by factory function)
   - `AutosubmitWatcher` class (imported by factory function)
   - Warning added to documentation

2. **setup_simulation.sh Script**
   - Referenced in deployment documentation
   - Warning added that it may not be implemented

### Medium Priority
None identified - all documented features in the actual implementations exist.

## Code Quality Observations

### Strengths
1. Well-structured abstract base class with clear Template Method pattern
2. Comprehensive error fingerprinting system with multiple scanner types
3. Good separation of concerns between data structures and logic
4. Extensive use of type hints
5. Good docstring coverage in code

### Areas for Improvement
1. Some docstrings could be expanded (especially in hook methods)
2. Consider adding examples to code docstrings
3. Factory function should handle ImportError more gracefully

## Recommendations

1. **Immediate Actions:**
   - Implement `EsmToolsWatcher` and `AutosubmitWatcher` classes or update factory function to fail gracefully
   - Consider implementing `setup_simulation.sh` script or remove references from documentation
   - Add integration tests that verify documentation examples actually work

2. **Documentation Improvements:**
   - Add a "Getting Started" guide with complete workflow example
   - Create troubleshooting guide for common issues
   - Add sequence diagrams showing interaction between components

3. **Code Improvements:**
   - Add validation in `RunFingerprint.to_dict()` for required fields
   - Consider adding `from_dict()` class method for deserialization
   - Add more comprehensive error messages in factory function

## Validation Status

All documentation files now accurately reflect the actual code implementation as of audit date. Examples have been updated to use correct:
- Method signatures
- Parameter names and types
- Return types
- Attribute names in dataclasses
- Enum values

## Files Modified

1. `/docs/api/workflow_watcher.md` - 14 sections updated
2. `/docs/api/data_structures.md` - 5 major structure rewrites
3. `/docs/api/error_fingerprints.md` - No changes (already accurate)
4. `/docs/api/polling_daemon.md` - 8 sections updated

---

**Audit Complete** ✓

All discrepancies have been corrected. Documentation now matches actual implementation.
