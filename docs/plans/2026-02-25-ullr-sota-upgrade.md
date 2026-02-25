# Ullr 4.0: SOTA+ Intelligence & Visual DOM Analysis Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Elevate Ullr to professional intelligence standards (SOTA+) by integrating headless browser orchestration, deep image metadata analysis, and autonomous social pivoting.

**Architecture:** 
- **Browser Cluster:** Managed Playwright instances routed through Tor.
- **Visual Intelligence:** Native EXIF/GPS extraction + Local pHash (perceptual hashing).
- **Intelligence Loops:** Multi-stage pivots (e.g., Image -> Metadata -> User -> Social -> Breach).

**Tech Stack:** `playwright`, `Pillow`, `exifread`, `imagehash`, `stem`.

---

### Task 1: Headless Intelligence Infrastructure

**Files:**
- Modify: `pyproject.toml`
- Create: `yggdrasil_mcp/packs/ullr/browser.py`

**Step 1: Update dependencies**
Add `playwright`, `exifread`, `imagehash`.

**Step 2: Implement Browser Manager**
Create `browser.py` with `GhostBrowser` class. It must:
- Support Tor SOCKS5 routing.
- Implement "Stealth" mode (randomized viewport, canvas noise, human-like delays).
- Provide `scrape_page(url)` and `capture_screenshot(url)`.

---

### Task 2: Advanced Metadata & Visual Correlation

**Files:**
- Create: `yggdrasil_mcp/packs/ullr/metadata.py`
- Modify: `yggdrasil_mcp/packs/ullr/visual.py`

**Step 1: EXIF Extraction**
Implement `MetadataAnalyzer` to extract GPS coordinates, camera serial numbers, and timestamps from local or downloaded images.

**Step 2: Perceptual Hashing (pHash)**
Implement `VisualFingerprinter` using `imagehash`. This allows finding "similar" images even if they are resized or slightly filtered (essential for identifying aliases).

---

### Task 3: SOTA OSINT Scrapers

**Files:**
- Create: `yggdrasil_mcp/packs/ullr/scrapers/social.py`
- Create: `yggdrasil_mcp/packs/ullr/scrapers/yandex.py`

**Step 1: Browser-Based Yandex Scraper**
Refactor the Yandex logic to use Playwright to bypass initial "Tor blocks" by simulating real browser interactions.

**Step 2: Social Discovery**
Implement a browser-based username checker that handles platforms with heavy JS (Instagram, LinkedIn) that `httpx` misses.

---

### Task 4: Autonomous Intelligence Pivoting

**Files:**
- Modify: `yggdrasil_mcp/packs/ullr/intelligence.py`

**Step 1: Pivot Engine**
Update `IntelligenceCorrelator` to automatically trigger follow-up searches based on extracted metadata (e.g., if GPS found, search for location info; if serial number found, search for other images with that hardware).

---

### Task 5: MCP Tool Finalization

**Files:**
- Modify: `yggdrasil_mcp/packs/ullr/tools.py`

**Step 1: Expose SOTA Tools**
- `ullr.analyze_image_metadata`: Extract hidden data.
- `ullr.deep_recon`: Full browser-based search + extraction.
- `ullr.visual_correlate`: Link local images to web findings using pHash.
