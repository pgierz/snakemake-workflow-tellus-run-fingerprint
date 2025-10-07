# Documentation Enhancement Requirements

**Project:** Tellus API Client Documentation
**Date:** 2025-10-07
**Agent:** Agent 0 - Documentation Coordinator
**Status:** Requirements Specification

---

## Executive Summary

This document defines requirements for enhancing the Tellus API client documentation with:
1. A beginner-friendly quick-start tutorial (5-10 minute read)
2. Four Mermaid.js architecture diagrams integrated into existing docs
3. Bidirectional cross-linking and navigation improvements

**Context:** The Tellus API client implementation is production-ready (1,758 lines, 106/106 tests passing, 89% coverage). Existing documentation is comprehensive but lacks visual aids and a streamlined entry point for beginners.

**Constraint:** No live Tellus server is available for testing examples. All code examples must be marked appropriately.

---

## 1. Tutorial Requirements

### 1.1 Learning Objectives

**Primary Goal:** Enable a Python developer with no Tellus experience to successfully upload a fingerprint to a local Tellus instance in under 15 minutes.

**After completing this tutorial, learners should be able to:**
1. Install and start a local Tellus server
2. Configure the Tellus client with minimal settings
3. Create a TellusClient and TellusSimulationAPI instance
4. Upload a fingerprint using `upload_fingerprint_to_tellus()`
5. Verify the upload was successful
6. Understand when to read detailed documentation

**Prerequisites:**
- Python 3.9+ installed
- Basic Python knowledge (imports, functions, dicts)
- Familiarity with YAML configuration files
- Command line comfort (running commands, setting env vars)
- NO prior knowledge of Tellus required

**Time Budget:**
- Reading: 5-7 minutes
- Setup (Tellus server): 2-3 minutes
- Following examples: 3-5 minutes
- **Total: 10-15 minutes**

### 1.2 Tutorial Structure

**File Location:** `/docs/guides/tellus_quickstart.md`

**Required Sections:**

#### Section 1: Introduction (1-2 paragraphs)
- What is Tellus? (1 sentence: "metadata tracking system for scientific simulations")
- What will you learn? (3 bullet points matching learning objectives)
- Link to full documentation for advanced users

#### Section 2: Prerequisites (Checklist)
- System requirements (Python version, disk space)
- Required packages to install
- Verification commands to confirm setup

#### Section 3: Starting Tellus (2-3 minutes)
- Two methods: Docker OR Python direct
- Health check verification
- Troubleshooting box for "server won't start"

#### Section 4: Your First Upload (5-7 minutes)
- **Step 1:** Minimal configuration (3 lines of YAML)
- **Step 2:** Create client (5 lines of Python)
- **Step 3:** Prepare sample fingerprint data (show structure)
- **Step 4:** Upload with `upload_fingerprint_to_tellus()`
- **Step 5:** Verify upload succeeded

#### Section 5: Understanding the Output (1-2 minutes)
- What the upload result dict contains
- How to check attributes in Tellus
- What happens to your data (compression, attributes)

#### Section 6: Next Steps (1 minute)
- Link to Configuration Guide (for env vars, advanced settings)
- Link to Integration Guide (for workflow integration)
- Link to Troubleshooting (for common issues)
- Link to API Reference (for complete method docs)

**Total Length Target:** 250-350 lines of markdown (including code blocks)

### 1.3 Content Guidelines

#### Handling "No Server Available" Limitation

**Strategy:** Mark all code examples with clear indicators:

```markdown
**Example code** (requires running Tellus server):

\`\`\`python
# This example requires a Tellus server at http://localhost:1968
# See "Starting Tellus" section above for setup instructions

from workflow.scripts.tellus_client import TellusClient
...
\`\`\`
```

**Never:**
- Claim examples were tested when they weren't
- Show example output that wasn't actually captured
- Omit the "requires server" disclaimer

**Always:**
- Start code blocks with disclaimer comment
- Explain what *should* happen if it works
- Link to troubleshooting if it doesn't work

#### Code vs. Concepts Balance

**Show Code For:**
- Import statements (exact imports)
- Configuration structure (actual YAML)
- Method calls (correct signatures)
- Error handling (try/except patterns)

**Explain Concepts For:**
- What Tellus does
- Why configuration precedence matters
- How auto-discovery works
- When to use compression

**Ratio:** Aim for 60% code examples, 40% explanatory text

#### Cross-Link Strategy

**Link to Detailed Docs:**
- Configuration precedence → `/docs/guides/tellus_usage.md` (Configuration Guide)
- Error handling → `/docs/guides/tellus_troubleshooting.md` (Troubleshooting Guide)
- Method signatures → `/docs/api/tellus_client.md` (API Reference)
- Configuration options → `/docs/guides/tellus_integration.md` (Integration Guide)

**Link Format:**
```markdown
For advanced configuration options, see the [Configuration Guide](tellus_usage.md).
```

### 1.4 Style Requirements

**Voice and Tone:**
- Friendly and encouraging (not condescending)
- Direct and action-oriented ("You will...", "Let's...", "Now...")
- Avoid jargon; define terms on first use
- Assume intelligence but not prior knowledge

**Example of Good Tone:**
> "Great! Your fingerprint is now stored in Tellus. Let's verify it uploaded correctly."

**Example of Bad Tone:**
> "Obviously, the fingerprint should now be in the database, assuming you didn't make any mistakes."

**Jargon Policy:**
- First use: "Tellus (metadata tracking system)"
- First use: "fingerprint (snapshot of workflow state)"
- First use: "expid (experiment identifier)"
- Subsequent uses: Use term without definition

**Acronyms:**
- API: Defined on first use as "Application Programming Interface"
- YAML: Defined as "YAML Ain't Markup Language (a configuration format)"
- DTO: Avoid entirely; use "data structure" instead

### 1.5 Admonition Usage

Use MyST Markdown admonition syntax (Jupyter Book compatible):

**Note** (neutral information):
```markdown
\`\`\`{note}
The Tellus client supports both http:// and https:// URLs.
\`\`\`
```

**Warning** (potential issues):
```markdown
\`\`\`{warning}
API keys are sensitive. Never commit them to version control.
\`\`\`
```

**Tip** (helpful suggestions):
```markdown
\`\`\`{tip}
Enable compression for fingerprints larger than 1MB to speed up uploads.
\`\`\`
```

**Frequency:** Max 3 admonitions per section; prioritize warnings

---

## 2. Diagram Specifications

### 2.1 General Diagram Standards

**Mermaid Version:** 9.3.0+ (supported by Jupyter Book)

**Color Palette** (WCAG AA compliant):
- Primary (blue): `#1f77b4` - HTTP requests, main flow
- Success (green): `#2ca02c` - Successful operations
- Warning (orange): `#ff7f0e` - Retries, fallbacks
- Error (red): `#d62728` - Failures, errors
- Neutral (gray): `#7f7f7f` - Defaults, optional paths
- Background: `#f7f7f7` - Node fills

**Node Shape Conventions:**
- Rectangle `[Text]`: Process/action
- Rounded `(Text)`: Start/end points
- Diamond `{Text}`: Decision points
- Cylinder `[(Text)]`: Data stores
- Subroutine `[[Text]]`: Subprocesses

**Arrow Style Conventions:**
- Solid `-->`: Normal flow
- Dashed `-.->`: Optional/fallback flow
- Thick `==>`: High priority/error path
- Labeled: `-- Label -->` for critical decisions

**Complexity Limits:**
- Max 15-20 nodes per diagram
- Max 3 decision branches from any node
- Max 3 levels of nesting
- If exceeding limits, split into multiple diagrams

**Accessibility:**
- All nodes must have text labels (no icon-only)
- Color must not be sole differentiator (use shapes too)
- Provide text description before each diagram
- Alt-text: Diagram file name describes content

### 2.2 Diagram 1: Client-Server Interaction Flow

**Type:** Sequence Diagram

**Purpose:** Show the complete lifecycle of a fingerprint upload, including authentication, retry logic, and error paths.

**Placement:** Insert in `/docs/guides/tellus_integration.md` after line 97 ("## Working with the API")

**Title:** "Fingerprint Upload Sequence"

**Participants:**
1. User Script (Python code)
2. TellusSimulationAPI (high-level API)
3. TellusClient (HTTP client)
4. Tellus Server (REST API)

**Key Flows to Show:**

1. **Happy Path:**
   - User calls `upload_fingerprint_to_tellus()`
   - API finds or creates simulation
   - API serializes fingerprint
   - API compresses (if needed)
   - Client sends POST request with auth
   - Server returns 200 OK
   - API parses response
   - User receives success result

2. **Retry Path:**
   - Client sends POST
   - Server timeout (no response)
   - Client waits (exponential backoff)
   - Client retries (attempt 2/3)
   - Server returns 200 OK

3. **Error Path:**
   - Client sends POST
   - Server returns 422 Validation Error
   - Client throws TellusValidationError
   - User catches exception

**Specification:**
```mermaid
sequenceDiagram
    participant U as User Script
    participant A as TellusSimulationAPI
    participant C as TellusClient
    participant S as Tellus Server

    Note over U,S: Happy Path: Successful Upload
    U->>A: upload_fingerprint_to_tellus(expid, data)
    A->>A: Prepare metadata
    A->>A: Find or create simulation
    A->>A: Serialize fingerprint (JSON)

    alt Fingerprint > 1MB
        A->>A: Compress with gzip
    end

    A->>C: POST /simulations/{id}/attributes
    Note over C: Add auth header (if configured)
    C->>S: HTTP POST with fingerprint

    alt Server timeout
        S--xC: (timeout)
        Note over C: Wait 1s (retry 1/3)
        C->>S: HTTP POST (retry)
        S-->>C: 200 OK
    else Server error
        S-->>C: 422 Validation Error
        C->>A: Raise TellusValidationError
        A->>U: Propagate exception
    else Success
        S-->>C: 200 OK
        C->>A: Parse response
        A->>U: Return upload result
    end
```

**Text Description to Include:**
> "This diagram shows the complete sequence of operations when uploading a fingerprint to Tellus. The upload process involves multiple layers: the user script calls the high-level API, which prepares the data and delegates to the low-level HTTP client. The client handles retries and authentication, communicating with the Tellus server. Three paths are shown: successful upload, retry after timeout, and validation error handling."

### 2.3 Diagram 2: Configuration Precedence Flowchart

**Type:** Flowchart (top-down)

**Purpose:** Visualize the 5-level configuration precedence resolution algorithm for server URL.

**Placement:** Insert in `/docs/guides/tellus_usage.md` after line 89 ("### Configuration Precedence")

**Title:** "Configuration Precedence: Resolving Server URL"

**Decision Flow:**

```mermaid
flowchart TD
    Start([Configuration Resolution]) --> CheckEnv1

    CheckEnv1{Is TELLUS_SERVER_URL<br/>env var set?}
    CheckEnv1 -->|Yes| Return1[Return:<br/>TELLUS_SERVER_URL]
    CheckEnv1 -->|No| CheckEnv2

    CheckEnv2{Is TELLUS_API_URL<br/>env var set?}
    CheckEnv2 -->|Yes| Return2[Return:<br/>TELLUS_API_URL]
    CheckEnv2 -->|No| CheckConfig1

    CheckConfig1{Is config['tellus']<br/>['server_url'] set?}
    CheckConfig1 -->|Yes| Return3[Return:<br/>config server_url]
    CheckConfig1 -->|No| CheckConfig2

    CheckConfig2{Is config['tellus']<br/>['api_url'] set?}
    CheckConfig2 -->|Yes| Return4[Return:<br/>config api_url]
    CheckConfig2 -->|No| CheckLegacy

    CheckLegacy{Is config<br/>['tellus_api_url'] set?}
    CheckLegacy -->|Yes| WarnLegacy[⚠️ Emit deprecation<br/>warning]
    WarnLegacy --> Return5[Return:<br/>tellus_api_url]
    CheckLegacy -->|No| ReturnDefault[Return Default:<br/>http://localhost:1968/api/v0a3]

    Return1 --> End([Use URL])
    Return2 --> End
    Return3 --> End
    Return4 --> End
    Return5 --> End
    ReturnDefault --> End

    style CheckEnv1 fill:#b3d9ff
    style CheckEnv2 fill:#b3d9ff
    style CheckConfig1 fill:#d9f2d9
    style CheckConfig2 fill:#d9f2d9
    style CheckLegacy fill:#ffe6cc
    style Return1 fill:#1f77b4,color:#fff
    style Return2 fill:#1f77b4,color:#fff
    style Return3 fill:#2ca02c,color:#fff
    style Return4 fill:#2ca02c,color:#fff
    style Return5 fill:#ff7f0e,color:#fff
    style ReturnDefault fill:#7f7f7f,color:#fff
    style WarnLegacy fill:#ff7f0e,color:#000
```

**Color Legend to Include:**
- Blue: Environment variables (highest priority)
- Green: Structured config (recommended)
- Orange: Legacy config (deprecated)
- Gray: Default value (lowest priority)

**Text Description:**
> "This flowchart shows how the Tellus client resolves the server URL from multiple possible sources. The algorithm checks five locations in priority order: two environment variables (highest priority), two modern config keys, one legacy config key, and finally a hardcoded default. Environment variables always win, making them ideal for CI/CD and temporary overrides."

### 2.4 Diagram 3: Upload Process Step-by-Step

**Type:** Flowchart (left-to-right)

**Purpose:** Detail the 7-step upload process with conditional compression logic.

**Placement:** Insert in `/docs/api/tellus_client.md` after line 472 ("### upload_fingerprint_to_tellus")

**Title:** "Fingerprint Upload Process (7 Steps)"

**Specification:**

```mermaid
flowchart LR
    Start([upload_fingerprint_to_tellus]) --> Step1

    Step1[Step 1:<br/>Prepare Metadata<br/>extract expid, model_id, attrs]
    Step1 --> Step2

    Step2[Step 2:<br/>Find or Create Simulation<br/>API call: find_or_create_simulation]
    Step2 --> Step3

    Step3[Step 3:<br/>Serialize Fingerprint<br/>Convert dict to JSON string]
    Step3 --> Step4

    Step4{Step 4:<br/>Check Size<br/>> threshold?}
    Step4 -->|Yes| Compress[Compress:<br/>gzip + base64<br/>prefix: 'gzip:']
    Step4 -->|No| Step5
    Compress --> Step5

    Step5[Step 5:<br/>Upload 'fingerprint_latest'<br/>API call: add_attribute]
    Step5 --> Step6

    Step6[Step 6:<br/>Upload Timestamped Snapshot<br/>fingerprint_YYYYMMDD_HHMMSS]
    Step6 --> Step7

    Step7[Step 7:<br/>Upload Metrics<br/>file_count, error_count, etc.]
    Step7 --> Return

    Return([Return Upload Result])

    Step2 -.->|Error| Fail1[Raise TellusUploadError]
    Step5 -.->|Error| Fail2[Raise TellusUploadError]
    Step6 -.->|Error| Fail3[Raise TellusUploadError]
    Step7 -.->|Error| Fail4[Raise TellusUploadError]

    Fail1 --> End([Upload Failed])
    Fail2 --> End
    Fail3 --> End
    Fail4 --> End

    style Step1 fill:#f7f7f7
    style Step2 fill:#f7f7f7
    style Step3 fill:#f7f7f7
    style Step4 fill:#fff3cd
    style Compress fill:#d1ecf1
    style Step5 fill:#f7f7f7
    style Step6 fill:#f7f7f7
    style Step7 fill:#f7f7f7
    style Fail1 fill:#f8d7da,color:#721c24
    style Fail2 fill:#f8d7da,color:#721c24
    style Fail3 fill:#f8d7da,color:#721c24
    style Fail4 fill:#f8d7da,color:#721c24
    style Return fill:#d4edda
```

**Text Description:**
> "The upload process consists of 7 sequential steps. Steps 1-3 prepare the data: extracting metadata, ensuring the simulation exists in Tellus, and converting the fingerprint to JSON. Step 4 conditionally compresses large fingerprints (>1MB by default). Steps 5-7 upload the data: first as 'fingerprint_latest' (overwriting previous), then as a timestamped snapshot (for history), and finally key metrics as individual attributes. Error handling is shown with dashed lines; any API failure raises TellusUploadError."

### 2.5 Diagram 4: Error Handling Decision Tree (Optional)

**Type:** Flowchart (top-down)

**Purpose:** Guide users from error symptoms to diagnostic steps to solutions.

**Placement:** Insert in `/docs/guides/tellus_troubleshooting.md` after line 16 ("## Quick Diagnostics")

**Title:** "Troubleshooting Decision Tree"

**Specification:**

```mermaid
flowchart TD
    Start([Error Occurred]) --> Check1

    Check1{What error type?}

    Check1 -->|TellusConnectionError| Connect
    Check1 -->|TellusAuthenticationError| Auth
    Check1 -->|TellusTimeoutError| Timeout
    Check1 -->|TellusValidationError| Validate
    Check1 -->|TellusUploadError| Upload
    Check1 -->|Other| Other

    Connect[Connection Error] --> ConnectCheck1{Server running?}
    ConnectCheck1 -->|No| ConnectFix1[Start Tellus server<br/>See: Starting Tellus]
    ConnectCheck1 -->|Yes| ConnectCheck2{URL correct?}
    ConnectCheck2 -->|No| ConnectFix2[Fix server_url in config<br/>See: Configuration Guide]
    ConnectCheck2 -->|Yes| ConnectFix3[Check firewall/network<br/>See: Network Issues]

    Auth[Authentication Error] --> AuthCheck1{API key set?}
    AuthCheck1 -->|No| AuthFix1[Set TELLUS_API_KEY<br/>export TELLUS_API_KEY=...]
    AuthCheck1 -->|Yes| AuthCheck2{Key valid?}
    AuthCheck2 -->|No| AuthFix2[Generate new key<br/>Contact administrator]
    AuthCheck2 -->|Yes| AuthFix3[Check server auth config<br/>May not require auth]

    Timeout[Timeout Error] --> TimeoutCheck1{Network slow?}
    TimeoutCheck1 -->|Yes| TimeoutFix1[Increase timeout<br/>config: connection.timeout]
    TimeoutCheck1 -->|No| TimeoutCheck2{Large fingerprint?}
    TimeoutCheck2 -->|Yes| TimeoutFix2[Enable compression<br/>config: upload.compress]
    TimeoutCheck2 -->|No| TimeoutFix3[Check server load<br/>Monitor server resources]

    Validate[Validation Error] --> ValidateFix1[Check error details<br/>Fix fingerprint structure<br/>See: API Reference]

    Upload[Upload Error] --> UploadFix1[Enable debug logging<br/>log_level: DEBUG<br/>Check detailed output]

    Other[Other Error] --> OtherFix1[Enable debug logging<br/>Check server logs<br/>Open GitHub issue]

    ConnectFix1 --> EndFix[Problem Solved?]
    ConnectFix2 --> EndFix
    ConnectFix3 --> EndFix
    AuthFix1 --> EndFix
    AuthFix2 --> EndFix
    AuthFix3 --> EndFix
    TimeoutFix1 --> EndFix
    TimeoutFix2 --> EndFix
    TimeoutFix3 --> EndFix
    ValidateFix1 --> EndFix
    UploadFix1 --> EndFix
    OtherFix1 --> EndFix

    EndFix{Resolved?}
    EndFix -->|Yes| Success([Success!])
    EndFix -->|No| Escalate[Contact support<br/>Provide debug logs]

    style Check1 fill:#fff3cd
    style Connect fill:#f8d7da
    style Auth fill:#f8d7da
    style Timeout fill:#fff3cd
    style Validate fill:#fff3cd
    style Upload fill:#fff3cd
    style Other fill:#f8d7da
    style Success fill:#d4edda
    style Escalate fill:#cfe2ff
```

**Text Description:**
> "This decision tree helps diagnose common Tellus integration errors. Start with the error type (exception class), then follow the diagnostic questions to reach a solution. Each solution links to detailed documentation. If the issue persists after trying the recommended fix, enable debug logging and check server logs before escalating to support."

### 2.6 Diagram Embedding Format

**Mermaid Code Block Syntax** (Jupyter Book compatible):

```markdown
## Section Title

Text describing what this diagram shows and why it's useful.

\`\`\`{mermaid}
flowchart TD
    A[Start] --> B[Process]
    B --> C[End]
\`\`\`

**Figure Caption:** Brief description of the diagram's purpose (1 sentence).
```

**Alternative (if MyST mermaid not available):**

```markdown
\`\`\`mermaid
flowchart TD
    A[Start] --> B[Process]
    B --> C[End]
\`\`\`
```

**Fallback for GitHub:** All diagrams must render correctly in:
- Jupyter Book HTML
- GitHub markdown preview
- MkDocs (if user migrates)
- Sphinx HTML

---

## 3. Style Guide

### 3.1 Mermaid.js Standards

**Diagram Metadata:**

Every diagram file should include:
```markdown
<!--
Diagram: [Descriptive Name]
Type: [Sequence | Flowchart | Class | State]
Purpose: [One sentence explaining what this shows]
Audience: [Beginners | Intermediate | Advanced]
Last Updated: YYYY-MM-DD
-->
```

**Node Naming:**
- Use CamelCase for classes: `TellusClient`
- Use snake_case for functions: `upload_fingerprint`
- Use Title Case for processes: "Validate Configuration"
- Keep labels under 25 characters
- Use line breaks `<br/>` for long labels

**Arrow Labels:**
- Active voice: "Sends request" not "Request is sent"
- Present tense: "Returns data" not "Returned data"
- Concise: "Retry" not "Retry the request operation"

**Color Usage:**
- Use fill colors sparingly (key nodes only)
- Ensure 4.5:1 contrast ratio (WCAG AA)
- Never use color as sole indicator (also use shape/icon)
- Test with color blindness simulators

**Comments:**
```mermaid
%% This is a comment explaining complex logic
flowchart TD
    A[Node] --> B[Node]
    %% The next step handles retries
    B --> C[Retry Logic]
```

### 3.2 Markdown Formatting Standards

**Heading Hierarchy:**
- H1 (`#`): Page title only (one per file)
- H2 (`##`): Major sections
- H3 (`###`): Subsections
- H4 (`####`): Rare; only for deeply nested content
- Never skip levels (no H1 → H3)

**Code Block Language Tags:**

Always specify language for syntax highlighting:
```markdown
\`\`\`python
# Python code
\`\`\`

\`\`\`yaml
# YAML config
\`\`\`

\`\`\`bash
# Shell commands
\`\`\`

\`\`\`json
{
  "json": "data"
}
\`\`\`
```

**Code Block Headers:**

For context, add a title line:
```markdown
**config/config.yaml**
\`\`\`yaml
tellus:
  enabled: true
\`\`\`
```

**Inline Code:**
- Functions: `` `upload_fingerprint_to_tellus()` ``
- Variables: `` `expid` ``
- File paths: `` `config/config.yaml` ``
- URLs: `` `http://localhost:1968` ``
- Values: `` `True` ``, `` `"incremental"` ``

**Lists:**
- Use `-` for unordered lists (not `*` or `+`)
- Use `1.` for ordered lists (auto-numbering)
- Indent nested lists with 2 spaces
- Leave blank line before/after list

**Links:**
- Internal: `[Link Text](relative/path.md)`
- External: `[Link Text](https://example.com)`
- Section: `[Link Text](#section-anchor)`
- Always include link text (no bare URLs)

**Emphasis:**
- Bold (`**text**`): For UI elements, emphasis
- Italic (`*text*`): For introducing terms
- Code (`` `text` ``): For technical terms, values
- Don't mix: Not `` ***text*** ``

### 3.3 Example Code Standards

**Comment Conventions:**

```python
# High-level: Explains the "why"
# Example: "Connect to Tellus for fingerprint tracking"

# Mid-level: Explains the "what"
# Example: "Load configuration from YAML file"

# Low-level: Explains tricky code only
# Example: "gzip requires bytes, not str"
```

**Comment Density:**
- Tutorial code: 1 comment per 2-3 lines
- Example code: 1 comment per 5-7 lines
- API reference code: Minimal (docstrings suffice)

**"Requires Server" Marker:**

**Format:**
```python
# ⚠️  REQUIRES RUNNING TELLUS SERVER
# Start Tellus server before running this example:
#   docker-compose up -d tellus
# Verify: curl http://localhost:1968/api/v0a3/health

from workflow.scripts.tellus_client import TellusClient
...
```

**Alternative (more subtle):**
```python
#!/usr/bin/env python3
"""
Upload fingerprint to Tellus.

Prerequisites:
- Tellus server running at http://localhost:1968
- Environment variable TELLUS_API_KEY set (if auth enabled)
"""
```

**Expected Output:**

When showing expected output, use this format:

```markdown
**Expected output:**
\`\`\`
Upload complete!
  Simulation ID: PI_2284_r1
  Status: uploaded
  Size: 524288 bytes
  Compressed: True
  Metrics uploaded: 7
\`\`\`
```

Never fabricate output. If untested, state:
```markdown
**Expected output** (example; actual output may vary):
```

**Full vs. Minimal Examples:**

**Full Example** (for tutorials):
- Complete imports
- Error handling
- Comments explaining each step
- Output verification
- 20-40 lines

**Minimal Example** (for API reference):
- Core imports only
- No error handling (assumes success)
- Minimal comments
- Focus on method usage
- 5-10 lines

Example:

**Full (Tutorial):**
```python
#!/usr/bin/env python3
"""Complete example of fingerprint upload."""

import sys
import yaml
from pathlib import Path

# Import Tellus client components
from workflow.scripts.tellus_client import (
    load_tellus_config,
    create_client_from_config,
    upload_fingerprint_to_tellus,
    TellusUploadError
)

def main():
    # Load workflow configuration
    config_path = Path('config/config.yaml')
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Extract Tellus configuration
    tellus_config = load_tellus_config(config)

    # Create API client
    api = create_client_from_config(tellus_config)

    # Load fingerprint data
    expid = sys.argv[1]
    fp_path = Path(f'fingerprints/{expid}/fingerprint.yaml')

    with open(fp_path) as f:
        fingerprint = yaml.safe_load(f)

    # Upload with error handling
    try:
        result = upload_fingerprint_to_tellus(
            client=api,
            expid=expid,
            fingerprint_data=fingerprint,
            compress=True
        )

        print(f"Upload successful!")
        print(f"  Status: {result['status']}")
        print(f"  Compressed: {result['compressed']}")

    except TellusUploadError as e:
        print(f"Upload failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
```

**Minimal (API Reference):**
```python
from workflow.scripts.tellus_client import (
    create_client_from_config,
    upload_fingerprint_to_tellus
)

api = create_client_from_config(tellus_config)
result = upload_fingerprint_to_tellus(api, expid, fingerprint_data)
print(f"Status: {result['status']}")
```

### 3.4 Beginner-Friendly Writing

**Tone Guidelines:**

✅ **DO:**
- Use "you" and "we": "Let's create a client"
- Be encouraging: "Great! You've successfully..."
- Acknowledge difficulty: "This step can be tricky..."
- Provide context: "This matters because..."
- Use concrete examples: "For example, PI_2284_r1"

❌ **DON'T:**
- Use passive voice: "The client is created" → "You create the client"
- Assume knowledge: "Simply run the command" (not simple if new)
- Be condescending: "Obviously..." "Just..." "Everyone knows..."
- Use vague terms: "Some configuration" → "These 3 settings"

**Jargon Handling:**

First use (define inline):
```markdown
The **experiment ID (expid)** uniquely identifies your simulation run.
```

Subsequent uses:
```markdown
Pass the expid to the upload function.
```

**Terms to Define:**
- API, REST, HTTP, JSON, YAML
- Client, server, endpoint, request, response
- Metadata, fingerprint, attribute, simulation
- Serialization, compression, validation

**Terms to Avoid:**
- DTOs (use "data structures")
- Marshalling (use "converting to JSON")
- Idempotent (use "safe to run multiple times")
- Orchestration (use "coordination")

**Assumption Levels:**

**Assume reader knows:**
- How to use a terminal
- Basic Python syntax (imports, functions, variables)
- How to edit text files
- How to read documentation

**Don't assume reader knows:**
- What Tellus is
- REST API concepts
- HTTP status codes
- Configuration precedence
- Error handling strategies

**Explaining Complex Concepts:**

Use the "What, Why, How" structure:

```markdown
### Configuration Precedence

**What it is:** The order in which configuration sources are checked when loading settings.

**Why it matters:** You might set a server URL in your config file, but want to temporarily override it without editing the file. Precedence lets you do this with environment variables.

**How it works:** Environment variables are checked first, then config file sections, then legacy keys, then defaults. Whichever is found first wins.

**Example:** ...
```

---

## 4. Integration Requirements

### 4.1 Navigation Structure

**Current TOC Location (docs/_toc.yml):**

```yaml
- file: guides/tellus_integration
- file: guides/tellus_usage
- file: guides/tellus_troubleshooting
- file: api/tellus_client
```

**Proposed TOC with Tutorial:**

```yaml
- file: guides/quick_start
  title: Quick Start Guide
  sections:
    - file: guides/tellus_quickstart    # NEW: Add here
      title: Tellus Quick Start (5 min)

- file: guides/tellus_integration
  title: Tellus Integration

- file: guides/tellus_usage
  title: Tellus Usage Guide

- file: guides/tellus_troubleshooting
  title: Troubleshooting

- file: api/tellus_client
  title: API Reference
```

**Alternative (if separate Tutorials section preferred):**

```yaml
- caption: Tutorials
  chapters:
    - file: guides/quick_start
      title: Workflow Quick Start
    - file: guides/tellus_quickstart    # NEW
      title: Tellus Quick Start

- caption: Integration Guides
  chapters:
    - file: guides/tellus_integration
      title: Tellus Integration
    - file: guides/tellus_usage
      title: Usage Guide
```

**Decision Point:** Agent 0 to decide placement based on overall documentation structure.

### 4.2 Cross-Linking Strategy

**Bidirectional Links Required:**

1. **From Quick Start Tutorial:**
   - → Configuration Guide (`tellus_usage.md`) for advanced config
   - → Integration Guide (`tellus_integration.md`) for architecture details
   - → Troubleshooting (`tellus_troubleshooting.md`) for errors
   - → API Reference (`tellus_client.md`) for method details

2. **To Quick Start Tutorial:**
   - From main workflow Quick Start (`quick_start.md`) → Add "Tellus Integration" section linking to tutorial
   - From Integration Guide (`tellus_integration.md`) → Add "Quick Start" callout box at top
   - From main index (`index.md`) → Add to "Getting Started" path

**Link Format Standards:**

```markdown
<!-- Good: Descriptive link text -->
For configuration options, see the [Configuration Guide](tellus_usage.md).

<!-- Bad: Generic link text -->
Click [here](tellus_usage.md) for configuration options.

<!-- Good: Section links -->
For timeout settings, see [Connection Configuration](tellus_usage.md#connection-settings).

<!-- Good: Callout with link -->
\`\`\`{tip}
New to Tellus? Start with the [5-minute Quick Start Tutorial](tellus_quickstart.md)!
\`\`\`
```

**Navigation Aids:**

Add to each guide:

```markdown
---

**Related Documentation:**
- **Quick Start:** [Tellus Quick Start Tutorial](tellus_quickstart.md) (5 min)
- **Configuration:** [Usage Guide](tellus_usage.md) - Advanced settings
- **Troubleshooting:** [Troubleshooting Guide](tellus_troubleshooting.md) - Error solutions
- **API Details:** [API Reference](../api/tellus_client.md) - Complete method docs

---
```

### 4.3 "Next Steps" Progression

**Learning Path Flow:**

```
Entry Point
    │
    ├─► Main Quick Start (guides/quick_start.md)
    │   └─► Deploy workflow, run discovery
    │       └─► Tellus Quick Start Tutorial (NEW)
    │           └─► Upload first fingerprint
    │               └─► Configuration Guide (tellus_usage.md)
    │                   └─► Advanced configuration
    │                       └─► Integration Guide (tellus_integration.md)
    │                           └─► Architecture & design
    │                               └─► API Reference (tellus_client.md)
    │                                   └─► Complete method reference
    │
    └─► Troubleshooting (tellus_troubleshooting.md)
        └─► Available at any step when issues occur
```

**Explicit "Next Steps" Sections:**

At end of each guide:

**Quick Start Tutorial:**
```markdown
## Next Steps

Now that you've uploaded your first fingerprint, explore:

1. **[Configuration Guide](tellus_usage.md)** - Environment variables, compression, error handling
2. **[Integration Guide](tellus_integration.md)** - How Tellus integrates with the workflow
3. **[Troubleshooting](tellus_troubleshooting.md)** - Common issues and solutions

**For advanced users:**
- [API Reference](../api/tellus_client.md) - Complete method documentation
```

### 4.4 Validation Criteria

**Link Validation:**

Run before merging:
```bash
# Check for broken internal links
sphinx-build -b linkcheck docs/ docs/_build/linkcheck

# Expected: 0 broken links
```

**Diagram Rendering:**

Test in all environments:
1. Jupyter Book HTML build: `jupyter-book build docs/`
2. GitHub markdown preview: View raw .md files on GitHub
3. Local markdown viewer: VS Code, Typora, etc.

**Success Criteria:**
- All diagrams render with correct colors
- No syntax errors in Mermaid code
- Diagrams are readable at standard zoom (100%)
- Text doesn't overlap in any diagram

**Mobile Responsiveness:**

Test tutorial on mobile:
- Text is readable without horizontal scroll
- Code blocks wrap appropriately
- Diagrams scale down without losing legibility

**Accessibility Audit:**

```bash
# Install pa11y (accessibility checker)
npm install -g pa11y

# Check built HTML
pa11y http://localhost:8000/docs/guides/tellus_quickstart.html

# Expected: 0 errors, minimal warnings
```

### 4.5 Documentation Metadata

Add to all new/modified files:

```markdown
---
title: Tellus Quick Start Tutorial
description: Learn to upload your first fingerprint to Tellus in 10 minutes
keywords: tellus, tutorial, quick start, fingerprint, upload
author: Documentation Team
date: 2025-10-07
last_updated: 2025-10-07
status: draft  # Change to 'published' after review
---
```

---

## 5. Success Metrics

### 5.1 Tutorial Success Criteria

**Quantitative Metrics:**

1. **Completion Time**
   - Target: 90% of beginners complete in < 15 minutes
   - Measurement: User testing with 5 Python developers (no Tellus experience)
   - Success: Average time 10-12 minutes

2. **Error Rate**
   - Target: < 10% encounter issues not addressed in tutorial
   - Measurement: Track issues opened with "tutorial" tag
   - Success: < 2 issues per month after publication

3. **Comprehension Check**
   - Target: 90% can explain what `upload_fingerprint_to_tellus()` does
   - Measurement: Post-tutorial survey (optional)
   - Success: 9/10 users can explain upload process

**Qualitative Metrics:**

1. **User Feedback**
   - Target: "Very helpful" rating from beginners
   - Measurement: Survey after tutorial, GitHub reactions
   - Success: Positive sentiment in 80% of feedback

2. **Support Reduction**
   - Target: Fewer "how do I start?" questions
   - Measurement: GitHub issues with "question" label
   - Success: 30% reduction in beginner questions

### 5.2 Diagram Success Criteria

**Clarity Metrics:**

1. **Comprehension**
   - Target: Users understand flow without reading text
   - Measurement: Show diagram, ask user to explain
   - Success: 80% can trace flow correctly

2. **Usefulness**
   - Target: Users refer to diagrams when debugging
   - Measurement: Track "diagram" mentions in issues
   - Success: Diagrams referenced in troubleshooting

**Technical Metrics:**

1. **Rendering**
   - Target: Diagrams render in all supported environments
   - Measurement: Build in Jupyter Book, check GitHub, test MkDocs
   - Success: 100% render correctly

2. **Accessibility**
   - Target: WCAG AA compliance
   - Measurement: Color contrast checker, screen reader test
   - Success: No accessibility violations

### 5.3 Integration Success Criteria

**Navigation Metrics:**

1. **Link Coverage**
   - Target: Zero broken links
   - Measurement: `sphinx-build -b linkcheck`
   - Success: 0 broken internal links

2. **Discoverability**
   - Target: Tutorial appears in search results
   - Measurement: Site search for "getting started tellus"
   - Success: Tutorial in top 3 results

**Consistency Metrics:**

1. **Style Compliance**
   - Target: 100% adherence to style guide
   - Measurement: Manual review checklist (Section 7)
   - Success: All checklist items pass

2. **Cross-Reference Accuracy**
   - Target: All referenced sections exist
   - Measurement: Click every link in tutorial
   - Success: All links resolve to correct sections

---

## 6. Agent Task Breakdown

### 6.1 Agent 1 - Tutorial Writer

**Primary Deliverable:** `/docs/guides/tellus_quickstart.md`

**Responsibilities:**

1. **Write Tutorial Content** (Sections 1-6, per Section 1.2)
   - Introduction and prerequisites
   - Starting Tellus section
   - First upload walkthrough (5 steps)
   - Understanding output section
   - Next steps with links

2. **Code Examples**
   - Create all code examples in tutorial
   - Add "requires server" disclaimers
   - Test Python syntax (even if can't run)
   - Include expected output examples

3. **Integration Links**
   - Add cross-links to existing guides
   - Update main Quick Start guide with Tellus section
   - Add callout in Integration Guide pointing to tutorial

4. **Validation**
   - Verify all internal links resolve
   - Check code syntax highlighting
   - Ensure admonitions render correctly

**Estimated Effort:** 4-6 hours

**Dependencies:**
- Access to existing documentation files
- Tellus client implementation code (for accurate examples)
- Style guide (Section 3)

**Deliverables Checklist:**
- [ ] Tutorial file created at correct path
- [ ] All 6 sections complete (per 1.2)
- [ ] 3-5 code examples included
- [ ] 2-3 admonitions used appropriately
- [ ] Links to 4 related guides included
- [ ] "Requires server" markers on examples
- [ ] File metadata header added
- [ ] Self-review against Section 1 requirements

### 6.2 Agent 2 - Diagram Specialist

**Primary Deliverables:** 4 Mermaid.js diagrams embedded in existing docs

**Responsibilities:**

1. **Diagram 1 - Sequence Diagram** (Section 2.2)
   - File: Embed in `/docs/guides/tellus_integration.md`
   - Show upload sequence with retry and error paths
   - 4 participants, 3 scenarios (happy/retry/error)

2. **Diagram 2 - Configuration Flowchart** (Section 2.3)
   - File: Embed in `/docs/guides/tellus_usage.md`
   - Show 5-level precedence resolution
   - Use color coding per style guide

3. **Diagram 3 - Upload Process Flowchart** (Section 2.4)
   - File: Embed in `/docs/api/tellus_client.md`
   - Show 7-step process with compression logic
   - Include error handling paths

4. **Diagram 4 - Troubleshooting Tree (Optional)** (Section 2.5)
   - File: Embed in `/docs/guides/tellus_troubleshooting.md`
   - Show error → diagnostic → solution flow
   - Cover 5 error types

**For Each Diagram:**
- Write text description (2-3 sentences)
- Add color legend if using colors
- Test rendering in Jupyter Book and GitHub
- Verify accessibility (contrast ratios)

**Estimated Effort:** 5-7 hours

**Dependencies:**
- Existing documentation files to embed in
- Style guide (Section 2.1 for standards)
- Mermaid.js knowledge

**Deliverables Checklist:**
- [ ] Diagram 1 complete and embedded
- [ ] Diagram 2 complete and embedded
- [ ] Diagram 3 complete and embedded
- [ ] Diagram 4 complete and embedded (or document skip reason)
- [ ] All diagrams have text descriptions
- [ ] Color palettes follow style guide
- [ ] All diagrams tested in 2+ environments
- [ ] Accessibility check passed (contrast)
- [ ] Diagram metadata comments added

### 6.3 Agent 3 - Integration Specialist

**Primary Deliverable:** Updated navigation and cross-linking

**Responsibilities:**

1. **TOC Updates**
   - Modify `/docs/_toc.yml` to include tutorial
   - Decide placement (under Quick Start or separate Tutorials section)
   - Ensure logical flow in navigation

2. **Cross-Linking**
   - Add "Related Documentation" footer to 4 Tellus guides
   - Update main index.md with tutorial link in learning path
   - Add callout boxes pointing to tutorial in Integration Guide

3. **Link Validation**
   - Run `sphinx-build -b linkcheck`
   - Fix any broken links found
   - Test all new links manually

4. **Navigation Aids**
   - Add "Next Steps" section to tutorial (if missing)
   - Ensure breadcrumbs work correctly
   - Test site search includes new tutorial

**Estimated Effort:** 2-3 hours

**Dependencies:**
- Agent 1 completes tutorial (to know final links)
- Agent 2 completes diagrams (to verify no broken references)
- Access to Jupyter Book build system

**Deliverables Checklist:**
- [ ] `_toc.yml` updated with tutorial entry
- [ ] Main index.md links to tutorial in learning path
- [ ] 4 guides have "Related Documentation" footers
- [ ] Link check passes (0 broken links)
- [ ] All new links tested manually
- [ ] Callout box added to Integration Guide
- [ ] "Next Steps" section complete in tutorial
- [ ] Site search test confirms tutorial findable

---

## 7. Review Checklist

Agent 0 will verify these items in final review:

### 7.1 Tutorial Review

**Content Quality:**
- [ ] Learning objectives clearly stated (Section 1.1)
- [ ] All 6 required sections present (Section 1.2)
- [ ] Completion time achievable in 10-15 minutes
- [ ] Prerequisites clearly listed with verification commands
- [ ] No assumptions about Tellus knowledge

**Code Quality:**
- [ ] All Python code is syntactically correct
- [ ] Imports match actual module structure
- [ ] "Requires server" disclaimers on all examples
- [ ] Expected output shown (marked as example if untested)
- [ ] Error handling included in full examples

**Style Compliance:**
- [ ] Tone is beginner-friendly (Section 3.4)
- [ ] Jargon defined on first use
- [ ] Admonitions used appropriately (2-3 per section)
- [ ] Code blocks have language tags
- [ ] Links use descriptive text (not "click here")

**Navigation:**
- [ ] Links to 4 related guides included
- [ ] "Next Steps" section with progression
- [ ] File metadata header present

### 7.2 Diagram Review

**Diagram 1 (Sequence):**
- [ ] Shows happy path, retry path, error path
- [ ] 4 participants clearly labeled
- [ ] Retry logic shows exponential backoff
- [ ] Text description provided
- [ ] Renders correctly in Jupyter Book and GitHub

**Diagram 2 (Configuration):**
- [ ] Shows all 5 precedence levels
- [ ] Color coding matches style guide (Section 2.1)
- [ ] Legacy config includes warning node
- [ ] Color legend provided
- [ ] Decision flow is unambiguous

**Diagram 3 (Upload Process):**
- [ ] All 7 steps present and numbered
- [ ] Compression logic shown with decision node
- [ ] Error paths indicated (dashed lines)
- [ ] Fits within complexity limits (15-20 nodes)
- [ ] Left-to-right flow readable

**Diagram 4 (Troubleshooting, if included):**
- [ ] Covers 5 error types
- [ ] Each path leads to specific solution
- [ ] Solutions link to documentation sections
- [ ] Escalation path included
- [ ] Not overwhelming (max 3 branches per decision)

**All Diagrams:**
- [ ] Contrast ratios meet WCAG AA (4.5:1)
- [ ] Node labels under 25 characters
- [ ] Arrows have clear direction
- [ ] No overlapping text
- [ ] Mermaid syntax is valid

### 7.3 Integration Review

**Navigation Structure:**
- [ ] Tutorial appears in TOC at correct location
- [ ] TOC hierarchy is logical
- [ ] No duplicate entries
- [ ] Tutorial title descriptive (includes "Quick Start")

**Cross-Linking:**
- [ ] Tutorial links to 4 related guides
- [ ] Main Quick Start links to tutorial
- [ ] Integration Guide callout added
- [ ] Main index learning path updated
- [ ] All links use relative paths

**Link Validation:**
- [ ] `sphinx-build -b linkcheck` passes (0 errors)
- [ ] All links manually tested
- [ ] Section anchors resolve correctly
- [ ] External links (if any) are accessible

**Consistency:**
- [ ] All Tellus guides have "Related Documentation" footer
- [ ] Footer links match across guides
- [ ] "Next Steps" sections follow progression
- [ ] Breadcrumbs work correctly

### 7.4 Quality Assurance

**Build Test:**
- [ ] `jupyter-book build docs/` succeeds with no errors
- [ ] HTML output renders tutorial correctly
- [ ] All diagrams visible in HTML
- [ ] Code blocks have syntax highlighting
- [ ] Admonitions render with correct styling

**Accessibility:**
- [ ] Color contrast meets WCAG AA
- [ ] All images have alt-text (diagrams via description)
- [ ] Heading hierarchy is correct (no skips)
- [ ] Links have descriptive text
- [ ] Page is navigable by keyboard

**Mobile Responsiveness:**
- [ ] Text readable without horizontal scroll
- [ ] Code blocks wrap or scroll appropriately
- [ ] Diagrams scale down legibly
- [ ] Navigation menu works on mobile

**Content Accuracy:**
- [ ] Method signatures match implementation
- [ ] Configuration keys are correct
- [ ] Error types match actual exceptions
- [ ] File paths are accurate
- [ ] No outdated information

### 7.5 User Acceptance

**Beginner Test** (Optional but Recommended):
- [ ] Recruit 1-2 Python developers (no Tellus experience)
- [ ] Have them follow tutorial without assistance
- [ ] Measure completion time (target: < 15 min)
- [ ] Collect feedback on clarity
- [ ] Identify confusing sections

**Expert Review:**
- [ ] Tellus developer reviews for technical accuracy
- [ ] Documentation specialist reviews for clarity
- [ ] Accessibility specialist reviews for compliance

---

## 8. Open Questions for Resolution

### 8.1 Tutorial Placement

**Question:** Should the Tellus Quick Start be:
- A. Nested under main Quick Start guide (subsection)
- B. Separate top-level guide in "Tutorials" section
- C. Under "Integration Guides" with special marker

**Recommendation:** Option A (nested), because it's part of the getting-started flow.

**Decision:** _Agent 0 to decide_

### 8.2 Diagram 4 Inclusion

**Question:** Is the troubleshooting decision tree (Diagram 4) necessary?

**Arguments For:**
- Helps users self-diagnose issues
- Reduces support load
- Complements written troubleshooting guide

**Arguments Against:**
- Troubleshooting guide is already comprehensive
- Adds significant agent workload
- May become outdated as errors change

**Recommendation:** Include if time permits; mark as optional.

**Decision:** _Agent 0 to decide_

### 8.3 Code Testing Strategy

**Question:** How to handle untested code examples?

**Option A:** Mark all examples as "untested" and recommend user testing
**Option B:** Set up mock Tellus server for testing examples
**Option C:** Document examples carefully but acknowledge limitation

**Recommendation:** Option C (document limitation), because:
- Setting up mock server is out of scope
- Being honest about testing builds trust
- Examples are based on implementation, so likely correct

**Decision:** _Agent 0 to decide_

### 8.4 Version Compatibility

**Question:** Should tutorial mention version compatibility?

**Consideration:** Tellus client is new and evolving. Should we:
- State minimum version requirements?
- Add "last tested with version X" note?
- Omit version info to avoid maintenance burden?

**Recommendation:** Add version info to tutorial metadata, but not in body text.

```markdown
---
tested_with:
  tellus_client: "1.0.0"
  tellus_server: "0.3.0"
  python: "3.9+"
---
```

**Decision:** _Agent 0 to decide_

---

## 9. Timeline and Milestones

### Phase 1: Setup (Day 1)

**Agent 0:**
- Review and approve this requirements document
- Resolve open questions (Section 8)
- Assign agents to tasks
- Set up shared workspace (Git branch)

**Milestone:** Requirements approved, agents ready to start

### Phase 2: Creation (Days 2-3)

**Agent 1 (Tutorial):**
- Day 2 AM: Draft Sections 1-3 (intro, prereqs, setup)
- Day 2 PM: Draft Sections 4-6 (first upload, next steps)
- Day 3 AM: Add code examples and admonitions
- Day 3 PM: Self-review and submit

**Agent 2 (Diagrams):**
- Day 2 AM: Create Diagrams 1-2 (sequence, config)
- Day 2 PM: Create Diagrams 3-4 (upload, troubleshooting)
- Day 3 AM: Test rendering in all environments
- Day 3 PM: Accessibility check and submit

**Agent 3 (Integration):**
- Day 2: Monitor Agent 1 progress for link targets
- Day 3 AM: Update TOC and add cross-links
- Day 3 PM: Run link check and submit

**Milestone:** All deliverables submitted for review

### Phase 3: Review (Day 4)

**Agent 0:**
- AM: Review all deliverables against checklist (Section 7)
- PM: Request revisions if needed

**All Agents:**
- Address review feedback
- Resubmit revised deliverables

**Milestone:** All items pass review checklist

### Phase 4: Integration Testing (Day 5)

**Agent 0:**
- Build complete documentation site
- Test navigation and links
- Run accessibility audit
- Optional: User acceptance test with beginner

**Milestone:** Documentation builds cleanly, all tests pass

### Phase 5: Publication (Day 5)

**Agent 0:**
- Merge changes to main branch
- Trigger documentation rebuild
- Verify live site
- Announce new documentation

**Milestone:** Enhanced documentation live and available

---

## 10. Appendix

### A. File Paths Reference

**New Files:**
- `/docs/guides/tellus_quickstart.md` (Agent 1)

**Modified Files:**
- `/docs/guides/tellus_integration.md` (Agent 2 - add Diagram 1)
- `/docs/guides/tellus_usage.md` (Agent 2 - add Diagram 2)
- `/docs/api/tellus_client.md` (Agent 2 - add Diagram 3)
- `/docs/guides/tellus_troubleshooting.md` (Agent 2 - add Diagram 4)
- `/docs/guides/quick_start.md` (Agent 3 - add Tellus section)
- `/docs/index.md` (Agent 3 - add tutorial to learning path)
- `/docs/_toc.yml` (Agent 3 - add tutorial to TOC)

**Supporting Files:**
- This document: `/docs/design/DOCUMENTATION_REQUIREMENTS.md` (reference)

### B. Existing Documentation Inventory

**Tellus-Related Guides (4 files):**
1. `/docs/guides/tellus_integration.md` (362 lines) - Architecture and configuration
2. `/docs/guides/tellus_usage.md` (599 lines) - Step-by-step usage examples
3. `/docs/guides/tellus_troubleshooting.md` (801 lines) - Comprehensive troubleshooting
4. `/docs/api/tellus_client.md` (607 lines) - API reference

**Other Relevant Guides:**
- `/docs/guides/quick_start.md` (323 lines) - Main workflow quick start
- `/docs/index.md` (356 lines) - Documentation home

**Total Existing Tellus Docs:** ~2,369 lines

### C. Style Guide Quick Reference

**Markdown:**
- Headings: H1 for title, H2 for sections, H3 for subsections
- Lists: Use `-` for unordered, `1.` for ordered
- Code: Always specify language tag
- Links: Descriptive text, relative paths

**Mermaid:**
- Max 15-20 nodes per diagram
- Use standard shapes (rectangle, diamond, rounded)
- Label arrows for key decisions
- Color coding: blue (env), green (config), orange (warning), red (error)

**Writing:**
- Tone: Friendly, encouraging, beginner-focused
- Voice: Second person ("you"), active voice
- Jargon: Define on first use
- Examples: Mark "requires server" clearly

**Code:**
- Comment density: 1 per 2-3 lines (tutorial), 1 per 5-7 (examples)
- Full examples: Include imports, error handling, output
- Minimal examples: Core usage only, no error handling

### D. Success Metrics Summary

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Tutorial completion time | < 15 min | User testing (n=5) |
| Tutorial error rate | < 10% | GitHub issues tagged "tutorial" |
| Diagram comprehension | 80% can trace flow | Show diagram, ask to explain |
| Broken links | 0 | `sphinx-build -b linkcheck` |
| Accessibility violations | 0 | pa11y audit |
| User satisfaction | 80% positive | Post-tutorial survey |
| Support question reduction | 30% fewer | Compare issues before/after |

### E. Resources and References

**Mermaid.js Documentation:**
- Official docs: https://mermaid.js.org/
- Flowchart syntax: https://mermaid.js.org/syntax/flowchart.html
- Sequence diagram syntax: https://mermaid.js.org/syntax/sequenceDiagram.html
- Live editor: https://mermaid.live/

**Jupyter Book Documentation:**
- MyST Markdown: https://jupyterbook.org/en/stable/content/myst.html
- Admonitions: https://jupyterbook.org/en/stable/content/components.html#admonitions
- Mermaid support: https://jupyterbook.org/en/stable/content/components.html#diagrams

**Accessibility:**
- WCAG AA: https://www.w3.org/WAI/WCAG2AA-Conformance
- Contrast checker: https://webaim.org/resources/contrastchecker/
- Color blindness simulator: https://www.color-blindness.com/coblis-color-blindness-simulator/

**Writing Style Guides:**
- Google developer docs style: https://developers.google.com/style
- Microsoft Writing Style Guide: https://docs.microsoft.com/en-us/style-guide/
- Write the Docs guide: https://www.writethedocs.org/guide/

---

## Document Control

**Version:** 1.0
**Status:** Requirements Specification - Awaiting Approval
**Author:** Agent 0 - Documentation Coordinator
**Date:** 2025-10-07
**Last Updated:** 2025-10-07

**Approval:**
- [ ] Agent 0 (Coordinator) - _Signature pending_
- [ ] Technical Reviewer - _Optional_
- [ ] Accessibility Reviewer - _Optional_

**Change History:**
| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-07 | Agent 0 | Initial requirements document |

**Next Review:** After Phase 3 (Review), update with actual outcomes

---

## Summary

This requirements document provides a complete specification for enhancing the Tellus API client documentation with:

1. **Beginner-friendly tutorial** targeting 10-15 minute completion time
2. **Four architecture diagrams** using Mermaid.js with accessibility standards
3. **Integrated navigation** with bidirectional cross-linking

All requirements are prescriptive and measurable. Agents 1-3 have clear deliverables, dependencies, and success criteria. Agent 0 has a comprehensive review checklist to verify quality.

The documentation will serve beginners while providing visual aids for all skill levels, reducing support burden and improving user experience.

**Key Constraints Acknowledged:**
- No live Tellus server for testing (examples marked appropriately)
- Existing documentation is comprehensive (tutorial fills gap, doesn't duplicate)
- Beginner focus (no assumptions about Tellus knowledge)

**Ready for Agent Assignment:** Yes, pending Agent 0 approval and open question resolution.
