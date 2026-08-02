# SENTINEL
### Product Requirements Document — Autonomous SOC Investigation Agent

**Version:** 0.1 (Hackathon Build)
**Status:** Draft for build kickoff

---

## 1. The Story Before the Spec

It's 3 a.m. Somewhere on a rack of servers nobody's watching closely enough, an SSH brute force attempt succeeds on its 214th try. Nothing alarms yet — it's just one green line in a log stream, indistinguishable from ten thousand other green lines. By 9 a.m., a junior analyst finally opens the dashboard, sees a spike, and starts the slow, manual work every SOC analyst knows too well: write an Elasticsearch query, read the results, form a hunch, write another query, pivot, check MITRE ATT&CK, pivot again, and eventually — hours later — either clear it as noise or escalate it as a real incident.

That gap between 3 a.m. and the moment a human actually understands what happened is where damage gets done. Not because the evidence wasn't there. Because nobody with the right questions was looking at the right time.

**SENTINEL is built to close that gap.** Not by summarizing logs faster. By investigating them the way a sharp analyst would — asking itself "what should I check next" after every answer, the same way a striker who's actually reading the field doesn't stop moving the instant the ball arrives. It sees where the next opening is before it's obvious, and it doesn't stop pursuing a lead just because the first search came back clean.

This document specifies what we're building, why each piece exists, and how it comes together into something a room full of judges — and more importantly, a real SOC team — would trust.

---

## 2. Problem Statement

Security teams are drowning in telemetry and starved for judgment. The bottleneck was never data volume — it's the human time required to turn raw events into a decision. Existing "AI for SOC" tools solve the wrong layer of this problem: they translate natural language into Elasticsearch DSL and stop there, leaving the analyst to do all the actual investigative thinking anyway. That's a faster typist, not a smarter teammate.

The real cost isn't query-writing time. It's the chain of follow-up questions a human has to manually think of and manually execute — *did the login succeed, did privileges change, did anything move laterally, is this pattern known, how confident should I be, who do I tell and how do I explain it to them.*

## 3. Vision

An autonomous Tier-1 SOC analyst that investigates before it answers — one that treats every result as a new question rather than a final answer, keeps investigating until it runs out of leads or reaches real confidence, and then hands a human a complete, evidence-backed case file: what happened, how sure we are, what's still unknown, and what to do next.

Not a chatbot in front of a search index. A colleague that works the night shift.

## 4. Goals & Non-Goals

**Goals**
- Autonomously chain multiple investigative steps from a single question, without the human specifying each pivot
- Make every conclusion traceable to specific evidence, with an explicit confidence score and explicit unknowns
- Map findings to MITRE ATT&CK automatically
- Produce two audiences' worth of output from one investigation: a technical SOC report and a jargon-free executive summary
- Run fully containerized, on a real cloud VM, with no local-only escape hatch
- Be demonstrably *not* scripted — capable of investigating a scenario it has never seen before, live

**Non-Goals (for this build)**
- Not a SIEM replacement — SENTINEL sits on top of Elasticsearch, it doesn't reinvent log storage or ingestion pipelines
- Not a remediation/response system — it recommends next actions, it does not execute them (no auto-blocking, no auto-isolation) in v1
- Not multi-tenant or role-based-access-controlled in v1 — single SOC context for the hackathon build
- Not Kubernetes-orchestrated — Docker Compose on a single cloud VM is the deployment target; Kubernetes is an explicitly deferred stretch goal, not a requirement

## 5. Target User

**Primary:** A Tier-1/Tier-2 SOC analyst who currently spends the bulk of their shift on repetitive pivot-and-correlate work rather than judgment calls.

**Secondary:** A SOC manager who needs an incident explained in two sentences, not a query log.

**Judging context:** A technically deep evaluator — cloud infrastructure and Google developer ecosystem background — who will assess this less as "does the demo look cool" and more as "is this actually engineered correctly." That shapes several requirements below as much as the end user does.

## 6. Core Design Principles

**The first search is never the final answer.** Every result either raises confidence or opens a new branch to check. An investigation only ends when the evidence runs out or confidence crosses a defined threshold — never after a single query.

**Two ways of thinking, borrowed deliberately:**

- *Meta Vision* — before deciding the next move, see the whole field. SENTINEL maintains a live, visible **Evidence Graph**: every hypothesis it's tracking, every confidence score, every open branch, updated in real time as it investigates. The user watches the picture assemble, not just the conclusion.
- *The long game* — real intelligence isn't improvising from nothing each turn, it's operating from a plan laid several moves ahead. SENTINEL's reasoning runs inside a bounded **attack-graph skeleton** (a MITRE-tactic state machine), not open-ended free association. This is what makes a small local model safe to demo live — its job at each step is narrow and checkable ("does this evidence satisfy this transition"), not "plan an entire investigation from a blank page."

**Never hallucinate a conclusion.** If evidence is weak or absent, SENTINEL says so explicitly. "I don't have enough evidence" is a valid, first-class output — not a failure state to hide.

## 7. System Architecture

SENTINEL runs as a set of containerized services on a single cloud VM (AWS EC2 or OCI), orchestrated with Docker Compose.

```
┌─────────────────────────────────────────────────────────────┐
│  Cloud VM (EC2 / OCI) — Docker Compose network               │
│                                                                │
│   ┌────────────────────┐        ┌────────────────────┐      │
│   │  ADK agent app      │◄──────►│  MCP tool server     │      │
│   │  multi-agent         │        │  wraps Elasticsearch│      │
│   │  orchestration        │        │  as callable tools   │      │
│   └─────────┬──────────┘        └─────────┬──────────┘      │
│             │                              │                  │
│             ▼                              ▼                  │
│   ┌────────────────────┐        ┌────────────────────┐      │
│   │  Ollama + Gemma      │        │  Elasticsearch        │      │
│   │  local model serving │        │  logs + evidence store│      │
│   └────────────────────┘        └─────────┬──────────┘      │
│                                              ▲                 │
└──────────────────────────────────────────────┼─────────────────┘
                                                 │
                                      ┌────────────────────┐
                                      │  Red team agent       │
                                      │  injects live scenario│
                                      │  (demo trigger)        │
                                      └────────────────────┘
```

**Why each piece is there, not just what it is:**

| Component | Choice | Why |
|---|---|---|
| Agent orchestration | Google ADK, multi-agent | Native session/state management and first-class MCP toolset support — the investigation logic isn't a hand-rolled loop, it's composed sub-agents with a defined contract |
| Tool access | Real MCP server, not inline function calling | Protocol-level interoperability — the same Elasticsearch tool server could be reused by any MCP-compatible client, not locked to this app |
| Model | Gemma 3 (4B for dev, 12B path later), served via Ollama | Local, offline-capable inference — relevant for SOC environments with strict data residency, and avoids per-token API cost during heavy investigative loops |
| Reasoning structure | Deterministic MITRE attack-graph skeleton + LLM edge evaluation | Keeps a small model reliable — its task per step is a bounded yes/no/unclear judgment, not open-ended planning |
| Evidence store | Elasticsearch | Industry-standard SOC log backend; treated strictly as a tool the agent calls, never queried by hand-built HTTP from the LLM |
| Demo mechanism | Deterministic red team agent (no LLM) | Lets a judge trigger a genuinely unscripted, never-seen-before scenario live, without depending on a second LLM to be reliable under demo pressure |

## 8. Agent Design

**Root Orchestrator Agent (ADK)** — receives the analyst's question, initializes an investigation session, and delegates to sub-agents based on the current state of the attack graph.

**Attack-Graph Router** — holds the MITRE tactic state machine (Initial Access → Execution → Persistence → Privilege Escalation → Defense Evasion → Discovery → Lateral Movement → Exfiltration → Impact). At each state, it defines the specific evidence condition required to advance to the next state.

**Investigation Agent** — executes MCP tool calls (via the MCP server) to gather evidence for the current attack-graph edge, and asks the model a single, narrow, checkable question: does this evidence satisfy this transition — yes, no, or unclear.

**Enrichment Agent** — handles side-lookups that support but don't drive the main chain: IP reputation, user history, related-host discovery.

**Reporting Agent** — once the investigation halts (confidence threshold met or graph exhausted), assembles the Threat Story, timeline, MITRE mapping, and generates both the SOC-technical report and the jargon-free executive summary from the same evidence set.

**Confidence Engine** — not a separate agent, but a running score maintained across the whole session: each satisfied graph edge adds weighted confidence, each "unclear" or contradicted edge subtracts it, and the investigation halts when confidence crosses threshold, the graph is exhausted, or a hard tool-call budget is hit (explicit stop conditions — no open-ended loops, ever).

## 9. Functional Requirements

| # | Feature | Description |
|---|---|---|
| F1 | Investigation Mode | Chains multiple tool calls autonomously from one question until confidence is high or evidence runs out |
| F2 | Evidence Graph (live) | Real-time visual map of hypotheses, confidence, and open branches as the investigation runs |
| F3 | Threat Story | Converts raw evidence into a chronological, human-readable attack narrative |
| F4 | Confidence Engine | Every conclusion carries a confidence %, supporting reasoning, and explicit unknowns |
| F5 | MITRE ATT&CK Mapping | Automatic tactic/technique tagging for every stage of a confirmed incident |
| F6 | Incident Timeline | Structured, time-ordered view of the full attack chain |
| F7 | Root Cause Discovery | Attempts to identify initial access vector and full kill-chain progression |
| F8 | Executive Summary | Plain-language report for non-technical stakeholders |
| F9 | SOC Summary | Full technical report with evidence citations for analysts |
| F10 | Threat Prioritization | Ranks concurrent findings by risk when multiple threads are open |
| F11 | Unknown Detection | Explicitly states when evidence is insufficient rather than guessing |
| F12 | Autonomous Tool Calling | Model decides when to query, when to stop, and when evidence is insufficient — within the bounded graph |
| F13 | Red Team Demo Mode | Judge-triggerable, deterministic live scenario injection for unscripted demonstration |

## 10. Tool Contract (MCP Server)

| Tool | Purpose |
|---|---|
| `search_logs` | General evidence retrieval against Elasticsearch |
| `lookup_ip` | Reputation and history for a given IP |
| `find_failed_logins` | Surfaces authentication failure clusters |
| `find_related_hosts` | Discovers hosts connected to a suspicious entity |
| `lookup_user` | Account history and behavioral baseline |
| `timeline` | Assembles a time-ordered evidence sequence |
| `mitre_mapping` | Maps a described behavior to ATT&CK tactic/technique |
| `risk_score` | Computes a weighted risk value for a finding |
| `summarize_incident` | Produces the final structured report payload |

Every tool is exposed through the MCP server with a typed schema (Pydantic models on the server side) — the LLM never constructs a raw Elasticsearch query by hand.

## 11. Non-Functional Requirements

- **Reliability:** every investigation has a hard stop condition (confidence threshold, graph exhaustion, or tool-call budget) — no unbounded loops
- **Explainability:** every conclusion is traceable to the specific evidence and graph edge that produced it
- **Security:** MCP server validates and sanitizes all tool inputs; no direct model-to-Elasticsearch path
- **Deployability:** entire system stands up via `docker-compose up` on a fresh cloud VM with documented environment variables — no manual local-only steps
- **Observability:** structured logging across all services; health-check endpoints on every container

## 12. User Experience Walkthrough

> **Analyst:** "What suspicious activity happened overnight?"
>
> **SENTINEL** opens an investigation session. The Evidence Graph appears, empty. First tool call: `search_logs` for anomalous auth activity in the last 12 hours. A brute-force cluster surfaces against host `db-prod-03`. Confidence: 22%, marked "unconfirmed — pattern only."
>
> The graph advances. SENTINEL asks itself the router's next question: *did any of these attempts succeed?* Calls `find_failed_logins` cross-referenced against successful auth. One match. Confidence: 51%, node added: "credential compromise likely."
>
> It doesn't stop. Next question: *privilege escalation after that login?* Calls `search_logs` scoped to the compromised account. Finds a sudo escalation three minutes later. Confidence: 78%.
>
> Next: *lateral movement?* `find_related_hosts` surfaces an outbound connection to a second host with the same account. Confidence: 91% — threshold met. Investigation halts.
>
> SENTINEL hands back a Threat Story with a full timeline, MITRE mapping (Initial Access → Credential Access → Privilege Escalation → Lateral Movement), a SOC-technical report, and a two-sentence executive summary — all from one question, zero manual pivots.

## 13. The Demo (This Is the Part Judges Remember)

A live, three-act demonstration designed specifically to prove this isn't scripted:

1. **Baseline investigation** — a judge asks SENTINEL a real question against pre-seeded historical data. The Evidence Graph builds live on screen.
2. **The unscripted trigger** — a judge (not the team) clicks a button that fires the Red Team Agent, injecting a genuinely new attack sequence into Elasticsearch in real time. Nobody on the team knows exactly which variant fires.
3. **Live investigation of the unknown** — SENTINEL investigates the scenario it has never seen, live, producing a full report, timeline, and MITRE mapping in front of the room.

This is the single feature that separates SENTINEL from every other "NL-to-Elasticsearch" hackathon entry: agent-vs-agent theatre, not a rehearsed screen recording.

## 14. Success Metrics (Mapped to Judging Criteria)

| Criterion | How SENTINEL demonstrates it |
|---|---|
| Innovation | Autonomous, graph-bounded multi-step investigation vs. single-shot NL-to-query tools; live red-team-triggered demo |
| Technical execution | Real MCP protocol implementation, ADK multi-agent composition, containerized cloud deployment |
| Real-world impact | Directly reduces analyst pivot-and-correlate time; dual-audience reporting (SOC + executive) |
| Depth of domain understanding | MITRE-aligned reasoning structure, explicit confidence and unknown-handling, no hallucinated conclusions |
| Presentation quality | Live, unscripted investigation of a judge-triggered scenario |

## 15. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Small local model unreliable at open-ended planning | Bound reasoning to attack-graph edge evaluation, not free-form planning |
| Empty index makes the demo look hollow | Red team agent seeds coherent, realistic attack data on demand |
| Investigation loop never terminates | Hard stop conditions: confidence threshold, graph exhaustion, tool-call budget |
| "MCP" mistaken for a thin function-calling wrapper | Real MCP server with typed tool schemas, verifiable independently of the agent app |
| Scope too large for build window | MVP locks to one hardcoded attack path end-to-end before generalizing |

## 16. Build Roadmap

**Phase 1 — Narrow slice, end to end.** One hardcoded attack path (brute force → privilege escalation → lateral movement) working through the full chain: ADK agent → MCP server → Elasticsearch → Ollama/Gemma → report output.

**Phase 2 — Make it visible.** Live Evidence Graph rendering, confidence scoring, red team injector built for that same path.

**Phase 3 — Make it real.** Full containerization, cloud VM deployment, health checks, second and third attack paths for generalization.

**Phase 4 — Make it land.** Executive/SOC report polish, demo script rehearsal, judge Q&A prep on the architecture decisions in Section 7.

Build in that order. A working narrow slice beats a broken ambitious one — the live moment is what gets remembered, not the stack list.

## 17. Open Questions

- Exact confidence-weighting formula per attack-graph edge — needs calibration against seeded scenarios before demo day
- Whether Gemma 3 12B is worth the latency cost live, or stays a documented "next step" rather than the demo model
- Scope of the Red Team Agent's scenario library — how many distinct injectable attack paths are needed to credibly claim "unscripted"

---

*This document is the build contract for the hackathon window. Anything not listed here is explicitly out of scope for v1 — resist the urge to add "just one more feature" mid-build.*
