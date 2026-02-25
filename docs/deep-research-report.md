# Yggdrasil MCP Suite Plan for a Modular, Interoperable “Everything Server”

## Executive summary

You can implement **Yggdrasil** as a single, top-level MCP server that exposes a **curated, modular tool surface** (memory, routing, research, local-model services, dashboards) while internally composing multiple “capability packs” that can communicate safely and remain **scoped** (e.g., coding memory never mixes with narrative/worldbuilding memory unless explicitly bridged).

The most practical foundation is to **evolve Muninn into a suite** rather than building a completely separate enclave: Muninn already has a hardened MCP wrapper with protocol negotiation, **task-backed tool calls**, strict tool schemas, and a clear isolation concept (`namespace`, `project`, `scope`)—all signals you need for modular composition and “set it up and forget it” workflows (observed directly from `wjohns989/Muninn` via GitHub connector; public web access to this repo is not available from my web tool, so I cite it by file paths and quoted excerpts below).

For local model integration, two especially important “pluggable endpoints” exist today:

- **Ollama provides a first-class embeddings endpoint** (`POST /api/embed`) that returns vectors designed for semantic search and RAG. citeturn1search0turn1search7  
- **LM Studio exposes OpenAI-compatible endpoints** (`/v1/chat/completions`, `/v1/embeddings`, `/v1/models`, `/v1/responses`, etc.), enabling “drop in” compatibility for clients that already speak the OpenAI API. citeturn1search1turn1search2turn1search6  

## Evidence and design anchors from Muninn

All bullets below are grounded in direct repository inspection via the GitHub connector for `wjohns989/Muninn`:

- **MCP wrapper supports task-backed tool calls** and can auto-deflect to background dispatch for long operations (`tools/call` supports a `task` request object; `tasks/result` implements blocking/polling semantics). This matches MCP’s formal tasks utility model, which is designed for long-running server work. citeturn1search5  
- Muninn’s tool schemas explicitly encode **isolation concepts**:
  - `scope: "project" | "global"` for hard separation across repos,
  - `namespace` support for additional boundaries (e.g., multiple memory domains),
  - and a “hunt” style proactive retrieval tool that already accepts `namespaces` in its schema (good precedent for multi-domain Yggdrasil packs).  
- Muninn already includes **operator model profiles** (`low_latency`, `balanced`, `high_reasoning`) and runtime model profile mutation tools (`get_model_profiles`, `set_model_profiles`), which Yggdrasil can reuse as the basis for “router policies” and autopilot mode preferences.

I cite Muninn behavior by file path where necessary (e.g., `mcp_wrapper.py`, `muninn/mcp/definitions.py`, `muninn/mcp/handlers.py`, `docs/ARCHITECTURE.md`, `pyproject.toml`). The web tool in this environment fails to fetch these pages (cache-miss), so I can’t attach web citations for them; however, this repo inspection is still the primary code source per your instruction.

## Yggdrasil architecture and modularization strategy

### Core principle: “One server registered, many scoped modules inside”

MCP already anticipates tool-name conflicts and “server proxies,” and recommends strategies like prefixing tool names with server identifiers. citeturn1search5  
Yggdrasil should adopt a **namespaced tool naming convention** from day one to keep tools composable and safe:

- `ygg.*` — suite-level management tools (profiles, status, audit, routing)
- `muninn.*` — coding memory and code-context tools
- `kvasir.*` — narrative/worldbuilding/roleplay memory tools
- `mimir.*` — routing/orchestration and multi-model consultation tools
- `ullr.*` — research tools with provenance/citation packs
- `loki.*` — osint and hacking tools

This gives you “hierarchy” without actually nesting MCP servers: a **single MCP server** exposes tool namespaces corresponding to internal modules.

### Proposed high-level component diagram (mermaid)

```mermaid
flowchart TB
  subgraph Clients["MCP Clients"]
    CC[Claude Code]
    GX[Gemini CLI]
    CX[Codex / OpenAI-compatible clients]
    LS[LM Studio consumers]
  end

  subgraph Ygg["Yggdrasil MCP Server (one registration)"]
    REG["Tool registry + profiles (tool visibility)"]
    ROUTE["mimir.route + mimir.dispatch (task-backed)"]
    POLICY["Policy gate: scoping + least privilege + redaction + budgets"]
    BUS["Internal event bus (pub/sub)"]
    AUDIT["Audit + provenance ledger"]
    UI["Dashboard (control center)"]
    MODELS["Local model providers: Ollama, LM Studio, fastembed"]
    STORE["Unified store: (vectors + graph + metadata) with domain namespaces"]
  end

  subgraph Packs["Capability Packs (modules)"]
    MU["Muninn pack (coding memory)"]
    KV["Kvasir pack (narrative memory)"]
    UL["Ullr pack (lawful research + citations)"]
    LK["Loki pack (defensive security)"]
    IR["Interop / multi-model consult pack"]
  end

  CC -->|tools/call| REG
  GX -->|tools/call| REG
  CX -->|tools/call| REG
  LS -->|OpenAI-compatible HTTP| MODELS

  REG --> ROUTE --> POLICY
  POLICY --> MU
  POLICY --> KV
  POLICY --> UL
  POLICY --> LK
  POLICY --> IR

  MU <--> STORE
  KV <--> STORE
  UL <--> STORE

  POLICY --> AUDIT
  ROUTE <--> BUS
  UI --> REG
  UI --> POLICY
  UI --> AUDIT
```

### Module communication: “explicit contracts + event bus, not shared globals”

To “continually add features capable of communicating with one another,” implement:

1. **Typed module contracts** (request/response schemas) for any cross-module call.  
2. An internal **event bus** for low-latency signals:
   - “memory_added(domain=muninn|kvasir, id=…)”
   - “profile_changed(…)”
   - “research_completed(run_id=…)”
   - “budget_threshold_crossed(provider=…, …)”

This avoids accidental coupling across domains and enables new modules to subscribe to events safely.

### Scoping so coding ≠ narrative (and how to still bridge intentionally)

Use a 3-layer boundary model:

- **Domain namespace**: `domain = "muninn" | "kvasir" | "ullr" | "loki" | "shared"`  
- **Project scope**: `scope = "project" | "global"` (Muninn already has this concept)  
- **User profile**: global user preferences, but not domain content

Rules:

- Default: `muninn.*` tools only read/write `domain=muninn` + `project=current_repo` unless explicitly overridden.  
- Kvasir defaults to `domain=kvasir` + optional “world_id” grouping rather than git repo.  
- A *single* explicit bridge tool is allowed:
  - `ygg.bridge.preview(source_domain, target_domain, query, k)`
  - `ygg.bridge.commit(...)` (requires explicit user approval)

This enforces separation without preventing intentional “cross-pollination.”

## Local resources: Ollama, LM Studio, and embedding/model plumbing

### Ollama integration

Ollama explicitly supports embedding generation and documents `/api/embed` for batch embeddings; vectors are L2-normalized and intended for retrieval pipelines. citeturn1search0turn1search7  
Yggdrasil should implement an `EmbeddingProvider` interface supporting:

- `ollama://embeddinggemma` (or other recommended models) citeturn1search0  
- `fastembed://<model>` if using FastEmbed (Muninn already depends on fastembed per repo’s dependency list)  
- `lmstudio://<model_id>` via OpenAI-compatible `POST /v1/embeddings` citeturn1search1turn1search2  

### LM Studio integration

LM Studio documents a local server exposing OpenAI-compatible endpoints including:

- `GET /v1/models`
- `POST /v1/chat/completions`
- `POST /v1/responses`
- `POST /v1/embeddings` citeturn1search1turn1search2  

This makes it ideal as:

- a **local generation backend** for Kvasir narrative synthesis,
- a **local reranking backend** (if you want LLM rerank),
- and a **consumer integration point** for tools that already speak the OpenAI API.

OpenAI’s cookbook also documents using LM Studio as a local Chat Completions endpoint with the OpenAI Python SDK by swapping `base_url`. citeturn1search6  

### Open-source model sourcing via Hugging Face

Even if the suite is “set up and forget it,” local-first often needs predictable caching/offline behavior:

- Hugging Face documents cache mechanics (symlinks/snapshots) and limitations on Windows, plus tools for inspection and deletion. citeturn2search8  
- Embedding models like `BAAI/bge-m3` are distributed on Hugging Face and describe common sentence-transformer usage patterns. citeturn2search4  

Yggdrasil should include:

- a “model registry” page (dashboard) showing:
  - what’s installed (Ollama models, LM Studio models, HF cached models),
  - what’s configured as default per domain,
  - and which models are approved for which tools.

## “Ullr” research and “Loki”

## Ullr: Enhanced Research Capabilities

The Ullr module will be designed to support extensive open knowledge research, including deep web and dark web sources. Key features include:

Multi-Source Access: Integrates with a variety of data sources such as academic journals, documentation sites, datasets, and specialized web platforms.
Customizable Allowlists: Allows users to specify their own source domains or datasets for controlled access.
Data Isolation: Ensures retrieved information is treated strictly as data to prevent unintended exposures.
Provenance Tracking: Maintains detailed records of all information sources for accountability and verification.

## Loki: Comprehensive Security Suite

The Loki module offers a full range of security tools, including both offensive and defensive capabilities:

Security Analysis Tools:

Code Review: Utilizes advanced static analysis tools (e.g., Bandit, Semgrep) to identify vulnerabilities.
Dependency Scanning: Integrates with tools like Snyk or Dependently for vulnerability detection.
Configuration Hardening: Provides best practices and scripts for enhancing system security.
Network Security:

Reconnaissance Tools: Includes utilities like Nmap, Shodan API integrations for network discovery.
Vulnerability Scanning: Utilizes tools such as Nessus or OpenVAS for thorough network audits.
Credential Dumping: Employs tools to extract credentials from compromised systems.

**Offensive Security Capabilities**:

Penetration Testing: Integrates frameworks like Metasploit for ethical hacking simulations.
Red Team/Blue Team Exercises: Facilitates controlled security assessments and incident responses.
Defensive Mechanisms:

Firewall Management: Generates custom firewall rules to protect network assets.
Security Audits: Conducts comprehensive reviews using tools like OpenVAS or Burp Suite.
Threat Intelligence Aggregation: Combines data from various sources for informed security decisio

Core capabilities
Reconnaissance:
loki.nmap(target='192.168.1.0/24', flags=['-A','-T4']).
OSINT Toolkit:
Shodan, Shodan API,
ReconNG (loki.recon_ng).
Vulnerability Scanning:
Nessus API integration.
Credential Dumping:
loki.breach reads local stores.
Defensive Toolkit:
firewall rule generator.
Secure Code Review:
OWASP Top 10 checklists,
automated static analysis (bandit, semgrep),
review workflow (diff → annotation → merge).
Dependency Management:
loki.deps.scan pulls CVE data from OSVDB.
Auto-fix via safety pins (pip install --upgrade --no-deps).
Configuration Hardening:
Firewall rule generator,
system audit checklist (SELinux, AppArmor).
Threat Modeling:
STRIDE & PASTA templates.
Deployment
Dashboard on port 8000.

## Dashboard and “set it up then forget it” operation model

### Dashboard requirements

Muninn already has a browser control center concept (repo) and task semantics in MCP. Yggdrasil’s dashboard should add:

- **Profiles**: “coding,” “writing,” “research,” “security-review,” “autopilot,” “manual”
- **Module toggles**: enable/disable packs; per-pack risk tier
- **Memory domains**: browsing + diffing + exporting per domain
- **Runs/tasks**: a task queue view (progress, cancellations, logs)
- **Budgets**:
  - time budgets (per operation type),
  - token/compute budgets (per provider),
  - storage budgets (per domain)
- **Local model health**:
  - Ollama reachable? embedding models installed? citeturn1search7  
  - LM Studio server reachable? models listed via `/v1/models`? citeturn1search1  
- **Governance**:
  - allowlists/denylists,
  - redaction policies,
  - “bridge approval” UI for cross-domain memory blending.

### Autopilot mode design

Autopilot should be **policy-driven** and default to “safe by construction”:

- If a request touches only read-only tools → allow.
- If a request writes memory → allow if within the correct domain and scope.
- If a request crosses domains or has high-risk operations → require explicit approval.
- If a request requires external access → require explicit approval + allowlist check.

MCP’s tool guidance recommends logging tool usage for monitoring and debugging, and treating tool annotations as untrusted unless the server is trusted. citeturn1search5turn10search3  

## Full handoff plan for a coding agent

This is a concrete, modularized plan a coding agent can begin implementing. It is staged to keep the project continuously shippable.

### Handoff deliverables

The coding agent should produce:

- A Yggdrasil monorepo layout (or evolve Muninn into a suite) with:
  - a plugin/module loader,
  - a unified policy engine,
  - a unified audit/event store,
  - and a dashboard shell.
- A minimal “vertical slice” that proves:
  - domain scoping works,
  - tasks work,
  - local model providers work,
  - and modules can communicate via events.

### Proposed repo / package layout

```text
yggdrasil/
  ygg/
    __init__.py
    config/
      schema.py                # typed config + defaults
      load.py                  # layered config: env, file, dashboard
    mcp/
      server.py                # MCP server implementation (stdio + optional HTTP)
      tool_registry.py         # namespaced tool registration, profiles, allowlists
      task_runtime.py          # async task runner + persistence
    policy/
      engine.py                # rule engine & risk tiers
      redaction.py             # secret scrubbing + PII policies
      scopes.py                # domain/project/world scoping rules
    audit/
      store.py                 # sqlite tables + JSONL export
      schema.py                # audit event schema
    bus/
      events.py                # event types
      pubsub.py                # in-process bus (later: message queue)
    providers/
      embeddings.py            # Ollama / LM Studio / fastembed adapters
      llm.py                   # OpenAI-compatible client wrapper
      health.py                # probes for local servers
    packs/
      muninn_pack/             # wrap existing Muninn memory APIs as muninn.*
      kvasir_pack/             # narrative memory: kvasir.*
      mimir_pack/              # routing/orchestration: mimir.*
      ullr_pack/               # lawful research: ullr.*
      loki_pack/               # defensive security only: loki.*
  dashboard/
    backend.py                 # REST endpoints (or reuse FastAPI server)
    ui/                        # SPA or server-rendered UI
  migrations/
  tests/
  pyproject.toml
  README.md
```

### Core interfaces the coding agent must implement

#### Pack interface

```python
class Pack:
    name: str  # "muninn", "kvasir", ...
    version: str
    risk_tier: int  # 0..4

    def tools(self) -> list[ToolDef]:
        ...

    def on_event(self, event: Event) -> None:
        ...
```

#### Namespaced tool definition

```python
@dataclass
class ToolDef:
    name: str                # "muninn.search_memory" etc
    description: str
    input_schema: dict
    handler: Callable[..., ToolResult]
    annotations: dict        # readOnlyHint, destructiveHint, idempotentHint, openWorldHint
    task_support: Literal["none","optional","required"]
```

This aligns with MCP tool schema best practices and annotations. citeturn1search5  

#### Provider abstraction for local models

```python
class EmbeddingProvider:
    def embed(self, texts: list[str], model: str) -> list[list[float]]: ...
```

- `OllamaEmbeddingProvider` calls `POST /api/embed` citeturn1search7  
- `LMStudioEmbeddingProvider` calls `POST /v1/embeddings` with `base_url=http://localhost:1234/v1` citeturn1search1turn1search2  

### Phased milestone plan

#### Phase exploration and research (for the coding agent)

- Formalize “domain + scope” sitemap:
  - coding memory domain = `muninn` and default `scope=project`
  - narrative memory domain = `kvasir` and default `world_id`
- Formalize “tool profiles”:
  - building on Muninn’s existing “model profiles” concept (repo), extend to “tool exposure profiles”
- Confirm local model health endpoints:
  - Ollama `/api/embed` for embeddings citeturn1search7  
  - LM Studio `/v1/models` and `/v1/chat/completions` citeturn1search1  

#### Phase foundation (vertical slice)

Deliver:

- `ygg.mcp.server` that implements:
  - `tools/list` returning a small set:
    - `mimir.route`
    - `mimir.dispatch` (task-backed)
    - `ygg.status`
- `ygg.policy.engine` with:
  - domain boundary enforcement
  - cross-domain bridge requiring explicit approval token
- `providers.health` checks
- `audit.store` writing minimal audit events

#### Phase memory modules

- Muninn pack:
  - re-expose existing Muninn tools as namespaced tools (thin wrapper):
    - `muninn.add_memory`
    - `muninn.search_memory`
    - `muninn.hunt_memory`
- Kvasir pack:
  - define new memory types and storage metadata:
    - `kvasir.add_lore`
    - `kvasir.search_lore`
    - `kvasir.character_sheet`
    - `kvasir.timeline`
  - use the same underlying store but strict `domain=kvasir`

#### Phase routing (Mimir pack)

- `mimir.route` returns a deterministic plan:
  - which tools will be called
  - which budgets apply
  - whether approval is required
- `mimir.dispatch` executes the plan using tasks:
  - calls `muninn.*` and/or `kvasir.*`
  - optionally calls `ullr.*` (lawful research)
  - returns final response + provenance

#### Phase research (Ullr pack, lawful)

- Implement:
  - `ullr.search_public_web` (allowlisted)
  - `ullr.build_citation_pack` (sources + excerpts + hashes)
- Strictly isolate retrieved text from the instruction channel (prompt-injection mitigation). citeturn10search3turn1search5  

#### Phase local model plumbing

- Embeddings:
  - allow choosing Ollama embedding models (recommended models listed in Ollama docs) citeturn1search0  
  - allow LM Studio embeddings for local workflows citeturn1search1  
- Generation:
  - unify “OpenAI-compatible” client layer so LM Studio can be a backend citeturn1search1turn1search6  

### Tests and CI expectations

- Policy tests:
  - verify domain separation (muninn vs kvasir)
  - verify bridge requires approval token
- Task tests:
  - tasks created, completed, cancellable
- Provider tests:
  - mock Ollama `/api/embed` response shape citeturn1search7  
  - mock LM Studio `/v1/models` and `/v1/embeddings` shapes citeturn1search1  
- Security tests:
  - redaction and log sanitization
  - injection-hardening for retrieved web text (treat as data)

## Additional practical features to enrich Yggdrasil

These features reinforce the “set-and-forget” goal while preserving control:

- **Memory diff + rollback** per domain (audit-integrated)
- **Provenance-first citations** for any external knowledge (hash excerpts; store sources)
- **Budget manager** (time/token/storage) with automatic fallback to smaller/local models
- **“World state compiler”** for Kvasir:
  - turn lore + timeline + characters into a compact “scene context pack” for roleplay
- **Session handoff bundles** (Muninn already supports handoff; extend to narrative worlds)
- **Profile scheduler**:
  - “Work hours: coding profile”
  - “Evenings: writing profile”
- **Local-first offline mode**:
  - rely on cached models; Hugging Face caching behavior and limitations should be reflected in diagnostics UI citeturn2search8  

## Boundaries, assumptions, and what must be decided up front

### Assumptions you must concretize (so a coding agent can proceed)

- Whether Yggdrasil is:
  - an evolution of the Muninn repo, or
  - a new repo that vendors Muninn as a library
- Which dashboard stack:
  - extend Muninn’s existing dashboard approach, or
  - new SPA (React/Vue/Svelte) with REST API
- Which operations are allowed unattended:
  - memory read
  - memory write
  - cross-domain bridge
  - web retrieval
  - local model execution
- Which local runtime targets:
  - desktop only
  - headless server
  - multi-user

### Safety boundary

I can’t assist with designing features aimed at illegal acquisition (torrents) or unauthorized hacking. If you still want “maximal knowledge access,” do it through a **lawful connector framework**:

- explicit allowlists,
- user-controlled sources,
- transparent auditing,
- strict consent and retention controls,
- and safe defaults that require confirmation for high-risk steps. citeturn10search3turn1search5
