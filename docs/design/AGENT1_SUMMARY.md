# Agent 1: API Research & Interface Design - Summary Report

**Date:** 2025-10-07
**Agent:** Agent 1 - API Research & Interface Design
**Status:** DESIGN COMPLETE - READY FOR AGENT 0 REVIEW

---

## Deliverables

### 1. Main Interface Design Document
**File:** `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/design/tellus_client_interface_design.md`

**Contents:**
- Executive summary with key design decisions
- Complete API endpoint research and mapping
- TellusClient class design (connection management, auto-discovery, HTTP wrapper)
- TellusSimulationAPI class design (6 required methods)
- Error handling strategy with exception hierarchy
- Configuration design supporting 3 key patterns
- Return type conventions (Dict, not Pydantic)
- Design rationale for all major decisions
- Usage examples for workflow integration
- Notes for Agents 2, 3, 4 (Error Handling, Configuration, Testing)
- Open questions for Agent 0 coordination

### 2. Complete API Reference
**File:** `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/design/tellus_client_api_reference.md`

**Contents:**
- Class diagrams (ASCII art)
- Complete method signatures with type hints
- Detailed docstrings for every method
- Exception class specifications
- Type aliases and constants
- Import examples

---

## Key Design Decisions

### Decision 1: HTTP Library - httpx
**Choice:** httpx (not requests)
**Rationale:**
- Matches Tellus server implementation
- Async-ready for future expansion
- Better timeout handling
- HTTP/2 support
- Similar API to requests (easy migration)

### Decision 2: Return Types - Dict
**Choice:** Return Dict[str, Any] (not Pydantic DTOs)
**Rationale:**
- Keeps client thin (~200-250 lines)
- No coupling to Tellus DTO classes
- Workflow can convert to DTOs if needed
- Easier testing (mock responses are dicts)
- Flexibility for workflow scripts

### Decision 3: Field Mapping - expid → simulation_id
**Critical Discovery:** Tellus API uses `simulation_id` field, NOT `name` field
**Solution:**
- Client method: `find_simulation_by_expid(expid: str)`
- API call: `GET /simulations/?search={expid}`
- Validation: Client verifies `simulation_id` exactly matches `expid`
- Transparent mapping in all methods

### Decision 4: Configuration Resolution
**Support 3 patterns:**
1. `tellus.api_url` (preferred)
2. `tellus.server_url` + API version
3. `tellus_api_url` (flat, legacy)

**Priority order:**
1. Constructor parameter
2. Environment variable `TELLUS_API_URL`
3. Config file
4. Auto-discovery
5. Default

### Decision 5: Auto-Discovery Strategy
**Implementation:**
- Scan ports 1968-2000
- Health check: `GET http://localhost:{port}/api/v0a3/health`
- 1-second timeout per port
- Returns first healthy server
- Only used if no explicit config

### Decision 6: Error Handling
**Exception Hierarchy:**
```
TellusClientError (base)
├── TellusConnectionError (cannot reach server)
├── TellusTimeoutError (request timeout)
└── TellusAPIError (HTTP errors)
    ├── TellusNotFoundError (404)
    ├── TellusValidationError (422)
    └── TellusConflictError (400/409)
```

**Integration point:** Agent 2 implements retry logic in `_request()` method

---

## API Endpoint Mapping

| **Client Method** | **HTTP** | **Endpoint** | **Use Case** |
|-------------------|----------|--------------|--------------|
| `find_simulation_by_expid()` | GET | `/simulations/?search={expid}` | Find existing simulation |
| `create_simulation()` | POST | `/simulations/` | Create new simulation |
| `find_or_create_simulation()` | Combo | Both above | Idempotent workflow entry point |
| `update_simulation()` | PUT | `/simulations/{id}` | Update metadata |
| `add_attribute()` | POST | `/simulations/{id}/attributes` | Add/update single attribute |
| `get_simulation_attributes()` | GET | `/simulations/{id}/attributes` | Get all attributes |

---

## Class Structure

### TellusClient (Low-Level HTTP)
**Responsibilities:**
- HTTP connection management
- Request/response handling
- Auto-discovery
- Context manager support

**Size estimate:** ~120-150 lines

**Key methods:**
- `__init__()` - Configuration resolution
- `_resolve_base_url()` - Priority-based URL resolution
- `discover_api_server()` - Port scanning with health checks
- `_request()` - HTTP wrapper with retry logic
- `__enter__/__exit__()` - Context manager

### TellusSimulationAPI (High-Level Domain)
**Responsibilities:**
- Simulation CRUD operations
- expid ↔ simulation_id mapping
- Attribute management

**Size estimate:** ~80-100 lines

**Required methods (6):**
1. `find_simulation_by_expid(expid: str) -> Optional[Dict]`
2. `create_simulation(expid: str, metadata: Dict) -> Dict`
3. `find_or_create_simulation(expid: str, metadata: Dict) -> Dict`
4. `update_simulation(sim_id: str, data: Dict) -> Dict`
5. `add_attribute(sim_id: str, key: str, value: Any) -> None`
6. `get_simulation_attributes(sim_id: str) -> Dict`

---

## Coordination Check

### ✓ Alignment with tellus_integration.md
- Supports auto-registration workflow
- Handles SimulationEntity creation
- Supports attribute-based status tracking
- API endpoint mapping matches documented needs

### ✓ Alignment with Coordination Report
- Client is thin wrapper (~200-250 lines total)
- Uses expid field mapping correctly
- Supports 3 config key patterns
- Error classes defined exactly as specified
- Follows reference client pattern

### ✓ Method Names Intuitive
- `find_simulation_by_expid()` - Clear search intent
- `find_or_create_simulation()` - Idempotent workflow entry
- `add_attribute()` - Granular updates
- All methods match fingerprinting use case

### ✓ Terminology Consistency
- "expid" for experiment identifier (workflow term)
- "simulation_id" for API field (Tellus term)
- Client handles translation transparently

---

## Integration Points for Other Agents

### Agent 2 (Error Handling)
**Needs to implement:**
1. Retry logic with exponential backoff in `TellusClient._request()`
2. Error detail extraction from FastAPI responses
3. Structured logging integration
4. Exception class hierarchy (Section 4.1 of design doc)

**Provided:**
- Complete exception hierarchy specification
- HTTP status → exception mapping table
- Error handling integration points in `_request()`

### Agent 3 (Configuration)
**Needs to implement:**
1. Configuration parameter validation
2. Config file parsing for 3 patterns
3. Environment variable handling
4. Default value management

**Provided:**
- Complete configuration parameters table (Section 5.2)
- Priority resolution algorithm (Section 2.2)
- Validation requirements

### Agent 4 (Testing)
**Needs to implement:**
1. Auto-discovery tests (mock httpx responses)
2. Configuration priority tests
3. Each API method test (happy path + errors)
4. Context manager cleanup tests
5. Retry logic tests

**Provided:**
- Complete method signatures with docstrings
- Mock patterns and test scenarios
- Expected behavior documentation

---

## Open Questions for Agent 0

### Q1: Metadata Merge Strategy
**Question:** Should `find_or_create_simulation()` update metadata if simulation exists?
- **Current design:** No, returns existing as-is
- **Alternative:** Merge/update metadata on existing simulations

**Recommendation:** Keep current design (no update). Rationale: Idempotency is more important than auto-merging. Workflow can explicitly call `update_simulation()` if needed.

### Q2: Bulk Operations Support
**Question:** Should client support bulk operations (create multiple simulations)?
- **Current design:** No, single operations only
- **Alternative:** Add `create_simulations(List[...])` method

**Recommendation:** No bulk operations. Rationale: Keeps client simple, workflow can loop if needed.

### Q3: Authentication/API Keys
**Question:** Should we plan for authentication now?
- **Current design:** None (localhost development only)
- **Future:** Add `api_key` parameter when Tellus implements auth

**Recommendation:** No auth in Iteration 1. Add TODO comment in code for future enhancement.

### Q4: Response Caching
**Question:** Should client cache `find_simulation_by_expid()` results?
- **Pro:** Reduces API calls in workflow loops
- **Con:** Adds complexity, stale data risk, cache invalidation logic

**Recommendation:** No caching. Let workflow handle if needed (e.g., store result in Snakemake variable).

### Q5: Logging Library
**Question:** Which logging library to use?
- **Options:** stdlib `logging`, `loguru`, `structlog`

**Recommendation:** stdlib `logging`. Rationale: No dependencies, sufficient for client needs, workflow can configure handlers.

---

## Research Findings

### Critical Discovery: Field Name Mismatch
**Issue:** Coordination report mentioned potential `name` vs `expid` confusion.

**Investigation:** Analyzed Tellus DTOs (`/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py`)

**Finding:** Tellus API uses `simulation_id` field, NOT `name` field.

**Impact:**
- CreateSimulationDto has `simulation_id: str` field (line 94)
- SimulationDto has both `simulation_id: str` and `uid: str` (lines 117-118)
- `simulation_id` is the user-provided expid
- `uid` is the system-generated UUID

**Solution:** Client methods accept `expid` parameter, map to `simulation_id` in API calls.

### Discovery: Pagination Defaults
**Finding:** Tellus API defaults to 50 items per page (PaginationInfo, line 70)

**Impact:** `find_simulation_by_expid()` only searches first 50 results. This is acceptable because:
1. Search is text-based, expid should be in first page
2. Client validates exact match on `simulation_id`
3. Workflow typically has unique expids

### Discovery: Attribute Storage
**Finding:** All attributes stored as strings in Tellus (AttributeRequest, line 34)

**Impact:** Client converts all values to string via `str(value)`. Workflow must parse back to original types.

**Design choice:** Document this in `add_attribute()` docstring, provide examples for datetime/int/bool conversion.

---

## Code Size Estimates

| **Component** | **Estimated Lines** | **Notes** |
|---------------|---------------------|-----------|
| `client.py` (TellusClient) | 120-150 | Includes __init__, _request, discovery, context manager |
| `api.py` (TellusSimulationAPI) | 80-100 | 6 required methods + helper methods |
| `exceptions.py` | 30-40 | 6 exception classes with docstrings |
| `config.py` (optional) | 30-40 | Configuration helpers (can be in client.py) |
| **Total** | **200-250 lines** | Matches coordination report target |

---

## Testing Strategy

### Unit Tests (for Agent 4)
1. **Auto-discovery:**
   - Mock httpx responses for port scanning
   - Test successful discovery
   - Test no server found
   - Test partial failures

2. **Configuration priority:**
   - Test each priority level (constructor > env > config > discovery > default)
   - Test all 3 config patterns

3. **API methods:**
   - Happy path for each of 6 methods
   - Error cases (404, 422, 400, 500, timeout, connection)
   - expid → simulation_id mapping

4. **Error handling:**
   - Each exception type raised correctly
   - HTTP status → exception mapping
   - Error detail extraction

5. **Context manager:**
   - Cleanup on success
   - Cleanup on exception

### Integration Tests (optional)
- Real Tellus API server (if available)
- End-to-end workflow simulation
- Performance testing (auto-discovery speed)

---

## Documentation Status

### ✓ Complete
- Interface design document (14 sections, 200+ lines)
- API reference document (complete method signatures)
- Class diagrams
- Usage examples
- Error handling specifications
- Configuration design

### ✓ Design Rationale Documented
- All major decisions explained
- Trade-offs discussed
- Alternatives considered

### ✓ Integration Points Clear
- Notes for Agent 2 (Error Handling)
- Notes for Agent 3 (Configuration)
- Notes for Agent 4 (Testing)
- Open questions for Agent 0 (Coordination)

---

## Files Created

1. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/design/tellus_client_interface_design.md`
   - 800+ lines
   - 14 major sections
   - Complete interface design

2. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/design/tellus_client_api_reference.md`
   - 700+ lines
   - Detailed method signatures
   - Complete docstrings

3. `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/design/AGENT1_SUMMARY.md`
   - This file
   - Executive summary for Agent 0

---

## Recommendation for Agent 0

**Design Status:** COMPLETE and READY FOR REVIEW

**Next Steps:**
1. **Agent 0 Review:** Review design documents, provide feedback
2. **Coordination Check:** Verify alignment with other agents' designs
3. **Approval:** Approve design for Iteration 2 implementation
4. **Handoff:** Pass design to Iteration 2 implementation agents

**Design Quality:** High confidence
- Based on actual Tellus API analysis (not assumptions)
- Follows reference client pattern
- Addresses all coordination report requirements
- Clear integration points for other agents
- Comprehensive documentation

**No Blockers:** All required information gathered from Tellus codebase.

---

## Signatures

**Designed by:** Agent 1 - API Research & Interface Design
**Date:** 2025-10-07
**Status:** DESIGN COMPLETE - AWAITING AGENT 0 REVIEW
