# Muninn Logic Port: High-Performance Memory Suite Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Port the mature, high-performance memory logic from the original Muninn project into the Yggdrasil architecture. This includes advanced chunking, hybrid search (Vector + FTS5), and automated context maintenance.

**Architecture:** 
- **Storage:** Unified `MemoryRepository` using SQLite (FTS5) + ChromaDB.
- **Processing:** `SemanticChunker` with overlap and header preservation.
- **Retrieval:** `HybridRetriever` with RRF (Reciprocal Rank Fusion) for optimal precision.

**Tech Stack:** `chromadb`, `sqlite-utils`, `pydantic`, `fastembed`.

---

### Task 1: Advanced Storage Layer

**Files:**
- Modify: `yggdrasil_mcp/storage/sql.py`
- Modify: `yggdrasil_mcp/storage/vector.py`

**Step 1: Implement FTS5 Integration**
Add full-text search indexing to the `access_log` and create a dedicated `memories` table in SQLite with FTS5 enabled.

**Step 2: Refactor VectorStore**
Add support for "Collection Management" (listing, clearing) and batch upserts.

---

### Task 2: Semantic Memory Processing

**Files:**
- Create: `yggdrasil_mcp/packs/muninn/processing.py`
- Test: `yggdrasil_mcp/tests/test_muninn_processing.py`

**Step 1: Implement SemanticChunker**
Create a logic-aware chunker that respects Markdown headers and code blocks, ensuring context isn't lost during splitting.

---

### Task 3: Hybrid Retrieval Engine

**Files:**
- Create: `yggdrasil_mcp/packs/muninn/retrieval.py`
- Modify: `yggdrasil_mcp/packs/muninn/tools.py`

**Step 1: Implement HybridRetriever**
Combine results from ChromaDB (Semantic) and SQLite FTS5 (Keyword) using Reciprocal Rank Fusion (RRF).

---

### Task 4: Context Maintenance & Ingestion

**Files:**
- Modify: `yggdrasil_mcp/packs/muninn/tools.py`

**Step 1: Implement `muninn.ingest_file`**
Add a tool to recursively ingest directories or single files with automated chunking and deduplication.

---

### Task 5: PR Submission & Verification

**Step 1: Run Full Test Suite**
Verify Phase 3 regression tests and new high-performance retrieval tests.

**Step 2: Create PR**
Push branch and use `gh pr create`.
