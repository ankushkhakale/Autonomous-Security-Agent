# SENTINEL — System Architecture

**Companion to:** `SENTINEL_PRD.md`
**Purpose of this document:** the PRD explains *why* SENTINEL exists and what it needs to do. This document explains *how it's actually built* — every service, every contract between them, every piece of state, in enough detail that two engineers could split the work and their halves would meet in the middle without surprises.

---

## 1. Reading This Document

Start top-down. Section 2 gives you the whole system in one picture. Section 3 walks the request lifecycle — the path a single analyst question actually takes through every service, in order. Sections 4 onward are the reference material you come back to while building a specific piece: schemas, contracts, folder layout, deployment.

If you only read one section before writing code, read Section 3. Almost every design decision elsewhere in this document exists to make that one flow work reliably under demo pressure.

---

## 2. System Overview

SENTINEL is six services on one Docker network, plus one static piece of state — the attack-graph definition — that everything else reads but nothing mutates at runtime.

```mermaid
flowchart TB
    A[Analyst / Frontend] -->|POST /investigate| B[SENTINEL API<br/>FastAPI]
    B --> C[ADK Root Orchestrator]
    C --> D[Attack-Graph Router]
    C --> E[Investigation Agent]
    C --> F[Enrichment Agent]
    C --> G[Reporting Agent]
    E -->|MCP tool calls| H[MCP Server]
    F -->|MCP tool calls| H
    H -->|queries| I[(Elasticsearch)]
    C -->|inference| J[Ollama + Gemma]
    K[Red Team Agent] -->|seeds/injects| I
    Judge[Judge trigger] --> K
    G --> B
    B --> A
```

**The one-sentence version of each box:**

- **SENTINEL API** — the only door in. Owns HTTP, owns sessions, owns nothing about investigation logic.
- **ADK Root Orchestrator** — starts a session, holds it open across many reasoning steps, delegates to sub-agents.
- **Attack-Graph Router** — a deterministic state machine (not an LLM call) that says "here is the next thing to check."
- **Investigation Agent** — the sub-agent that actually calls tools and asks Gemma the narrow yes/no/unclear question per graph edge.
- **Enrichment Agent** — side-lookups (IP reputation, user history) that support but don't drive the main chain.
- **Reporting Agent** — turns a finished investigation into a Threat Story, timeline, MITRE mapping, and two report formats.
- **MCP Server** — the only thing allowed to talk to Elasticsearch. Exposes typed tools, nothing else.
- **Ollama + Gemma** — the only thing allowed to do inference. Stateless request/response, no memory of its own.
- **Red Team Agent** — deterministic, no LLM, no dependency on anything else being healthy. Its only job is to write realistic log documents into Elasticsearch on command.

---

## 3. Request Lifecycle — Walking One Investigation Start to Finish

This is the sequence every other section exists to support.

```mermaid
sequenceDiagram
    participant An as Analyst
    participant Api as SENTINEL API
    participant Root as ADK Root Agent
    participant Router as Attack-Graph Router
    participant Inv as Investigation Agent
    participant Mcp as MCP Server
    participant Es as Elasticsearch
    participant Llm as Gemma (Ollama)
    participant Rep as Reporting Agent

    An->>Api: POST /investigate {"query": "..."}
    Api->>Root: start_session(query)
    Root->>Router: get_next_edge(current_state=START)
    Router-->>Root: edge = "brute_force_attempt"
    Root->>Inv: evaluate_edge(edge)
    Inv->>Mcp: search_logs(filters for edge)
    Mcp->>Es: query
    Es-->>Mcp: raw hits
    Mcp-->>Inv: typed tool result
    Inv->>Llm: "does this evidence satisfy <edge>? yes/no/unclear + reasoning"
    Llm-->>Inv: judgment
    Inv-->>Root: edge result + confidence delta
    Root->>Root: update Evidence Graph, update confidence score
    Note over Root: loop repeats — Router returns next edge<br/>until: confidence ≥ threshold,<br/>graph exhausted, or call budget hit
    Root->>Rep: finalize(evidence_graph)
    Rep->>Llm: generate SOC report + executive summary
    Llm-->>Rep: report text
    Rep-->>Api: full report payload
    Api-->>An: response + graph reference
```

**Why it's shaped this way, not simpler:** the temptation is to let the LLM decide the whole plan up front. That fails for two reasons — a 4B model isn't reliable at long-horizon planning, and even if it were, an unbounded plan has no natural stopping point. Routing through a deterministic graph means the *shape* of the investigation is always known and boundable in advance; the LLM's only job is local, narrow judgment calls it's actually good at.

---

## 4. Repository Layout

```
sentinel/
├── docker-compose.yml
├── .env.example
├── api/                        # SENTINEL API — FastAPI entrypoint
│   ├── routers/
│   │   ├── investigate.py      # POST /investigate, GET /session/{id}
│   │   └── redteam.py          # POST /redteam/inject
│   ├── schemas/                # Pydantic request/response models
│   ├── core/                   # config, logging, startup
│   └── main.py
├── agents/                     # ADK agent definitions
│   ├── root_agent.py
│   ├── investigation_agent.py
│   ├── enrichment_agent.py
│   ├── reporting_agent.py
│   └── attack_graph/
│       ├── graph_router.py     # deterministic state machine
│       └── graphs/
│           └── brute_force_lateral_movement.yaml
├── mcp_server/                 # standalone MCP server process
│   ├── tools/
│   │   ├── search_logs.py
│   │   ├── lookup_ip.py
│   │   ├── find_failed_logins.py
│   │   ├── find_related_hosts.py
│   │   ├── lookup_user.py
│   │   ├── timeline.py
│   │   ├── mitre_mapping.py
│   │   ├── risk_score.py
│   │   └── summarize_incident.py
│   ├── schemas/
│   └── server.py
├── redteam_agent/               # deterministic scenario injector
│   ├── scenarios/
│   │   └── brute_force_lateral_movement.py
│   └── injector.py
├── models/                       # shared Pydantic domain models (EvidenceNode, Session, etc.)
├── services/                     # shared clients: elasticsearch client, ollama client
└── tests/
```

This mirrors the original coding rules directly: `services/`, `agents/`, `tools/`, `models/`, `routers/`, `schemas/`, `core/`, `config/` — modular, no giant files, dependency-injected clients rather than global singletons.

---

## 5. The Attack-Graph — Format and Example

The graph is data, not code. A new attack path is a new YAML file, not a new branch of `if` statements — this is what lets Milestone 6 (multiple red team scenarios) happen without touching the router logic at all.

```yaml
# agents/attack_graph/graphs/brute_force_lateral_movement.yaml
name: brute_force_lateral_movement
start: brute_force_attempt

nodes:
  brute_force_attempt:
    mitre_tactic: "Credential Access"
    mitre_technique: "T1110 - Brute Force"
    evidence_required: "Repeated failed auth attempts against a single account in a short window"
    tool: search_logs
    confidence_weight: 0.20
    next: auth_success

  auth_success:
    mitre_tactic: "Initial Access"
    mitre_technique: "T1078 - Valid Accounts"
    evidence_required: "A successful auth event for the same account, shortly after the failed cluster"
    tool: find_failed_logins
    confidence_weight: 0.25
    next: privilege_escalation

  privilege_escalation:
    mitre_tactic: "Privilege Escalation"
    mitre_technique: "T1548 - Abuse Elevation Control Mechanism"
    evidence_required: "A sudo/elevation event on the compromised account after auth_success"
    tool: search_logs
    confidence_weight: 0.25
    next: lateral_movement

  lateral_movement:
    mitre_tactic: "Lateral Movement"
    mitre_technique: "T1021 - Remote Services"
    evidence_required: "An outbound connection to a second host using the same compromised account"
    tool: find_related_hosts
    confidence_weight: 0.30
    next: null   # terminal node — graph exhausted
```

The router's entire job at runtime: hold `current_node`, ask the Investigation Agent to evaluate it, and on a "yes" move to `next`. On "no," halt and report what was ruled out. On "unclear," log it as an open unknown and halt — never guess forward.

---

## 6. Confidence Engine — The Actual Formula

Kept deliberately simple and auditable, not a black box:

```
confidence = Σ (confidence_weight of each node judged "yes")
```

- Each node's `confidence_weight` is authored in the graph definition, and the weights for a complete path sum to 1.0.
- A node judged **"unclear"** contributes zero and adds an explicit entry to the investigation's `unknowns` list.
- A node judged **"no"** halts the investigation immediately at that point — SENTINEL reports what it ruled out, not a forced conclusion.

**Stop conditions (all three are hard limits, checked every loop iteration):**

| Condition | Value | Behavior on trigger |
|---|---|---|
| Confidence threshold | ≥ 0.75 | Halt, proceed to reporting — "high confidence" |
| Graph exhausted | `next` is `null` | Halt, proceed to reporting — whatever confidence was reached is final |
| Tool-call budget | 12 calls per session (configurable) | Halt, report partial findings + "investigation budget reached" — never silently truncate |

No investigation loop is allowed to run without one of these three conditions being checked. This is the single most important reliability guarantee in the system.

---

## 7. API Contract (SENTINEL API)

| Method | Path | Purpose | Response shape (key fields) |
|---|---|---|---|
| `POST` | `/investigate` | Start a new investigation from a natural language query | `session_id`, `status` |
| `GET` | `/session/{id}/graph` | Poll the live Evidence Graph for a running or completed session | `nodes[]` (id, status, confidence_delta, reasoning), `current_confidence` |
| `GET` | `/session/{id}/report` | Retrieve the finished SOC + executive report | `soc_report`, `executive_summary`, `timeline[]`, `mitre_mapping[]` |
| `POST` | `/redteam/inject` | Trigger a scenario injection (demo mechanism) | `scenario_id`, `injected_at`, `document_count` |
| `GET` | `/healthz` | Liveness check | `status: "ok"` |

The frontend never talks to ADK, MCP, or Elasticsearch directly — everything routes through this API. That boundary is what keeps the demo's failure surface small: if something breaks mid-demo, there is exactly one service to check first.

---

## 8. MCP Server — Tool Schemas

Every tool is a typed Pydantic contract on both sides — the LLM receives a schema, not a free-text instruction to "query Elasticsearch."

| Tool | Input | Output |
|---|---|---|
| `search_logs` | `query: str`, `time_range: TimeRange`, `filters: dict` | `hits: list[LogEvent]`, `total: int` |
| `lookup_ip` | `ip: str` | `reputation_score: float`, `known_tags: list[str]` |
| `find_failed_logins` | `account: str`, `time_range: TimeRange` | `attempts: list[AuthEvent]` |
| `find_related_hosts` | `account: str`, `since: datetime` | `hosts: list[HostConnection]` |
| `lookup_user` | `username: str` | `baseline: UserBaseline`, `recent_activity: list[Event]` |
| `timeline` | `event_ids: list[str]` | `ordered_events: list[TimelineEntry]` |
| `mitre_mapping` | `behavior_description: str` | `tactic: str`, `technique: str`, `technique_id: str` |
| `risk_score` | `evidence_graph: EvidenceGraph` | `score: float`, `rationale: str` |
| `summarize_incident` | `evidence_graph: EvidenceGraph`, `audience: Literal["soc","executive"]` | `summary_text: str` |

This is the artifact a judge should be able to inspect independently to verify "real MCP" versus "function calling with an MCP label on it" — the schemas exist as a standalone, testable contract, not as inline prompt text.

---

## 9. Docker Compose Topology

```yaml
# abridged — full file lives at docker-compose.yml
services:
  api:
    build: ./api
    depends_on: [mcp_server, ollama, elasticsearch]
    healthcheck: {test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]}
    ports: ["8000:8000"]

  mcp_server:
    build: ./mcp_server
    depends_on: [elasticsearch]
    healthcheck: {test: ["CMD", "curl", "-f", "http://localhost:8100/healthz"]}

  ollama:
    image: ollama/ollama
    volumes: ["ollama_data:/root/.ollama"]
    healthcheck: {test: ["CMD", "curl", "-f", "http://localhost:11434"]}

  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.x
    environment: ["discovery.type=single-node", "xpack.security.enabled=false"]
    volumes: ["es_data:/usr/share/elasticsearch/data"]
    healthcheck: {test: ["CMD", "curl", "-f", "http://localhost:9200"]}

  redteam_agent:
    build: ./redteam_agent
    depends_on: [elasticsearch]

networks:
  default:
    name: sentinel_net
```

All inter-service traffic stays on the internal Docker network. Only `api` (and, for demo convenience, `redteam_agent`'s trigger endpoint) is exposed to the host — Elasticsearch and Ollama are never reachable from outside the compose network. That's the actual security boundary, not a formality: nothing outside SENTINEL's own API can see raw log data or issue model completions directly.

---

## 10. Failure Modes and Handling

| Failure | Detection | Behavior |
|---|---|---|
| Gemma returns an unparseable judgment | Schema validation fails on the yes/no/unclear response | Treated as "unclear," logged, investigation continues to next available edge or halts if none |
| Elasticsearch query times out | MCP server request timeout | Tool result marked `unavailable`, node judged "unclear," never silently retried in an infinite loop |
| Tool-call budget exhausted mid-investigation | Counter checked every loop iteration | Halt, report partial findings explicitly labeled as incomplete |
| Red team injection fires while an investigation is mid-run | Session isolation via `session_id` scoping on all Elasticsearch queries | Each investigation only sees data present at its own query time — no cross-session contamination |

---

## 11. Configuration

| Variable | Purpose |
|---|---|
| `OLLAMA_MODEL` | Model tag served by Ollama (`gemma3:4b` in dev) |
| `CONFIDENCE_THRESHOLD` | Halt condition, default `0.75` |
| `MAX_TOOL_CALLS` | Per-session budget, default `12` |
| `ELASTICSEARCH_URL` | Internal service URL (compose DNS name, not exposed externally) |
| `MCP_SERVER_URL` | Internal service URL for the ADK agents' MCP toolset config |
| `LOG_LEVEL` | Structured logging verbosity |

No secrets are hardcoded anywhere in the repo — `.env.example` documents every variable with a placeholder, `.env` is gitignored.

---

## 12. Deployment Topology

- **Target:** single cloud VM (AWS EC2 `t3.large` or equivalent OCI shape — Ollama serving Gemma 3 4B is the resource floor for sizing)
- **Reverse proxy:** a lightweight proxy (Caddy or nginx) terminates TLS and forwards to the `api` service only
- **Process:** `docker-compose up -d` brings up the full stack; health checks gate readiness before the demo begins
- **Observability:** structured JSON logs from every service, `/healthz` on each, aggregated to stdout for `docker-compose logs -f` during the live demo as a fallback if the UI has an issue

---

## 13. Tech Stack Reference

| Layer | Choice |
|---|---|
| Agent orchestration | Google ADK (Python) |
| Tool protocol | MCP (Model Context Protocol) |
| Model serving | Ollama, Gemma 3 4B (dev) → 12B (stretch) |
| API framework | FastAPI |
| Log/evidence store | Elasticsearch 8.x |
| Containerization | Docker, Docker Compose |
| Deployment target | AWS EC2 or OCI VM |
| Validation | Pydantic throughout — API, MCP tool schemas, agent contracts |

---

*This document is the build reference. When a design decision here and a decision in `SENTINEL_PRD.md` disagree, this document wins for implementation detail — the PRD wins for scope and intent.*
