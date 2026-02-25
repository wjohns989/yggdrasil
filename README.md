# Yggdrasil MCP Suite

A unified MCP server acting as an "Everything Server" for AI agents, orchestrating specialized capability packs.

**Official Repository:** [https://github.com/wjohns989/yggdrasil](https://github.com/wjohns989/yggdrasil)

## Overview

Yggdrasil provides a single entry point for:
- **Muninn:** Coding memory and context management.
- **Kvasir:** Narrative and worldbuilding memory.
- **Ullr:** Lawful research and citation generation.
- **Loki:** Security analysis and OSINT tools.
- **Mimir:** Intelligent routing and orchestration.
- **Interop:** Relay between Claude, Codex, and Gemini CLIs.

## Architecture

Yggdrasil runs as a single process hosting multiple "Packs". It connects to local AI resources (Ollama, LM Studio) to provide low-latency, private intelligence.

## Installation

1.  Ensure you have Python 3.12+ installed.
2.  Clone the repository and set up a virtual environment:
    ```bash
    git clone https://github.com/wjohns989/yggdrasil
    cd yggdrasil
    python -m venv .venv
    ```
3.  Activate the virtual environment:
    - **Windows:**
      ```powershell
      .venv\Scripts\activate
      ```
    - **macOS/Linux:**
      ```bash
      source .venv/bin/activate
      ```
4.  Install dependencies:
    ```bash
    pip install -e .
    ```

## Development

Run tests:
```bash
pytest
```

## License

MIT
