# Loki 2.0: Comprehensive Security & OSINT Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Expand the Loki Pack into a professional-grade security suite featuring static code analysis, network reconnaissance, and automated threat modeling.

**Architecture:** A set of specialized adapters that wrap industry-standard tools (Semgrep, Bandit) or implement native logic (Scapy, Socket) to provide deep security insights within the Yggdrasil ecosystem.

**Tech Stack:** `semgrep`, `bandit`, `scapy`, `python-dotenv`, `pyyaml`.

---

### Task 1: Dependency & Infra Setup

**Files:**
- Modify: `pyproject.toml`
- Create: `yggdrasil_mcp/packs/loki/constants.py`

**Step 1: Update dependencies**
Add `semgrep`, `bandit`, `scapy`.

**Step 2: Define Security Baselines**
Create `constants.py` with default ignore patterns and severity levels.

---

### Task 2: Static Analysis (SAST)

**Files:**
- Create: `yggdrasil_mcp/packs/loki/sast.py`
- Test: `yggdrasil_mcp/tests/test_loki_sast.py`

**Step 1: Implement Bandit Wrapper**
Create `BanditScanner` class to find common Python security issues.

**Step 2: Implement Semgrep Wrapper**
Create `SemgrepScanner` class for pattern-based bug hunting.

---

### Task 3: Network & Secret Scanning

**Files:**
- Create: `yggdrasil_mcp/packs/loki/network.py`
- Create: `yggdrasil_mcp/packs/loki/secrets.py`
- Test: `yggdrasil_mcp/tests/test_loki_scanners.py`

**Step 1: Port Scanner**
Implement a stealthy TCP SYN scanner using `scapy` (root) or `socket` (user).

**Step 2: Secret Hunter**
Implement a filesystem scanner that looks for high-entropy strings and known patterns (GCP, OpenAI, AWS).

---

### Task 4: Intelligent Threat Modeling

**Files:**
- Create: `yggdrasil_mcp/packs/loki/intelligence.py`

**Step 1: Threat Model Tool**
Implement `loki.threat_model` which summarizes the codebase structure and uses the local LLM to generate STRIDE/PASTA reports.

---

### Task 5: MCP Integration

**Files:**
- Modify: `yggdrasil_mcp/packs/loki/tools.py`

**Step 1: Refactor Tools**
Expose:
- `loki.audit_code`: Full SAST suite.
- `loki.scan_network`: Target IP/Subnet recon.
- `loki.hunt_secrets`: Local secret detection.
- `loki.generate_threat_model`: LLM-driven report.
