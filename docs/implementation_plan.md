# Yggdrasil MCP Suite - Implementation Plan

**Version:** 1.0.0
**Status:** DRAFT
**Date:** 2026-02-24
**Architecture Pattern:** Modular Monolith (One Server, Many Packs)
**Official Repository:** [https://github.com/wjohns989/yggdrasil](https://github.com/wjohns989/yggdrasil)

## 1. Executive Summary
Yggdrasil is a unified MCP server acting as an "Everything Server" for AI agents. It orchestrates specialized "Capability Packs" (Muninn, Kvasir, Ullr, Loki, Mimir, Interop) under a single process, enforcing strict domain isolation, policy governance, and resource management. It leverages local AI capabilities (Ollama, LM Studio) to provide "set-and-forget" intelligence.

**Key Design Decisions:**
- **Architecture:** Single MCP Server (`yggdrasil`) hosting multiple Namespaced Modules (`packs`).
- **Isolation:** Strict logic/storage separation via `Domain` and `Scope` concepts.
- **Interop:** "Interop Relay" module (IRP/1 protocol) to bridge Claude, Codex, and Gemini CLIs.
- **Local-First:** Direct integration with Ollama (embeddings) and LM Studio (inference).
- **Security:** "Loki" security pack + centralized Policy Engine with Redaction and "No-Tools" enforcement.
- **Environment:** Isolated Virtual Environment (`.venv`) for consistent deployment and packaging.

---

## 2. Architecture & Tech Stack

### 2.1 Technology Choices
- **Language:** Python 3.12+ (Type-safe, Pydantic v2).
- **Environment:** Isolated Virtual Environment (`.venv`) packaged for distribution.
- **MCP Framework:** `mcp` (Official Python SDK) or `fastmcp`.
- **Storage:**
  - **Relational/Audit:** SQLite (WAL mode).
  - **Vector:** Qdrant (Local mode) or ChromaDB (via `chromadb` library).
  - **Graph:** NetworkX (in-memory) or simple adjacency list in SQLite.
- **Events:** In-process Pub/Sub (synchronous for safety, async for background tasks).
- **Local AI:**
  - **Embeddings:** `fastembed` (default) or `ollama` client.
  - **Inference:** `openai` client (pointing to LM Studio/Ollama).

### 2.2 Directory Structure
```text
yggdrasil_mcp/
├── pyproject.toml              # Dependencies: mcp, pydantic, fastembed, httpx, sqlite-utils
├── README.md
├── yggdrasil_mcp/              # Main Package
│   ├── __init__.py
│   ├── main.py                 # Entry point (MCP Server)
│   ├── core/                   # Core Infrastructure
│   │   ├── config.py           # Typed config (Env + File)
│   │   ├── bus.py              # Event Bus
│   │   ├── context.py          # Request Context (User, Scope)
│   │   └── rpc.py              # MCP Tool Wrapper/Registry
│   ├── policy/                 # Governance
│   │   ├── engine.py           # Domain/Scope enforcement
│   │   ├── redaction.py        # PII/Secret scrubbing
│   │   └── approval.py         # Human-in-the-loop logic
│   ├── storage/                # Unified Storage Layer
│   │   ├── sql.py              # SQLite wrapper
│   │   ├── vector.py           # Vector Store abstraction
│   │   └── audit.py            # Audit Logger
│   ├── providers/              # External Services
│   │   ├── health.py           # Health checks (Ollama/LM Studio)
│   │   ├── llm.py              # Unified LLM Client
│   │   └── embed.py            # Unified Embedding Client
│   └── packs/                  # Capability Packs
│       ├── __init__.py         # Pack Loader
│       ├── muninn/             # Coding Memory
│       ├── kvasir/             # Narrative Memory
│       ├── ullr/               # Research (Lawful)
│       ├── loki/               # Security & OSINT
│       ├── mimir/              # Routing & Orchestration
│       └── interop/            # IRP/1 Relay
└── tests/                      # Pytest Suite
```

---

## 3. Implementation Phases

### Phase 1: Core Foundation & Policy Engine
**Goal:** A running MCP server that does "nothing" but strictly enforces rules and reports status.
1.  **Scaffold:** [COMPLETED] Setup `.venv`, `pyproject.toml`, git repo, and basic directory structure.
2.  **Config & Policy:** [COMPLETED] Implement `yggdrasil_mcp.core.config` and `yggdrasil_mcp.policy.engine`. Define `Domain` (muninn, kvasir, etc.) and `Scope` (global, project).
3.  **MCP Server Stub:** [COMPLETED] Implement `yggdrasil_mcp.main` using MCP SDK. Expose `ygg.status` tool.
4.  **Audit Log:** [COMPLETED] Implement `yggdrasil_mcp.storage.audit` to log every tool call (even if empty).
5.  **Verification:** [COMPLETED] Test policy enforcement (e.g., preventing Cross-Domain access without a Bridge token).

### Phase 2: Storage & Local AI Plumbing
**Goal:** The system can "remember" and "think" using local resources.
1.  **Unified Vector Store:** [COMPLETED] Implement `yggdrasil_mcp.storage.vector` supporting `fastembed` and `ollama` (via ChromaDB isolation).
2.  **LLM Client:** [COMPLETED] Implement `yggdrasil_mcp.providers.llm` connecting to LM Studio/Ollama with auto-fallback.
3.  **Health Checks:** [COMPLETED] Implement `yggdrasil_mcp.providers.health` to probe local ports.
4.  **Verification:** [COMPLETED] Test embedding generation and domain-isolated vector search.

### Phase 3: Muninn (Memory) & Mimir (Routing)
**Goal:** Port Muninn's core memory features and add intelligent routing.
1.  **Muninn Pack:** [COMPLETED] Implement `muninn.add_memory`, `muninn.search_memory`, `muninn.hunt_memory`. Use `yggdrasil_mcp.storage` layers.
2.  **Mimir Pack:** [COMPLETED] Implement `mimir.route` (plan) and `mimir.dispatch` (execute).
3.  **Events:** [COMPLETED] Wire up `memory_added` events.
4.  **Verification:** [COMPLETED] E2E test: Add memory -> Search memory -> Verify retrieval (Enforced via @ygg_tool policy check).

### Phase 4: Interop Relay (IRP/1)
**Goal:** Connect CLI ecosystems (Claude, Codex, Gemini).
1.  **Protocol:** Define IRP/1 Pydantic models in `yggdrasil_mcp.packs.interop.models`.
2.  **Adapters:** Implement `adapters/claude.py`, `adapters/codex.py`, `adapters/gemini.py` (Headless CLI wrapping).
3.  **Relay Tool:** Implement `interop.relay` tool with Policy checks (Redaction, Hop Limit).
4.  **Verification:** Mock CLI outputs and verify IRP/1 envelope parsing and safety checks.

### Phase 5: Advanced Packs (Ullr, Loki, Kvasir)
**Goal:** Domain-specific capabilities.
1.  **Kvasir:** [COMPLETED] Narrative memory tools (`kvasir.add_lore`, `kvasir.search_lore`) isolated from Muninn.
2.  **Ullr:** [COMPLETED - SOVEREIGN V2] High-OpSec Deep Search & OSINT engine. No external APIs (Tavily removed). Supports unauthenticated DDG scraping, Trafilatura content extraction, and native Identity/Infrastructure reconnaissance.
3.  **Loki:** [COMPLETED - PROFESSIONAL SUITE] Comprehensive security suite. Features SAST auditing (Bandit/Semgrep), stealthy network recon, filesystem secret hunting, and LLM-driven threat modeling (STRIDE/PASTA).

---

## 4. Gap Analysis & Optimization

### 4.1 Identified Gaps
1.  **Resource Contention:** Running Yggdrasil + Ollama + LM Studio simultaneously on a consumer machine may cause OOM or high latency.
    *   **Mitigation:** Implement a "Budget Manager" in `yggdrasil_mcp.core` to serialize expensive operations or degrade to smaller models if load is high.
2.  **Port Conflicts:** Default ports (8000, 3000, etc.) are common.
    *   **Mitigation:** Use configurable ports with smart defaults (e.g., Yggdrasil Dashboard on 42069).
3.  **Auth Bootstrapping:** How does the first "admin" authenticate?
    *   **Mitigation:** Generate a setup token on first run, printed to stdout (like Jupyter).

### 4.2 Optimizations (ROI)
1.  **Shared Embedding Model:** Instead of each pack loading its own embedding model (RAM heavy), `yggdrasil_mcp.providers.embed` will hold a singleton instance of `fastembed` (or client to Ollama). **Impact:** Reduces RAM usage by ~2-4GB.
2.  **Pre-computed Indexing:** Use SQLite FTS5 for keyword search alongside Vector search. **Impact:** Faster/cheaper "hybrid search" without external dependencies (Elasticsearch).
3.  **Lazy Loading:** Do not import heavy libraries (like `scikit-learn` or `pytorch` via adapters) until the specific Pack is activated. **Impact:** Fast startup time (<1s).

---

## 5. Security Strategy (Loki-Mode Alignment)

- **Principle:** "Safe by Construction".
- **Redaction:** All I/O passes through `yggdrasil_mcp.policy.redaction`.
- **Isolation:** `muninn` tools CANNOT see `kvasir` data. Enforced by `yggdrasil_mcp.storage` predicates.
- **Audit:** Every single operation (success or fail) is written to `yggdrasil_audit.db`.
- **Verification:** "Loki" pack includes self-test tools (`loki.self_audit`) to verify the server's own security posture.

---

## 6. Next Steps
1.  **Approve Design:** Confirm this plan aligns with your vision.
2.  **Repository Setup:** All work linked to [https://github.com/wjohns989/yggdrasil](https://github.com/wjohns989/yggdrasil).
3.  **Begin Phase 1:** Implementation of Core and Policy.