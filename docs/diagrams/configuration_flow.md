# Configuration Flow Diagram

This document provides visual diagrams for understanding the configuration system.

---

## Configuration Loading Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    Configuration Loading Pipeline               │
└─────────────────────────────────────────────────────────────────┘

    START
      │
      ▼
┌─────────────────┐
│ Read config.yaml│
│  (YAML parser)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Detect          │
│ Environment     │
│ (HPC vs local)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Apply           │
│ Environment     │
│ Defaults        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Merge with      │
│ Config File     │
│ (config wins)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Apply           │
│ Environment     │
│ Variable        │
│ Overrides       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Normalize       │
│ Legacy Keys     │
│ (with warnings) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Validate        │
│ Configuration   │
│ (3-tier check)  │
└────────┬────────┘
         │
         ▼
    ┌────┴────┐
    │ Valid?  │
    └────┬────┘
         │
    ┌────┴────────────┐
    │                 │
  YES               NO
    │                 │
    ▼                 ▼
┌─────────┐    ┌──────────────┐
│ Return  │    │ Raise        │
│ Config  │    │ Configuration│
│ + Warns │    │ Error        │
└─────────┘    └──────────────┘
    │                 │
    ▼                 ▼
  WORKFLOW          HALT
  CONTINUES         WORKFLOW
```

---

## Configuration Precedence Resolution

```
┌─────────────────────────────────────────────────────────────────┐
│              Resolving: Tellus Server URL                       │
└─────────────────────────────────────────────────────────────────┘

                    START
                      │
                      ▼
        ┌──────────────────────────┐
        │ Check TELLUS_SERVER_URL  │
        │ environment variable     │
        └────────────┬─────────────┘
                     │
            ┌────────┴────────┐
            │  Set?           │
            └────────┬────────┘
                     │
           ┌─────────┴─────────┐
          YES                 NO
           │                   │
           ▼                   ▼
    ┌─────────────┐   ┌──────────────────┐
    │ RETURN      │   │ Check            │
    │ (Priority 1)│   │ TELLUS_API_URL   │
    └─────────────┘   │ env var          │
                      └──────┬───────────┘
                             │
                     ┌───────┴───────┐
                     │  Set?         │
                     └───────┬───────┘
                             │
                   ┌─────────┴─────────┐
                  YES                 NO
                   │                   │
                   ▼                   ▼
            ┌─────────────┐   ┌─────────────────────┐
            │ RETURN      │   │ Check               │
            │ (Priority 2)│   │ config['tellus']    │
            └─────────────┘   │ ['server_url']      │
                              └──────┬──────────────┘
                                     │
                             ┌───────┴───────┐
                             │  Set?         │
                             └───────┬───────┘
                                     │
                           ┌─────────┴─────────┐
                          YES                 NO
                           │                   │
                           ▼                   ▼
                    ┌─────────────┐   ┌─────────────────┐
                    │ RETURN      │   │ Check           │
                    │ (Priority 3)│   │ config['tellus']│
                    └─────────────┘   │ ['api_url']     │
                                      └──────┬──────────┘
                                             │
                                     ┌───────┴───────┐
                                     │  Set?         │
                                     └───────┬───────┘
                                             │
                                   ┌─────────┴─────────┐
                                  YES                 NO
                                   │                   │
                                   ▼                   ▼
                            ┌─────────────┐   ┌─────────────────────┐
                            │ RETURN      │   │ Check               │
                            │ (Priority 4)│   │ config              │
                            └─────────────┘   │ ['tellus_api_url']  │
                                              └──────┬──────────────┘
                                                     │
                                             ┌───────┴───────┐
                                             │  Set?         │
                                             └───────┬───────┘
                                                     │
                                           ┌─────────┴─────────┐
                                          YES                 NO
                                           │                   │
                                           ▼                   ▼
                                    ┌─────────────┐   ┌──────────────────┐
                                    │ RETURN      │   │ RETURN DEFAULT   │
                                    │ (Priority 5)│   │ "http://localhost│
                                    └─────────────┘   │  :1968/api/v0a3" │
                                                      └──────────────────┘
```

---

## Validation Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                  Three-Tier Validation Process                  │
└─────────────────────────────────────────────────────────────────┘

    Configuration Dict
           │
           ▼
    ┌──────────────────┐
    │ TIER 1:          │
    │ Structural       │
    │ Validation       │
    └────────┬─────────┘
             │
             ├─► Check required fields exist
             ├─► Check experiments structure
             ├─► Check field types (dict vs list vs str)
             │
             ▼
        ┌────┴────┐
        │ Errors? │
        └────┬────┘
             │
       ┌─────┴─────┐
      YES         NO
       │           │
       ▼           ▼
    [Collect]   ┌──────────────────┐
    [Errors]    │ TIER 2:          │
       │        │ Type & Range     │
       │        │ Validation       │
       │        └────────┬─────────┘
       │                 │
       │                 ├─► Validate URLs (format)
       │                 ├─► Validate port ranges
       │                 ├─► Validate integer ranges
       │                 ├─► Validate enum values
       │                 │
       │                 ▼
       │            ┌────┴────┐
       │            │ Errors? │
       │            └────┬────┘
       │                 │
       │           ┌─────┴─────┐
       │          YES         NO
       │           │           │
       │           ▼           ▼
       │        [Collect]   ┌──────────────────┐
       │        [Errors]    │ TIER 3:          │
       │           │        │ Semantic &       │
       │           │        │ Business Rules   │
       │           │        └────────┬─────────┘
       │           │                 │
       │           │                 ├─► Check: tellus.enabled → needs URL
       │           │                 ├─► Check: remote_deployment == false
       │           │                 ├─► Check: paths exist (warning)
       │           │                 ├─► Check: mutual exclusivity
       │           │                 │
       │           │                 ▼
       │           │            ┌────┴────┐
       │           │            │ Errors? │
       │           │            └────┬────┘
       │           │                 │
       │           │           ┌─────┴─────┐
       │           │          YES         NO
       │           │           │           │
       │           ▼           ▼           ▼
       │        [Collect]   [Collect]   ┌──────────┐
       │        [Errors]    [Errors]    │ Success! │
       │           │           │        └────┬─────┘
       │           │           │             │
       └───────────┴───────────┘             │
                   │                         │
                   ▼                         ▼
            ┌──────────────┐         ┌──────────────┐
            │ Return       │         │ Return       │
            │ Errors +     │         │ Config +     │
            │ Warnings     │         │ Warnings     │
            └──────┬───────┘         └──────┬───────┘
                   │                         │
                   ▼                         ▼
            ┌──────────────┐         ┌──────────────┐
            │ Raise        │         │ Workflow     │
            │ Configuration│         │ Continues    │
            │ Error        │         └──────────────┘
            └──────────────┘
```

---

## Legacy Key Migration Flow

```
┌─────────────────────────────────────────────────────────────────┐
│               Legacy Configuration Migration                     │
└─────────────────────────────────────────────────────────────────┘

    Load Config
         │
         ▼
    ┌─────────────────┐
    │ Check for       │
    │ Legacy Keys     │
    └────────┬────────┘
             │
             ▼
    ┌────────────────────────────────┐
    │ Found: tellus_api_url?         │
    └────────┬───────────────────────┘
             │
       ┌─────┴─────┐
      YES         NO
       │           │
       ▼           ▼
    ┌─────────────────┐     ┌────────────────────┐
    │ Create          │     │ Check for          │
    │ config['tellus']│     │ tellus_enabled?    │
    │ if not exists   │     └────────┬───────────┘
    └────────┬────────┘              │
             │                  ┌─────┴─────┐
             ▼                 YES         NO
    ┌─────────────────┐        │           │
    │ Set             │        ▼           ▼
    │ ['tellus']      │     ┌──────────────────┐
    │ ['server_url']  │     │ Set ['tellus']   │
    │ = value         │     │ ['enabled']      │
    └────────┬────────┘     │ = value          │
             │              └────────┬─────────┘
             ▼                       │
    ┌─────────────────┐              │
    │ Add Warning:    │              ▼
    │ "tellus_api_url │     ┌─────────────────┐
    │  is deprecated" │     │ Add Warning:    │
    └────────┬────────┘     │ "tellus_enabled │
             │              │  is deprecated" │
             │              └────────┬────────┘
             │                       │
             └───────────┬───────────┘
                         │
                         ▼
                ┌────────────────┐
                │ Keep original  │
                │ keys in config │
                │ (for reference)│
                └────────┬───────┘
                         │
                         ▼
                ┌────────────────┐
                │ Return         │
                │ Normalized     │
                │ Config +       │
                │ Warnings       │
                └────────────────┘
```

---

## Environment Detection Flow

```
┌─────────────────────────────────────────────────────────────────┐
│               Environment Detection & Defaults                   │
└─────────────────────────────────────────────────────────────────┘

    START
      │
      ▼
┌───────────────────────┐
│ Check HPC Indicators  │
└──────────┬────────────┘
           │
    ┌──────┴──────┐
    │ Any True?   │
    └──────┬──────┘
           │
           ├─► SLURM_CLUSTER_NAME env var exists?
           ├─► PBS_ENVIRONMENT env var exists?
           ├─► /etc/cluster-release file exists?
           ├─► Hostname starts with "levante" or "mistral"?
           │
     ┌─────┴─────┐
    YES         NO
     │           │
     ▼           ▼
┌─────────┐  ┌──────────────────────┐
│ HPC     │  │ Check Local Dev      │
│ DETECTED│  │ Indicators           │
└────┬────┘  └──────────┬───────────┘
     │                  │
     ▼            ┌─────┴─────┐
┌─────────────┐   │ Any True? │
│ Apply HPC   │   └─────┬─────┘
│ Defaults:   │         │
│             │         ├─► DEVELOPMENT env var set?
│ verify_ssl  │         ├─► USER in ['developer', 'test']?
│   = true    │         │
│             │   ┌─────┴─────┐
│ auto_       │  YES         NO
│ discover    │   │           │
│   = false   │   ▼           ▼
│             │ ┌──────┐  ┌──────────┐
│ fail_on_    │ │LOCAL │  │ UNKNOWN  │
│ error       │ │DEV   │  │          │
│   = false   │ │      │  └────┬─────┘
│             │ └──┬───┘       │
│ log_level   │    │           │
│   = WARNING │    ▼           ▼
│             │ ┌─────────────────┐
│ timeout = 30│ │ Apply Local Dev │
│             │ │ Defaults:       │
│ retries = 5 │ │                 │
└─────────────┘ │ verify_ssl      │
     │          │   = false       │
     │          │                 │
     │          │ auto_discover   │
     │          │   = true        │
     │          │                 │
     │          │ fail_on_error   │
     │          │   = true        │
     │          │                 │
     │          │ log_level       │
     │          │   = DEBUG       │
     │          │                 │
     │          │ timeout = 10    │
     │          │                 │
     │          │ retries = 2     │
     │          └────────┬────────┘
     │                   │
     └───────────────────┴───────────────┐
                                         │
                                         ▼
                                  ┌──────────────┐
                                  │ Return       │
                                  │ Defaults     │
                                  │ Dict         │
                                  └──────────────┘
```

---

## Agent Integration Flow

```
┌─────────────────────────────────────────────────────────────────┐
│          How Agents Use Configuration                           │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐
│  ConfigLoader    │
│  (Foundation)    │
└────────┬─────────┘
         │
         │ load_and_validate(config_path)
         │
         ▼
┌─────────────────────────────────┐
│ Validated Config Dict + Warnings│
└────────┬────────────────────────┘
         │
         ├──────────────────────────┐
         │                          │
         ▼                          ▼
┌─────────────────┐        ┌─────────────────┐
│  Agent 1:       │        │  Agent 2:       │
│  API Client     │        │  Error Handler  │
└────────┬────────┘        └────────┬────────┘
         │                          │
         │                          │
         ▼                          ▼
┌─────────────────────────┐  ┌─────────────────────────┐
│ Extract Client Config:  │  │ Extract Error Config:   │
│                         │  │                         │
│ - server_url            │  │ - fail_on_error         │
│ - api_key (from env)    │  │ - log_level             │
│ - timeout               │  │ - retry_on_network_err  │
│ - verify_ssl            │  │ - fallback_to_local     │
│ - retry_attempts        │  │                         │
│ - retry_delay           │  └────────┬────────────────┘
│ - retry_backoff         │           │
└────────┬────────────────┘           │
         │                            │
         ▼                            ▼
┌─────────────────┐          ┌─────────────────┐
│ Create          │          │ Configure       │
│ TellusClient    │          │ Error Handler   │
│ with settings   │          │ with settings   │
└────────┬────────┘          └────────┬────────┘
         │                            │
         │                            │
         └──────────┬─────────────────┘
                    │
                    ▼
            ┌───────────────┐
            │  Workflow     │
            │  Execution    │
            └───────────────┘
```

---

## Configuration File Structure

```
config/
├── config.yaml                 # Active configuration
├── config.yaml.example         # Fully annotated template
├── config.yaml.local-dev       # Local development template
├── config.yaml.hpc-production  # HPC production template
└── config.yaml.backup          # User backup (if migrating)

Recommended Usage:
1. Choose template based on environment
2. Copy to config.yaml
3. Edit for your needs
4. Validate before running workflow
```

---

## Key Takeaways

### For Users

1. **Precedence**: Environment variables > config file > defaults
2. **Legacy Keys**: Old configs work but show warnings
3. **Templates**: Use provided templates for your environment
4. **Validation**: Config is validated before workflow runs

### For Developers (Agents 1 & 2)

1. **Access Config**: Use validated config dict from ConfigLoader
2. **Extract Subset**: Pull only needed parameters
3. **Respect Precedence**: Use `resolve_server_url()` and similar functions
4. **Handle Errors**: Use error handling config to determine behavior

### For Configuration Implementer (Foundation)

1. **Load Order**: Read file → Detect env → Apply defaults → Override with env vars → Normalize → Validate
2. **Three-Tier Validation**: Structural → Type/Range → Semantic/Business
3. **Legacy Support**: Auto-convert with warnings
4. **Return**: Config dict + warnings list
