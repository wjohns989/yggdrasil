# Interop Relay as an MCP Module for Muninn

## Executive summary

The strongest integration path for “Interop Relay” in the Muninn memory program is to implement it as a first‑class Muninn **MCP tool/module** (an “Interop Relay MCP module”), while keeping a **thin local CLI-skill** as an optional fallback that simply calls Muninn when it is available. This architecture reduces pairwise integrations (Claude↔Codex, Codex↔Gemini, Gemini↔Claude) into a single hub: any client that can talk to Muninn’s MCP server can request cross‑model relays through one interface.

This recommendation is primarily driven by three facts:

- **All three ecosystems can participate in MCP-style tool calling**. Claude Code supports MCP servers configured via `.mcp.json` / `~/.claude.json` and has an explicit MCP configuration model. citeturn26view3 Codex CLI includes a `codex mcp` subcommand to manage MCP servers and even has OAuth login support for “streamable HTTP servers” that support OAuth. citeturn25view0 Gemini CLI supports MCP server integration and documents how MCP servers can extend the CLI. citeturn16view0  
- **Muninn already centralizes “memory + policy + audit” for assistants**, and it already has patterns for authentication tokens, tool exposure through MCP, and high test coverage (per repository operational documentation inspected via the GitHub connector; details below).
- **MCP tasks** provide an official mechanism for expensive or long‑running tool calls (like multi-model relay + reconciliation), returning immediately and letting the client poll for completion. Tasks are introduced (experimental) in MCP protocol revision `2025-11-25` and include capability negotiation plus tool-level task support. citeturn0search0turn0search1

In practical terms, an MCP module is “better” than only a local skill when you want:
- consistent safety constraints (hop limits, redaction, tool restrictions),
- shared budget tracking and audit logs,
- memory-aware routing and reconciliation,
- and the ability for Codex CLI and Gemini CLI to access the same relay logic, rather than being second-class clients.

Unspecified details (treated as assumptions throughout, and called out where relevant): provider API keys, OAuth client IDs/secrets, exact Muninn deployment mode (single-user local desktop vs multi-user), whether Muninn’s GitHub repo is public or private, and whether each CLI is installed on the Muninn host.

## Muninn repository reconnaissance and inspection targets

Enabled connectors requested and confirmed: **GitHub** (via the `api_tool` GitHub connector).

Because the repo `wjohns989/Muninn` appears to be **accessible via the GitHub connector**, but not reliably retrievable via public web open/search in this environment, I treated the repository contents retrieved through the connector as the primary code source and will reference them by file path and observed behavior.

The files and areas in the Muninn repo that are most relevant for an Interop Relay MCP module (and why they matter):

- `README.md`  
  Determines product intent (“Muninn memory program”), execution model (local server), MCP usage pattern, and current extension philosophy.

- `HANDOFF.md`  
  Operational truth: how auth tokens work (`.muninn_token`, `MUNINN_AUTH_TOKEN`), how MCP registration is done in practice, what test/CI expectations exist, and what development conventions are used.

- `server.py`  
  The FastAPI surface area: where to add `/interop/*` endpoints, how auth is enforced (`Depends(verify_token)`), request/response envelope conventions, and how memory is accessed.

- `mcp_wrapper.py` and `muninn/mcp/*` (`definitions.py`, `handlers.py`, `server.py`, `utils.py`)  
  The MCP stdio bridge and tool registry: where to register a new tool like `interop_relay`, how tool schemas are defined, how tool calls proxy to server endpoints, and how Muninn handles tool timeouts/truncation.

- `muninn/store/sqlite_metadata.py`  
  Existing SQLite schema patterns and migration style. This is where new tables for provider connections, consents, budgets, and audit logs can be added consistently.

- `muninn/core/memory.py`  
  API for retrieving memories and writing new memories. This is key to “memory-aware routing” and to storing relay outcomes and provenance.

- `muninn/core/security.py`  
  Token verification and current auth approach (sufficient for local single-user; needs extension for multi-user + OAuth token storage).

- `dashboard.html`  
  Existing dashboard UX patterns (auth, API calls, safe DOM handling) and where OAuth linking + toggles could live.

- `muninn/cli.py`  
  Existing CLI utility patterns (token rotation, config patching). This is the natural place to add “CLI fallback auth” commands and “interop status” utilities.

- `docs/ARCHITECTURE.md`  
  Project’s long-term architecture framing (local-first memory, multi-signal retrieval, cross-assistant semantics) and how Interop Relay can align to it.

## Interop Relay as MCP module vs local skill vs cloud orchestrator

The question “Is Interop Relay better as an MCP tool/module vs local CLI skill?” is contextual. For **Muninn integration**, the answer is **yes**—in most serious workflows—but the best outcome is a **hybrid**: MCP module as the source of truth, local skill as a convenience wrapper.

### Comparison table

| Approach | Latency | Token efficiency | Reliability | UX | Governance & audit | Best fit |
|---|---:|---:|---:|---:|---:|---|
| Local per-CLI skill (pairwise adapters) | Low–Medium | Poor–Fair (context duplicated per hop) | Medium (depends on each CLI + local scripts) | Good for single CLI | Weak unless you build it into each skill | Solo users who only live in one CLI |
| Muninn MCP module (hub) | Medium (one local hop + provider call) | Good–Excellent (shared memory; smaller prompts) | High (central retries, tasks, consistent parsing) | Good across CLIs | Strong (central logs, budgets, toggles) | Teams/individuals wanting stable governance and memory-aware routing |
| Cloud orchestrator (remote hub) | Medium–High | Excellent (server-side state) | Medium–High (but internet/service dependency) | Excellent (web UI) | Strong but higher data risk | Enterprises willing to centralize data off-device |

Key supporting ecosystem facts:

- Claude Code configuration supports MCP servers and has defined storage separation between `.mcp.json` and `~/.claude.json`. citeturn26view3  
- Codex CLI can manage MCP servers via `codex mcp` (including bearer token env var for HTTP servers, and OAuth login for MCP servers that support it). citeturn25view0  
- Gemini CLI documents MCP server integration and shows that MCP servers can be configured in a settings JSON file. citeturn16view0  
- MCP tasks are an explicit pattern for expensive tool calls and deferred results. citeturn0search0  

## Architecture and design for a Muninn Interop Relay MCP module

### Design goals and boundaries

- **Single integration point**: expose `interop_relay` as one MCP tool so that Claude Code, Codex CLI, and Gemini CLI can all access the relay hub through Muninn (rather than writing “N×(N−1)” pairwise skills).  
- **IRP/1 safety**: enforce hop limits, strict redaction, and “no-tools” (or “tools-readonly”) policy at the relay layer.  
- **Memory-aware routing**: use Muninn’s memory retrieval as an input signal in model selection, prompt compression, and conflict resolution.  
- **Deterministic observability**: store structured audit logs and normalized provider outputs; support replay for debugging with redacted payloads.  
- **Provider-agnostic**: support both (a) **calling CLIs locally** for parity with the user’s “CLI-to-CLI” interop goal and (b) optional direct API calling if a future implementation prefers that.

### Module layout proposal

Add a package that is logically parallel to existing `muninn/*` components:

```text
muninn/
  interop/
    __init__.py
    models.py              # Pydantic request/response envelopes
    policy.py              # IRP/1 policy enforcement, redaction, hop checks
    routing.py             # memory-aware router + scoring
    reconcile.py           # merge/conflict resolution algorithms
    adapters/
      __init__.py
      claude_code.py       # calls `claude -p ...`
      codex_cli.py         # calls `codex exec ...`
      gemini_cli.py        # calls `gemini -p ...`
    store.py               # SQLite storage for provider connections + logs
    api.py                 # FastAPI router: /interop/*
muninn/mcp/
  definitions.py           # register tool schema
  handlers.py              # dispatch tool -> server endpoint
```

### MCP tool registration

Muninn should expose at least one MCP tool:

- `interop_relay`: invoke a relay to one provider or “auto-route”
  - supports tasks for long multi-provider runs

This aligns with MCP’s task model (receiver controls which requests support tasks; tool-level `execution.taskSupport` is used for tool-specific negotiation). citeturn0search0

### IRP/1 message envelope and modes

Define **Interop Relay Protocol version 1 (IRP/1)** as the canonical internal wire format between Muninn’s router, audit store, and adapters.

#### Exact envelope format (IRP/1)

```json
{
  "irp": "1.0",
  "id": "irp_01J...ULID",
  "ts": "2026-02-21T18:03:12Z",
  "from": { "system": "muninn", "instance": "local", "user_id": "global_user" },
  "to": { "target": "auto", "candidates": ["claude", "codex", "gemini"] },
  "mode": "A",
  "hop": { "count": 0, "max": 2, "path": [] },
  "policy": {
    "tools": "forbidden",
    "network": "forbidden",
    "redaction": "strict",
    "max_prompt_chars": 24000,
    "max_output_chars": 24000
  },
  "context": {
    "project": "repo-name-or-global",
    "namespace": "global",
    "memory_query": "short query for memory retrieval",
    "memory_pack": {
      "strategy": "hunt",
      "max_items": 12,
      "max_chars": 6000
    }
  },
  "request": {
    "instruction": "User task in plain English",
    "inputs": [
      { "type": "text", "name": "user_prompt", "content": "..." }
    ],
    "response_format": {
      "type": "text"
    }
  },
  "trace": {
    "parent_run_id": "optional",
    "tags": ["interop", "mcp"]
  }
}
```

#### Modes A/B/C

- **Mode A (Advisory)**: single-shot answer in text, no tools, no side effects. Default.  
- **Mode B (Planner)**: produces a structured plan (JSON) plus rationale; must not execute anything. Recommended when the caller wants “next actions” but not execution.  
- **Mode C (Reconciler)**: used after multiple provider responses exist; merges, resolves conflicts, and produces a final “blended” response with provenance.

Rationale: These modes keep “generation,” “planning,” and “merging” separate and allow strong safety constraints to remain consistent regardless of provider behavior.

### JSON Schema for IRP/1 envelope

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "IRP/1 Envelope",
  "type": "object",
  "required": ["irp", "id", "ts", "from", "to", "mode", "hop", "policy", "request"],
  "properties": {
    "irp": { "type": "string", "const": "1.0" },
    "id": { "type": "string", "minLength": 8 },
    "ts": { "type": "string", "format": "date-time" },
    "from": {
      "type": "object",
      "required": ["system", "instance", "user_id"],
      "properties": {
        "system": { "type": "string" },
        "instance": { "type": "string" },
        "user_id": { "type": "string" }
      },
      "additionalProperties": false
    },
    "to": {
      "type": "object",
      "required": ["target"],
      "properties": {
        "target": { "type": "string", "enum": ["auto", "claude", "codex", "gemini"] },
        "candidates": {
          "type": "array",
          "items": { "type": "string", "enum": ["claude", "codex", "gemini"] },
          "minItems": 0
        }
      },
      "additionalProperties": false
    },
    "mode": { "type": "string", "enum": ["A", "B", "C"] },
    "hop": {
      "type": "object",
      "required": ["count", "max", "path"],
      "properties": {
        "count": { "type": "integer", "minimum": 0 },
        "max": { "type": "integer", "minimum": 0, "maximum": 8 },
        "path": { "type": "array", "items": { "type": "string" } }
      },
      "additionalProperties": false
    },
    "policy": {
      "type": "object",
      "required": ["tools", "network", "redaction"],
      "properties": {
        "tools": { "type": "string", "enum": ["forbidden", "readonly", "allowed"] },
        "network": { "type": "string", "enum": ["forbidden", "allowed"] },
        "redaction": { "type": "string", "enum": ["strict", "balanced", "off"] },
        "max_prompt_chars": { "type": "integer", "minimum": 1000 },
        "max_output_chars": { "type": "integer", "minimum": 1000 }
      },
      "additionalProperties": false
    },
    "context": { "type": "object" },
    "request": {
      "type": "object",
      "required": ["instruction", "inputs", "response_format"],
      "properties": {
        "instruction": { "type": "string", "minLength": 1 },
        "inputs": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["type", "content"],
            "properties": {
              "type": { "type": "string", "enum": ["text", "file_ref", "diff", "json"] },
              "name": { "type": "string" },
              "content": { "type": "string" }
            },
            "additionalProperties": false
          }
        },
        "response_format": {
          "type": "object",
          "required": ["type"],
          "properties": {
            "type": { "type": "string", "enum": ["text", "json_schema"] },
            "schema": { "type": "object" }
          },
          "additionalProperties": false
        }
      },
      "additionalProperties": false
    },
    "trace": { "type": "object" }
  },
  "additionalProperties": false
}
```

### Provider adapters and “no-tools” enforcement

Interop Relay can call provider CLIs in **headless / scripting** mode, parse their structured output, and enforce policy constraints.

#### Claude Code adapter (calling `claude`)

Claude Code supports headless mode via `claude -p` and supports `--output-format` values `text`, `json`, and `stream-json`. citeturn13search0turn13search3  
Claude Code supports limiting agentic turns in non-interactive mode via `--max-turns`. citeturn13search0  
Claude Code environment variables include `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN`. citeturn26view0

**Adapter command template (Mode A):**

```bash
claude -p "$PROMPT" \
  --output-format json \
  --max-turns 1
```

(Exact tool restrictions depend on Claude Code’s current CLI; for strict “no-tools,” the module should rely on permission/allowed-tools configuration and robust prompt instructions, and treat any tool-use signals as policy violations.)

#### Codex adapter (calling `codex exec`)

Codex’s non-interactive mode is explicitly `codex exec`, intended for scripts/CI; in this mode, progress streams to `stderr` and only the final message prints to `stdout`. citeturn9view0  
Codex can emit JSONL events via `--json` and can write the final message to a file via `--output-last-message` (`-o`). citeturn9view0turn8view2  
Codex supports `--output-schema` to enforce a JSON Schema for the final response. citeturn8view2turn9view0  
Codex’s `--sandbox` supports `read-only | workspace-write | danger-full-access`. citeturn8view2  
Codex supports device-code login via `codex login --device-auth`. citeturn25view0turn10view0

**Adapter command template (Mode B with schema):**

```bash
codex exec --json \
  --sandbox read-only \
  --output-schema ./irp_mode_b_schema.json \
  -o ./codex_final.json \
  "..."
```

To enforce “no-tools” more strongly for Codex, leverage:
- `--sandbox read-only` (prevents file writes), citeturn9view0turn8view2
- and optionally `execpolicy` (Codex provides `codex execpolicy` to evaluate rule files). citeturn25view0

#### Gemini adapter (calling `gemini -p`)

Gemini CLI headless mode supports `--prompt/-p` plus output formats. The official Gemini CLI headless docs define JSON output with `response`, `stats` (including token usage), and optional `error`. citeturn27view0  
Gemini CLI authentication supports OAuth login with Google, Gemini API key, or Vertex AI. citeturn16view0turn27view1

**Adapter command template (Mode A):**

```bash
gemini -p "$PROMPT" --output-format json
```

For “no-tools” enforcement, Gemini’s JSON output includes tool usage stats (`stats.tools.totalCalls`, `stats.tools.byName`). The relay module can fail the call if any tool calls occurred when policy forbids tools. citeturn27view0

### Memory-aware routing and reconciliation

#### Memory-aware routing (high-level algorithm)

1. **Normalize task** to a short “routing intent”:
   - `task_kind`: code-change, code-review, research, planning, summarization, etc.
   - `risk_level`: low/medium/high (based on requested actions)
2. **Retrieve memory context** using Muninn retrieval (“hunt”/multi-hop) to build a compact “memory pack.”  
3. **Score providers**:
   - capability match (task_kind),
   - availability (credential present, CLI installed),
   - estimated cost/latency (based on recent logs),
   - safety posture (can enforce “no-tools” reliably),
   - historical success for this project/namespace.
4. **Select route**:
   - single provider by default,
   - multi-provider only if confidence is low or high-stakes merge is needed.

#### Reconciliation algorithm (Mode C)

A practical reconciliation flow that uses memory as a grounding signal:

- Extract “claims” and “actions” from each provider response (lightweight parsing).
- Compare against:
  - authoritative memories (e.g., stored decisions, project rules),
  - recent project goals,
  - policy constraints (no tool side effects, no secrets).
- Choose:
  - if consistent: select best structured response,
  - if conflicting: prefer memory-supported claims; otherwise escalate with one additional hop (bounded by hop max).

### Module architecture diagram (mermaid)

```mermaid
flowchart TB
  subgraph Clients
    CC[Claude Code] -->|MCP tool call| MUN
    CX[Codex CLI] -->|MCP tool call| MUN
    GC[Gemini CLI] -->|MCP tool call| MUN
  end

  subgraph Muninn["Muninn Server + MCP Wrapper"]
    MUN[MCP Tool: interop_relay]
    ROUTER[Memory-aware router]
    POLICY[IRP/1 policy engine\n(redaction, hop limit, no-tools)]
    MEM[Muninn memory]
    STORE[(SQLite: tokens, consent, audit, budgets)]
    ADAPT[Provider adapters\n(claude/codex/gemini)]
  end

  MUN --> ROUTER
  ROUTER --> POLICY
  POLICY --> MEM
  POLICY --> STORE
  POLICY --> ADAPT

  ADAPT --> CLAUDE[claude -p ...]
  ADAPT --> CODEX[codex exec ...]
  ADAPT --> GEMINI[gemini -p ...]
```

## OAuth linking, dashboard integration, and CLI fallback auth

### What “OAuth-based account linking” should mean here

Because provider ecosystems differ, the module should support multiple credential types behind one interface:

- **Delegated CLI OAuth**: Muninn doesn’t implement OAuth itself; it triggers or verifies that the provider CLI has completed OAuth login locally (Codex and Gemini both have browser-based OAuth flows).  
- **Device code flow** for headless environments: supported by Codex (`codex login --device-auth`). citeturn25view0turn10view0 For a general OAuth device flow profile, use RFC 8628. citeturn22search0  
- **API key mode**: store an API key (encrypted) and inject it into CLI env vars for headless/script mode where supported (Codex `CODEX_API_KEY` in exec mode, Gemini `GEMINI_API_KEY`, Claude `ANTHROPIC_API_KEY`). citeturn9view0turn16view0turn26view0

For OAuth best practices:
- OAuth 2.0 base framework: RFC 6749. citeturn23search0  
- Native apps guidance: use external user-agents and PKCE: RFC 8252. citeturn22search2  
- PKCE threat model and guidance: RFC 7636. citeturn24search0  

### OAuth flow diagram (dashboard-driven)

This assumes Muninn is enhanced to support “native app style OAuth” (Auth Code + PKCE). Where a provider does not expose a suitable OAuth program for these APIs, this remains an *optional* design.

```mermaid
sequenceDiagram
  participant U as User (browser)
  participant D as Muninn Dashboard
  participant S as Muninn Server
  participant P as Provider Auth Server
  participant R as Provider Resource/API

  U->>D: Click "Connect Provider"
  D->>S: POST /interop/oauth/start {provider, scopes}
  S->>S: Generate state + PKCE verifier/challenge
  S->>D: 302 Redirect to P authorize URL (state+code_challenge)
  U->>P: Authenticate + consent
  P-->>U: Redirect to http://localhost:42069/interop/oauth/callback?code=...&state=...
  U->>S: GET /interop/oauth/callback (code+state)
  S->>S: Validate state + PKCE verifier
  S->>P: POST token endpoint (code + code_verifier)
  P-->>S: access_token (+ refresh_token, expires_in)
  S->>S: Encrypt/store tokens; write consent log
  S-->>D: 200 Connected (provider status)
  D-->>U: Show connected + scopes + revoke button
```

### CLI fallback auth flows

- **Codex**:
  - Headless devices: `codex login --device-auth` (device code). citeturn25view0turn10view0  
  - API key from stdin: `codex login --with-api-key` can read an API key from stdin. citeturn25view0  
  - Credential caching: Codex caches credentials locally, and supports OS credential store or file-based storage (documented in Codex auth docs). citeturn10view1  

- **Gemini**:
  - Interactive OAuth: Gemini CLI opens a browser and uses a localhost redirect; credentials are cached locally. citeturn27view1  
  - API key: set `GEMINI_API_KEY`. citeturn16view0  
  - Vertex AI: set `GOOGLE_GENAI_USE_VERTEXAI=true` and related env vars. citeturn16view0  

- **Claude Code**:
  - API key mode: `ANTHROPIC_API_KEY` is supported. citeturn26view0  
  - “Credential helper” integration: Claude Code supports `apiKeyHelper` scripts that return an auth value used for requests, and it can refresh periodically (TTL config). citeturn26view2turn14view0  
  - This is a strong hook for Muninn: provide a helper script that reads a short-lived token or key from Muninn’s local store (or keyring) and outputs it to Claude Code on demand.

### Enable/disable toggles

Place toggle state in:
- a new `interop_settings` table (recommended), or
- encode into existing user profile policy structures (if Muninn already has a policy event log).

Toggles to expose in dashboard:
- `interop.enabled` (global kill switch)
- `interop.allowed_targets` (claude/codex/gemini)
- `interop.policy.tools` (forbidden/readonly/allowed)
- `interop.hop_max`
- `interop.memory_context.enabled`
- `interop.audit.retention_days`

## Security, privacy, safety, and compliance analysis

### Threat model highlights

Key threats for a cross-agent relay hub:

- **Secret exfiltration**: prompts or memory packs may include API keys, tokens, or proprietary code.  
- **Indirect prompt injection**: malicious content in code/docs can cause the model to recommend dangerous actions; Gemini CLI explicitly acknowledges this class of risk in its security tracking and mitigations (e.g., Trusted Folders). citeturn28search2turn28search5  
- **Tool side effects**: if a provider CLI has file/shell tools enabled, an “interop relay” call could cause unintended actions unless restricted. Gemini’s headless mode exposes YOLO auto-approval (`--yolo`) and approval modes—these must be disabled under IRP/1 default policy. citeturn27view0  
- **OAuth token theft**: storing OAuth refresh tokens in plaintext is high risk; token rotation and revocation must be supported.

### IRP/1 safety rules to enforce

**Hop limit**
- Each relay increments `hop.count`; deny if `hop.count >= hop.max`.
- Store hop path with provider IDs to prevent loops.

**Redaction**
- Before any provider call, run a structured redaction pass over:
  - environment variables and config blobs,
  - memory excerpts,
  - prompt inputs,
  - logs.
- Consider a “strict” mode that replaces suspicious tokens with `[REDACTED:<type>]`.

**No-tools policy**
- Default `policy.tools="forbidden"`.
- Enforce as follows:
  - Gemini: fail if `stats.tools.totalCalls > 0`. citeturn27view0  
  - Codex: run `--sandbox read-only` (prevents writes) and optionally apply restrictive `execpolicy` rules; Codex documents `codex execpolicy` as a preview tool to evaluate policies. citeturn9view0turn25view0  
  - Claude Code: rely on configuration (`allowed-tools` in skills and settings) and permission modes; Claude Code settings support granular permission rules and scopes (managed/user/project). citeturn26view3turn2search4  

**Workspace trust**
- Gemini has “Trusted Folders,” where untrusted workspaces disable project settings, MCP servers, and some automation behaviors—useful as a defense-in-depth measure when integrating Muninn as an MCP server. citeturn28search2  

**Skill/plugin caution**
- Anthropic warns that skills from untrusted sources can lead to tool misuse and data exposure; treat Interop Relay as “installing software” and audit it. citeturn2search5  

### Audit/logging requirements

MCP tasks guidance explicitly calls out that receivers should log task lifecycle events and include auth context, while also rate-limiting and preventing enumeration. citeturn0search0

#### Audit log JSON schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Interop Relay Audit Event",
  "type": "object",
  "required": ["ts", "run_id", "event_type", "provider", "status"],
  "properties": {
    "ts": { "type": "string", "format": "date-time" },
    "run_id": { "type": "string" },
    "event_type": {
      "type": "string",
      "enum": ["run.started", "policy.denied", "provider.called", "provider.result", "run.completed", "run.failed"]
    },
    "provider": { "type": "string", "enum": ["muninn", "claude", "codex", "gemini"] },
    "status": { "type": "string", "enum": ["ok", "error"] },
    "irp_id": { "type": "string" },
    "hop": { "type": "integer", "minimum": 0 },
    "policy": { "type": "object" },
    "metrics": {
      "type": "object",
      "properties": {
        "latency_ms": { "type": "integer", "minimum": 0 },
        "input_tokens": { "type": "integer", "minimum": 0 },
        "output_tokens": { "type": "integer", "minimum": 0 }
      },
      "additionalProperties": true
    },
    "redaction": {
      "type": "object",
      "properties": {
        "items_redacted": { "type": "integer", "minimum": 0 },
        "patterns": { "type": "array", "items": { "type": "string" } }
      },
      "additionalProperties": false
    },
    "error": {
      "type": "object",
      "properties": {
        "code": { "type": "string" },
        "message": { "type": "string" }
      },
      "additionalProperties": false
    }
  },
  "additionalProperties": false
}
```

#### Sample log entries (JSONL)

```jsonl
{"ts":"2026-02-21T18:03:12Z","run_id":"run_01J...","event_type":"run.started","provider":"muninn","status":"ok","irp_id":"irp_01J...","hop":0,"policy":{"tools":"forbidden","redaction":"strict"}}
{"ts":"2026-02-21T18:03:12Z","run_id":"run_01J...","event_type":"provider.called","provider":"codex","status":"ok","metrics":{"latency_ms":0}}
{"ts":"2026-02-21T18:03:41Z","run_id":"run_01J...","event_type":"provider.result","provider":"codex","status":"ok","metrics":{"latency_ms":29012,"input_tokens":9123,"output_tokens":842}}
{"ts":"2026-02-21T18:03:41Z","run_id":"run_01J...","event_type":"run.completed","provider":"muninn","status":"ok","metrics":{"input_tokens":9123,"output_tokens":842}}
```

### Compliance considerations

If Muninn is deployed beyond a single user on a local machine:

- Treat OAuth tokens and transcripts as **regulated sensitive artifacts**. OAuth refresh tokens are bearer-equivalent secrets per OAuth threat model guidance (RFC 6749 + related security considerations). citeturn23search0  
- Implement:
  - encryption at rest (OS keyring preferred),
  - consent logging and revocation,
  - audit log retention policies,
  - minimal scopes and least privilege.

## Concrete implementation artifacts for Muninn integration

### Database schema changes (SQLite)

Add tables to Muninn’s SQLite database (patterned after existing `sqlite_metadata.py` style).

```sql
-- Provider connections (one row per provider per user)
CREATE TABLE IF NOT EXISTS interop_provider_connections (
  id                  TEXT PRIMARY KEY,
  user_id             TEXT NOT NULL,
  provider            TEXT NOT NULL,           -- claude|codex|gemini
  auth_type           TEXT NOT NULL,           -- oauth|api_key|cli_delegated
  status              TEXT NOT NULL,           -- connected|disconnected|error
  scopes              TEXT,                    -- JSON array encoded as TEXT
  created_at          REAL NOT NULL,
  updated_at          REAL NOT NULL,
  last_verified_at    REAL,
  metadata_json       TEXT                     -- provider-specific, redacted
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_interop_provider_user
  ON interop_provider_connections(user_id, provider);

-- Encrypted secrets (references provider connection)
CREATE TABLE IF NOT EXISTS interop_provider_secrets (
  connection_id       TEXT PRIMARY KEY REFERENCES interop_provider_connections(id),
  secret_type         TEXT NOT NULL,           -- access_token|refresh_token|api_key
  secret_ciphertext   BLOB NOT NULL,
  expires_at          REAL,
  rotated_at          REAL
);

-- User consent record (auditable)
CREATE TABLE IF NOT EXISTS interop_consent_log (
  id                  TEXT PRIMARY KEY,
  user_id             TEXT NOT NULL,
  provider            TEXT NOT NULL,
  consent_type        TEXT NOT NULL,           -- store_tokens|use_memory_context
  scope               TEXT NOT NULL,           -- JSON scope details
  granted_at          REAL NOT NULL,
  revoked_at          REAL
);

-- Relay runs and audit events
CREATE TABLE IF NOT EXISTS interop_runs (
  run_id              TEXT PRIMARY KEY,
  irp_id              TEXT NOT NULL,
  user_id             TEXT NOT NULL,
  created_at          REAL NOT NULL,
  completed_at        REAL,
  mode                TEXT NOT NULL,           -- A|B|C
  selected_provider   TEXT,
  status              TEXT NOT NULL,           -- ok|error
  error_code          TEXT,
  error_message       TEXT,
  input_tokens        INTEGER DEFAULT 0,
  output_tokens       INTEGER DEFAULT 0,
  latency_ms          INTEGER DEFAULT 0,
  prompt_hash         TEXT,                    -- so you can correlate without storing prompt
  redaction_count     INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS interop_audit_events (
  id                  TEXT PRIMARY KEY,
  run_id              TEXT NOT NULL REFERENCES interop_runs(run_id),
  ts                  REAL NOT NULL,
  event_type          TEXT NOT NULL,
  provider            TEXT NOT NULL,
  status              TEXT NOT NULL,
  payload_json        TEXT                      -- redacted JSON payload
);

CREATE INDEX IF NOT EXISTS idx_interop_audit_run_id
  ON interop_audit_events(run_id);
```

### MCP tool registration examples for each CLI

#### Claude Code → Muninn MCP server

Claude Code supports MCP server config separation and hierarchical scoping; project MCP servers are stored in `.mcp.json`. citeturn26view3

Example `.mcp.json` (project root):

```json
{
  "mcpServers": {
    "muninn": {
      "type": "stdio",
      "command": "python",
      "args": ["mcp_wrapper.py"],
      "env": {
        "MUNINN_AUTH_TOKEN": "REDACTED_SET_IN_ENV_OR_LOCAL_FILE"
      }
    }
  }
}
```

#### Codex CLI → Muninn MCP server

Codex CLI has `codex mcp add` and supports env-based bearer tokens for HTTP MCP servers. citeturn25view0

For a **stdio** Muninn MCP server:

```bash
codex mcp add muninn -- python mcp_wrapper.py --env MUNINN_AUTH_TOKEN="$MUNINN_AUTH_TOKEN"
```

For a **streamable HTTP** Muninn MCP server (if you expose SSE/HTTP and want bearer token auth):

```bash
export MUNINN_AUTH_TOKEN="..."
codex mcp add muninn --url https://127.0.0.1:42069/mcp/sse --bearer-token-env-var MUNINN_AUTH_TOKEN
```

#### Gemini CLI → Muninn MCP server

Gemini CLI documents configuring MCP servers in `~/.gemini/settings.json`. citeturn16view0turn27view0

Illustrative example (exact schema may vary by Gemini CLI version):

```json
{
  "mcpServers": {
    "muninn": {
      "transport": "stdio",
      "command": "python",
      "args": ["mcp_wrapper.py"],
      "env": {
        "MUNINN_AUTH_TOKEN": "REDACTED"
      }
    }
  }
}
```

## Migration plan from local skill to Muninn MCP module, tests, CI, and rollout

### Migration strategy

- **Phase one (compat-first)**: Implement `interop_relay` as a Muninn MCP tool, with adapters that “call local CLIs” on the Muninn host.  
- **Phase two (replace pairwise skills)**: Update existing per-CLI skills/adapters to call Muninn’s `interop_relay` tool instead of calling other CLIs directly.  
- **Phase three (governance + UX)**: Add dashboard linking, budgets, and policy toggles; enforce policy defaults.  
- **Phase four (hardening)**: Add execpolicy rules, “no-tools” enforcement, redaction tests, and attack simulations.

### Merge-plan flowchart (routing + reconciliation)

```mermaid
flowchart TD
  A[Receive IRP/1 request] --> B{Validate schema + hop limit}
  B -->|fail| X[Return policy.denied + audit]
  B -->|ok| C[Redact inputs + memory pack]
  C --> D{Auto-route or fixed target?}
  D -->|fixed| E[Call provider adapter]
  D -->|auto| F[Score providers using memory + budgets]
  F --> E
  E --> G{Policy check: tools used? secrets leaked?}
  G -->|fail| H[Mark provider result invalid; optionally fallback]
  H --> I{Fallback available and hop budget left?}
  I -->|yes| E
  I -->|no| Y[Return run.failed + audit]
  G -->|ok| J{Need multi-provider?}
  J -->|no| K[Return provider result + store memory]
  J -->|yes| L[Call second provider]
  L --> M[Reconcile (Mode C) using memory grounding]
  M --> K
```

### Tests and CI recommendations

Given Codex and Gemini both support machine-readable output, you can build deterministic tests using fixtures:

- **Schema validation**
  - validate IRP/1 envelope (JSON schema)
  - validate Mode B output schema if used
- **Redaction**
  - input string containing patterns like `sk-...`, PEM blocks, `.env` contents
  - ensure redaction count increments and output contains placeholders
- **Policy**
  - hop limit enforced
  - “no-tools”: Gemini fixture where `stats.tools.totalCalls=1` must fail under `tools=forbidden` citeturn27view0  
- **Adapter parsing**
  - Codex JSONL fixture includes `turn.completed` usage; ensure adapter extracts final text and usage citeturn9view0  
  - Claude `--output-format json` fixture parse stability citeturn13search0  

For automation:
- `pytest -q` is already consistent with Muninn’s testing culture (per repository operational docs inspected via GitHub connector).
- Add a CI job that runs:
  - unit tests without requiring real provider credentials (mock adapters),
  - and an optional nightly integration test gated by secrets.

### Roadmap with effort estimates and risks

| Milestone | Scope | Est. effort | Primary risks | Mitigations |
|---|---|---:|---|---|
| Foundation | IRP/1 models + policy engine + audit store + MCP tool stub | 1.5–2.5 person‑weeks | aligning with Muninn’s existing tool patterns | follow existing MCP handler patterns; add tests first |
| CLI adapters | Implement claude/codex/gemini adapters + parsers | 2–4 person‑weeks | CLI flag drift; OS differences | version detection; `--help` probes; robust JSON parsing |
| Memory-aware routing | retrieval + scoring + budgets | 1.5–3 person‑weeks | “over-routing” and token blowups | conservative defaults; hard caps; telemetry |
| OAuth/dashboard | provider connection UX + token storage | 3–6 person‑weeks | OAuth complexity; secret storage | prefer delegated CLI OAuth + device flow; keyring |
| Security hardening | execpolicy + no-tools enforcement + redaction coverage | 2–4 person‑weeks | prompt injection; tool misuse | trusted folders; strict defaults; audits citeturn28search2turn25view0 |
| Rollout | migration from local skills + docs | 1–2 person‑weeks | user confusion; upgrade friction | “hybrid mode” fallback; clear CLI commands |

## Answer to the core question

Interop Relay is **better as an MCP tool/module in Muninn** than as only a local CLI skill, because MCP lets Muninn act as a **shared interoperability hub** across Claude Code, Codex CLI, and Gemini CLI, with consistent safety, audit, and memory-aware routing—capabilities that are difficult to maintain safely in pairwise local skills. The best practical architecture is a **Muninn MCP module** plus a **thin local wrapper** (optional) for cases where Muninn isn’t running.

This conclusion is anchored in:
- MCP tasks and capability negotiation enabling safe long-running relay tooling, citeturn0search0turn0search1  
- Codex’s explicit support for MCP server management and OAuth login mechanisms, citeturn25view0turn10view0  
- Claude Code’s native MCP configuration model, scopes, and credential-helper hooks, citeturn26view3turn26view2turn14view0  
- Gemini CLI’s MCP integration plus structured headless output and authentication modes. citeturn16view0turn27view0turn27view1