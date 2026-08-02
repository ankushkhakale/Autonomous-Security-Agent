# SENTINEL — Build Tasks

**Status:** Final v1.0 — build reference for the hackathon window
**Companion to:** `SENTINEL_PRD.md`, `ARCHITECTURE.md`, `SENTINEL_DESIGN.md`

## How This List Works

Every task below ends with something you can actually run and point at — not "wrote some code," but "here's the command, here's what happens when I run it, here's what I'd show a teammate right now." That's deliberate. The single biggest risk in a hackathon isn't running out of features — it's discovering at hour 20 that the pieces don't actually fit together. Building in thin, always-working vertical slices means that risk shows up at hour 2, not hour 20, when you can still do something about it.

Work top to bottom. Don't start Milestone 3 with Milestone 1 half-finished — a smaller thing that fully works beats a larger thing that mostly does.

Each task has a **Definition of Done** — a concrete check, not a feeling. If you can't do that check, the task isn't done yet, no matter how much code exists.

---

## Milestone 0 — Skeleton That Boots

The goal here isn't functionality. It's proving the whole system can start up together before any real logic exists.

### T0.1 — Docker Compose skeleton with health checks
Build empty (or near-empty) containers for every planned service — `api`, `mcp_server`, `ollama`, `elasticsearch`, `redteam_agent` — each with a `/healthz` endpoint that returns `{"status": "ok"}`.

**Definition of Done:** `docker-compose up` brings up all five services, and `curl localhost:8000/healthz` (and equivalents) all return healthy. Nothing else works yet — that's fine.

### T0.2 — Elasticsearch seeded with sample data
Load a small, realistic static dataset into Elasticsearch — a few days of plausible auth/network logs, including one buried brute-force pattern.

**Definition of Done:** a raw `curl` against Elasticsearch's search endpoint returns real seeded documents matching a simple query.

---

## Milestone 1 — Prove the Two Hard Dependencies Work in Isolation

Before wiring agents, prove Ollama and the MCP layer each work standalone. If either is going to be flaky, you want to know now, not inside a multi-step agent loop later.

### T1.1 — MCP server with one working tool
Implement `search_logs` only, backed by the real Elasticsearch instance from T0.2, exposed through a real MCP server.

**Definition of Done:** an MCP client (a simple test script is fine) calls `search_logs` and gets back real, typed results from Elasticsearch — not mocked data.

### T1.2 — Gemma answering a single prompt
Get Ollama serving Gemma 3 4B in its container, reachable, and returning a real completion.

**Definition of Done:** `curl` a prompt to Ollama's API and get a coherent Gemma response back, from inside the Docker network.

### T1.3 — One end-to-end round trip, no agent framework yet
A minimal FastAPI endpoint that takes a question, sends it straight to Gemma, returns the raw answer. No tools, no graph, no ADK — just proving the wiring.

**Definition of Done:** `POST /investigate {"query": "hello"}` returns a real Gemma-generated response over HTTP, through the full container stack.

---

## Milestone 2 — One Hardcoded Attack Path, Fully Reasoned

This is the milestone that matters most. Everything after this is generalization and polish — this is where you prove the core idea actually works.

### T2.1 — Attack-graph definition for one path
Write the YAML graph for brute force → auth success → privilege escalation → lateral movement, per the schema in `ARCHITECTURE.md` §5.

**Definition of Done:** the YAML file parses cleanly into a Python object with all four nodes, weights, and transitions intact.

### T2.2 — Deterministic router walk (no LLM yet)
Build the router logic that walks the graph node to node, using **hardcoded true/false answers** in place of real evidence evaluation, just to prove the state machine itself is correct.

**Definition of Done:** running the router against a fake "all yes" input walks all four nodes to completion and halts correctly at the terminal node; a fake "no at node 2" input halts early at node 2, not further.

### T2.3 — Real evidence evaluation replaces the hardcoded answers
Wire the Investigation Agent to actually call `search_logs` for each node's evidence requirement and ask Gemma the narrow yes/no/unclear question.

**Definition of Done:** run a real investigation against the seeded Elasticsearch data from T0.2 and get a real walk through the graph, driven by real tool results and real model judgments — not test stubs anywhere in the path.

### T2.4 — Confidence engine and stop conditions
Implement the scoring formula and all three stop conditions from `ARCHITECTURE.md` §6.

**Definition of Done:** an investigation halts on its own — no manual intervention — and reports a final confidence score, either because it hit threshold, exhausted the graph, or hit the tool-call budget. Test all three conditions individually.

---

## Milestone 3 — Real ADK Multi-Agent Wiring

Milestone 2 proved the reasoning works. This milestone proves it's built the way the architecture doc says it is — as composed ADK agents with a real MCP toolset, not a custom loop wearing an ADK label.

### T3.1 — Root orchestrator agent
Wrap the Milestone 2 logic behind a real ADK root agent that owns session lifecycle.

**Definition of Done:** starting a session through the ADK root agent produces the identical investigation result as the raw T2.4 version — same evidence, same confidence — just now flowing through ADK's session/state machinery.

### T3.2 — Investigation and Enrichment agents as real sub-agents
Split the investigation logic and the side-lookup logic into two distinct ADK sub-agents, each with its own MCP toolset binding.

**Definition of Done:** you can point at the running system and show two separate agent definitions in code, each independently invocable, both contributing to one session's evidence graph.

### T3.3 — Full loop through the real multi-agent stack
Confirm the entire Milestone 2 investigation now runs end to end through ADK, not the earlier scaffolding.

**Definition of Done:** `POST /investigate` with a real analyst question produces a complete, correctly-halted investigation, entirely through the ADK agent graph.

---

## Milestone 4 — Make the Investigation Visible

An investigation that only shows up as a final JSON blob undersells everything you just built. This is where `SENTINEL_DESIGN.md` stops being a document and starts being screens — and it's worth building in the order the design doc itself recommends: tokens and the two most-reused components first, everything else after.

### T4.1 — Evidence Graph exposed live
Expose `GET /session/{id}/graph`, updated as each node is evaluated, not only at the end.

**Definition of Done:** poll that endpoint mid-investigation and watch new nodes appear with their confidence deltas before the investigation finishes.

### T4.2 — Design tokens and the two core components
Implement `SENTINEL_DESIGN.md`'s color, typography, and spacing tokens as CSS variables, then build `evidence-node` and `confidence-bar` first — per the design doc's own Iteration Guide, everything else in the UI references these two.

**Definition of Done:** a static style-guide page renders the full confidence ramp (gray to amber to green) on a `confidence-bar`, and one `evidence-node` in each state (pending, evaluating, confirmed, ruled-out), matching the tokens in `SENTINEL_DESIGN.md` exactly — no ad hoc hex values in the component code.

### T4.3 — Live frontend on the console layout
Build the two-column console (`SENTINEL_DESIGN.md` Layout section) — Evidence Graph canvas left, live detail panel right, `session-status-bar` fixed at top — polling T4.1's endpoint and rendering with T4.2's components.

**Definition of Done:** start an investigation from the browser and visibly watch the graph build, node by node, in the actual SENTINEL visual system, without refreshing the page.

### T4.4 — Threat Story and timeline
Generate a readable, chronological narrative from a completed evidence graph, rendered with the `timeline-entry` component.

**Definition of Done:** a finished investigation produces a plain-English timeline a non-engineer could follow, styled consistently with the console, not just a list of tool call results.

---

## Milestone 5 — Reporting

### T5.1 — SOC technical report
Reporting Agent produces a full, evidence-cited technical report from a finished session.

**Definition of Done:** `GET /session/{id}/report` returns a report where every claim references the specific evidence node that supports it.

### T5.2 — Executive summary
Same evidence, second prompt/agent path, jargon-free two-to-three sentence output.

**Definition of Done:** hand the executive summary to someone with no security background and they can correctly state what happened and how bad it is.

### T5.3 — MITRE mapping attached
Confirm every graph node's `mitre_tactic`/`mitre_technique` metadata flows through into the final report, rendered as `mitre-tag` chips.

**Definition of Done:** the SOC report lists the correct ATT&CK tactic chain for the investigated path, each shown as a bracketed `[T-code]` tag matching the graph definition.

### T5.4 — Report view with SOC/Executive toggle
Build the report screen using `report-tab` / `report-tab-active` per `SENTINEL_DESIGN.md`.

**Definition of Done:** switching the tab swaps between the two report formats instantly, same session, no reload.

---

## Milestone 6 — The Red Team Demo Mechanism

This is the differentiator from the PRD. Build it deliberately, not as an afterthought.

### T6.1 — Deterministic injector for the one existing path
A script/service that writes a realistic, coherent log sequence into Elasticsearch matching the brute-force-lateral-movement scenario, on demand.

**Definition of Done:** hit `POST /redteam/inject`, then immediately run `/investigate` — SENTINEL finds and correctly investigates the just-injected scenario with no manual data prep.

### T6.2 — Second and third attack paths
Add at least two more graph definitions (e.g., phishing to malware execution to persistence, or insider data exfiltration) plus matching injector scenarios.

**Definition of Done:** three distinct injectable scenarios exist, each producing a correctly different investigation path and MITRE mapping.

### T6.3 — One-click judge trigger
Wire a `button-danger` (per `SENTINEL_DESIGN.md` — reserved exclusively for this action) in the primary nav that fires a *random* one of the available scenarios — not team-selected — and immediately starts an investigation.

**Definition of Done:** a judge (or anyone unfamiliar with the system) can click one button and watch a full, unscripted investigation run start to finish.

---

## Milestone 7 — Deployment and Hardening

### T7.1 — Production-shaped Dockerfiles
Multi-stage builds, non-root users, explicit resource limits in compose.

**Definition of Done:** `docker inspect` on each running container shows a non-root user, and `docker-compose.yml` has memory/CPU limits set — not left to defaults.

### T7.2 — Live cloud deployment
Full stack running on an actual EC2 or OCI VM, reachable by URL.

**Definition of Done:** you can run the entire three-act demo from a phone on a different network, hitting the real deployed URL — not localhost.

### T7.3 — Logging and health checks across all services
Structured JSON logs, `/healthz` on every service.

**Definition of Done:** `docker-compose logs -f` during a live run shows a clean, readable structured trace of an entire investigation — this is your fallback narration if the UI ever hiccups mid-demo.

---

## Milestone 8 — Demo Readiness

### T8.1 — Full dry run of the three-act demo
Baseline query → judge-triggered injection → live unscripted investigation, rehearsed start to finish on the deployed instance.

**Definition of Done:** the whole sequence runs clean, twice in a row, with no manual intervention between acts.

### T8.2 — Architecture Q&A prep
Written talking points for the three questions in `SENTINEL_PRD.md` §7 (why Gemma, why ADK, why MCP) plus a walk-through of `ARCHITECTURE.md` §3's sequence diagram.

**Definition of Done:** any team member can answer "why MCP instead of native function calling" correctly without looking it up.

### T8.3 — Buffer pass
Whatever broke during T8.1's dry runs, fixed here. Nothing new added.

**Definition of Done:** two more full dry runs, clean.

---

## Cut Line

If time runs out, the cut line is **after Milestone 6**. A system that reliably investigates one real, unscripted, judge-triggered scenario and reports on it well — even with T4.2's style-guide-level polish rather than a fully realized console — beats a system with five features and no working demo path.

If time is even tighter than that, Milestone 4 can degrade to plain, unstyled HTML polling the graph endpoint (visible, just not on-brand) before it's ever cut entirely — the live graph itself is closer to load-bearing for the demo than its final visual polish is.

---

*This is the finalized task list for the build window. Scope changes from here happen by crossing a task out, not by quietly adding a new one mid-build.*
