# Ullr 2.0: Sovereign Deep Search & OSINT Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Transform the Ullr Pack into a high-opsec, API-less research and OSINT engine that operates without external logging or rate-limiting dependencies.

**Architecture:** A modular pipeline where the **OpSec Layer** (Proxy/UA rotation) feeds into the **Search Layer** (DDGS/Scrapers), which then feeds the **Extraction Layer** (Trafilatura) for noise-free intelligence gathering. OSINT capabilities are implemented as native Python modules.

**Tech Stack:** `duckduckgo-search`, `trafilatura`, `playwright`, `dnspython`, `beautifulsoup4`, `lxml`, `socksio`.

---

### Task 1: Dependency & Infrastructure Setup

**Files:**
- Modify: `pyproject.toml`
- Create: `yggdrasil_mcp/packs/ullr/opsec.py`
- Create: `yggdrasil_mcp/packs/ullr/__init__.py`

**Step 1: Update dependencies**
Add `duckduckgo-search`, `trafilatura`, `dnspython`, and `beautifulsoup4`.

**Step 2: Implement OpSec Layer**
Create `opsec.py` with `UserAgentRotator` and `ProxyManager` (supporting SOCKS5/Tor).

---

### Task 2: Sovereign Search Engine

**Files:**
- Create: `yggdrasil_mcp/packs/ullr/engine.py`
- Test: `yggdrasil_mcp/tests/test_ullr_engine.py`

**Step 1: Implement DDGS Wrapper**
Create a `SovereignSearch` class that uses `duckduckgo-search` with the OpSec layer injected.

**Step 2: Implement Content Extractor**
Integrate `trafilatura` to convert search result URLs into clean Markdown text.

---

### Task 3: Native OSINT Modules

**Files:**
- Create: `yggdrasil_mcp/packs/ullr/osint.py`
- Test: `yggdrasil_mcp/tests/test_ullr_osint.py`

**Step 1: Identity Discovery**
Implement `Sherlock`-style username checks across a prioritized list of 50+ platforms.

**Step 2: Infrastructure Recon**
Implement DNS dorking and subdomain enumeration using `dnspython`.

---

### Task 4: MCP Tool Integration

**Files:**
- Modify: `yggdrasil_mcp/packs/ullr/tools.py`
- Modify: `yggdrasil_mcp/main.py`

**Step 1: Refactor Tools**
Remove Tavily logic. Replace with:
- `ullr.deep_search`: Iterative search + extraction.
- `ullr.osint_user`: Cross-platform username lookup.
- `ullr.recon_domain`: Infrastructure mapping.

---

### Task 5: Verification & Hardening

**Step 1: End-to-End Validation**
Run research loops to verify no leaks and high recall.
