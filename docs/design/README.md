# Tellus Client Design Documentation

**Iteration 1: Foundation & Architecture**
**Agent: Agent 1 - API Research & Interface Design**
**Date: 2025-10-07**
**Status: DESIGN COMPLETE - AWAITING AGENT 0 REVIEW**

---

## Overview

This directory contains complete interface design documentation for the Tellus REST API client that will be implemented in Iteration 2. The client provides a thin, focused wrapper (~200-250 lines) for integrating the Snakemake fingerprinting workflow with the Tellus simulation management system.

---

## Documents

### 1. [tellus_client_interface_design.md](./tellus_client_interface_design.md) (Main Design)
**Size:** 947 lines, 27KB

**Contents:**
- Executive summary with key design decisions
- Complete API endpoint research and mapping
- TellusClient class design (connection management, auto-discovery, HTTP wrapper)
- TellusSimulationAPI class design (6 required methods)
- Error handling strategy with exception hierarchy
- Configuration design supporting 3 key patterns
- Return type conventions and rationale
- Design rationale for all major decisions
- Usage examples for workflow integration
- Integration notes for Agents 2, 3, 4
- Open questions for Agent 0 coordination

**Start here:** This is the primary design document.

### 2. [tellus_client_api_reference.md](./tellus_client_api_reference.md) (API Reference)
**Size:** 1,187 lines, 39KB

**Contents:**
- Class diagrams (ASCII art)
- Complete method signatures with full type hints
- Detailed docstrings for every method (~50-100 lines each)
- Exception class specifications with examples
- Type aliases and constants
- Import examples and usage patterns
- Code examples for every method

**Use for:** Implementation reference, method signatures, docstring templates.

### 3. [tellus_client_architecture_diagram.md](./tellus_client_architecture_diagram.md) (Visual Reference)
**Size:** 478 lines, 31KB

**Contents:**
- High-level architecture diagram
- Data flow diagrams (find/create simulation)
- Configuration resolution flowchart
- Auto-discovery algorithm visualization
- Error handling flow diagram
- Exception hierarchy diagram
- File structure layout
- Integration example with workflow script
- Performance characteristics table

**Use for:** Visual overview, understanding data flows, explaining design to team.

### 4. [AGENT1_SUMMARY.md](./AGENT1_SUMMARY.md) (Executive Summary)
**Size:** 407 lines, 13KB

**Contents:**
- Deliverables summary
- Key design decisions with rationale
- Critical discoveries from API research
- API endpoint mapping table
- Class structure overview
- Coordination checklist
- Integration points for other agents
- Open questions for Agent 0
- Code size estimates
- Testing strategy

**Use for:** Quick overview, coordination meetings, handoff to Iteration 2.

---

## Quick Reference

### Key Design Decisions

1. **HTTP Library:** httpx (matches Tellus server, async-ready)
2. **Return Types:** Dict (not Pydantic DTOs - keeps client simple)
3. **Field Mapping:** `experiment_id` (workflow) → `expid` → `simulation_id` (API)
4. **Configuration:** Support 3 patterns (nested, server_url, flat)
5. **Auto-Discovery:** Port scan 1968-2000 with health check
6. **Error Handling:** Custom exception hierarchy, exponential backoff retry

### Class Structure

```
TellusClient (Low-Level HTTP)
├── Connection management
├── Auto-discovery
├── Request/response handling
└── Error translation

TellusSimulationAPI (High-Level Domain)
├── find_simulation_by_expid()
├── create_simulation()
├── find_or_create_simulation()  ← Primary workflow entry point
├── update_simulation()
├── add_attribute()
└── get_simulation_attributes()
```

### API Endpoint Mapping

| **Method** | **Endpoint** | **HTTP** |
|------------|-------------|----------|
| find_simulation_by_expid() | /simulations/?search={expid} | GET |
| create_simulation() | /simulations/ | POST |
| update_simulation() | /simulations/{id} | PUT |
| add_attribute() | /simulations/{id}/attributes | POST |
| get_simulation_attributes() | /simulations/{id}/attributes | GET |

### Exception Hierarchy

```
TellusClientError (base)
├── TellusConnectionError (cannot reach server)
├── TellusTimeoutError (request timeout)
└── TellusAPIError (HTTP 4xx/5xx)
    ├── TellusNotFoundError (404)
    ├── TellusValidationError (422)
    └── TellusConflictError (400/409)
```

---

## Implementation Guide

### For Iteration 2 Implementers

**File structure to create:**
```
workflow/scripts/tellus_client/
├── __init__.py
├── client.py          # TellusClient class (~120-150 lines)
├── api.py             # TellusSimulationAPI class (~80-100 lines)
├── exceptions.py      # Exception hierarchy (~30-40 lines)
└── config.py          # Config helpers (optional, ~30-40 lines)
```

**Dependencies:**
```toml
httpx = ">=0.25.0"
```

**Code size target:** 200-250 lines total

**Key implementation steps:**
1. Start with `exceptions.py` (simplest)
2. Implement `TellusClient` core (without auto-discovery)
3. Add auto-discovery to `TellusClient`
4. Implement `TellusSimulationAPI` methods
5. Add retry logic and error handling
6. Write tests (Agent 4 design)

---

## Research Methodology

### Files Analyzed

1. **Tellus API Router:**
   `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/web/routers/simulations.py`
   - 1,390 lines
   - All endpoints, request/response models, error handling

2. **Tellus DTOs:**
   `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/application/dtos.py`
   - 1,616 lines
   - CreateSimulationDto, SimulationDto, UpdateSimulationDto structures

3. **Reference Client:**
   `/Users/pgierz/Code/github.com/pgierz/tellus/src/tellus/interfaces/cli/rest_client.py`
   - 530 lines
   - Auto-discovery pattern, error handling, REST client structure

4. **Integration Guide:**
   `/Users/pgierz/Code/github.com/pgierz/snakemake-workflow-tellus-run-fingerprint/docs/guides/tellus_integration.md`
   - Workflow requirements, configuration patterns

### Critical Discoveries

1. **Field name mapping:** API uses `simulation_id`, NOT `name`
2. **Pagination defaults:** 50 items per page (sufficient for expid search)
3. **Attribute storage:** All values stored as strings
4. **Auto-discovery pattern:** Reference client scans ports 1968-2000
5. **Error responses:** FastAPI returns `{detail: "..."}` structure

---

## Integration with Other Agents

### Agent 2 (Error Handling)
**Needs from this design:**
- Exception hierarchy (Section 4.1)
- Retry logic specification (Section 2.3.1)
- HTTP status mapping (Section 4.2)

**Implements:**
- Exponential backoff in `TellusClient._request()`
- Error detail extraction from FastAPI responses
- Structured logging

### Agent 3 (Configuration)
**Needs from this design:**
- Configuration parameters (Section 5.2)
- Priority resolution algorithm (Section 2.2)
- Validation requirements

**Implements:**
- Config file parsing for 3 patterns
- Environment variable handling
- Default value management

### Agent 4 (Testing)
**Needs from this design:**
- Method signatures (API reference doc)
- Expected behavior (docstrings)
- Mock patterns (architecture doc)

**Implements:**
- Unit tests for all methods
- Auto-discovery tests
- Error handling tests
- Integration tests (optional)

---

## Questions for Agent 0

1. **Metadata merge strategy:** Should `find_or_create_simulation()` update metadata if simulation exists?
   - Current: No, returns existing as-is
   - Recommendation: Keep current (idempotent)

2. **Bulk operations:** Add `create_simulations(List[...])` method?
   - Current: No bulk support
   - Recommendation: Single operations only (workflow loops if needed)

3. **Authentication:** Plan for API key support now?
   - Current: No auth (localhost only)
   - Recommendation: Add TODO for future

4. **Caching:** Cache `find_simulation_by_expid()` results?
   - Current: No caching
   - Recommendation: Let workflow handle

5. **Logging:** Which library?
   - Recommendation: stdlib `logging` (no dependencies)

---

## Next Steps

### For Agent 0 (Coordination)
1. Review all 4 design documents
2. Verify alignment with coordination baseline
3. Check integration points with Agents 2, 3, 4
4. Resolve open questions
5. Approve design for Iteration 2 implementation

### For Iteration 2 Teams
1. Wait for Agent 0 approval
2. Assign implementation tasks (client, API, exceptions, config)
3. Follow file structure and size targets
4. Reference API reference doc for signatures
5. Implement with tests
6. Integration testing with real Tellus API

---

## Design Quality Metrics

**Completeness:**
- ✓ All 6 required methods designed
- ✓ Complete error handling strategy
- ✓ Configuration from 3 patterns
- ✓ Auto-discovery specified
- ✓ Integration examples provided

**Documentation:**
- ✓ 3,019 lines of design documentation
- ✓ Class diagrams and flow diagrams
- ✓ Complete method signatures
- ✓ Detailed docstrings
- ✓ Usage examples

**Research:**
- ✓ Based on actual Tellus API analysis
- ✓ Reference client pattern followed
- ✓ Critical field mappings identified
- ✓ No assumptions, only facts

**Integration:**
- ✓ Notes for Agents 2, 3, 4
- ✓ Open questions for Agent 0
- ✓ Clear handoff to Iteration 2
- ✓ Testing strategy defined

---

## Document Status

**Design Phase:** COMPLETE
**Implementation Phase:** NOT STARTED (awaiting Iteration 2)
**Testing Phase:** NOT STARTED (awaiting Iteration 2)

**Last Updated:** 2025-10-07
**Version:** 1.0
**Approved by Agent 0:** PENDING

---

## Contact

For questions about this design:
- **Design Agent:** Agent 1 - API Research & Interface Design
- **Review Agent:** Agent 0 - Coordination
- **Documents:** /docs/design/ directory
