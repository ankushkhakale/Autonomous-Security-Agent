"""
SENTINEL Investigation Router
Full REST API covering:
  POST /investigate               — start investigation (async background task)
  GET  /session/{id}              — live session status + metrics
  GET  /session/{id}/graph        — live evidence graph (grows as investigation runs)
  GET  /session/{id}/report       — SOC + executive reports (after COMPLETED)
  GET  /session/{id}/timeline     — ordered timeline of events from evidence graph
  GET  /session/{id}/suggestions  — AI-generated prevention suggestions
  GET  /logs                      — recent raw logs from Elasticsearch via MCP
"""
import asyncio
import logging
import os
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agents.root_agent import RootAgent
from models.evidence_graph import EvidenceGraph
from models.session import InvestigationSession, InvestigationStatus, SessionReports
from services.llm import generate_completion

router = APIRouter()
logger = logging.getLogger("api")

MCP_URL = "http://mcp_server:8100"

# In-memory session store (keyed by session_id)
_sessions: Dict[str, InvestigationSession] = {}


# ── Request / Response models ─────────────────────────────────────────────────

class InvestigationRequest(BaseModel):
    query: str = "Analyze recent log activity for signs of brute-force login, lateral movement, or insider threat."
    scenario: Optional[str] = None  # Optional: hint which graph to use


class InvestigationResponse(BaseModel):
    response: str
    session_id: str


class TimelineEvent(BaseModel):
    timestamp: str
    node_id: str
    node_label: str
    tactic: str
    technique: str
    decision: str
    confidence: float
    reasoning: str


class SuggestionsResponse(BaseModel):
    session_id: str
    suggestions: List[str]


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _fetch_logs_from_mcp(query: str = "*", limit: int = 200) -> tuple[List[Dict[str, Any]], int]:
    """Call MCP search_logs. Returns (hits, total)."""
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(
                f"{MCP_URL}/tools/search_logs",
                json={"query": query},
                timeout=15.0,
            )
            if r.status_code == 200:
                data = r.json()
                import json as _json
                text = data.get("text", "{}")
                parsed = _json.loads(text)
                hits = parsed.get("hits", [])
                total = parsed.get("total", len(hits))
                return hits, total
    except Exception as e:
        logger.warning(f"MCP log fetch failed: {e}")
    return [], 0


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/investigate", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    """Start a new investigation in the background and return session ID immediately."""
    logger.info(f"Investigation request: {request.query} (scenario hint: {request.scenario})")
    session = InvestigationSession(query=request.query)
    _sessions[session.session_id] = session

    root_agent = RootAgent(scenario=request.scenario)
    asyncio.create_task(root_agent.run_investigation(request.query, session))

    return InvestigationResponse(
        response="Investigation started.",
        session_id=session.session_id,
    )


# NOTE: more-specific sub-routes MUST be declared before /{session_id}

@router.get("/session/{session_id}/report", response_model=SessionReports)
async def get_report(session_id: str):
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    return session.reports


@router.get("/session/{session_id}/graph", response_model=EvidenceGraph)
async def get_graph(session_id: str):
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    return session.evidence_graph or EvidenceGraph(session_id=session_id)


@router.get("/session/{session_id}/timeline", response_model=List[TimelineEvent])
async def get_timeline(session_id: str):
    """Return an ordered timeline of evidence events from the investigation."""
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")

    graph = session.evidence_graph
    if not graph or not graph.nodes:
        return []

    events = []
    for node in graph.nodes:
        an = node.attack_node
        events.append(TimelineEvent(
            timestamp=node.timestamp.isoformat(),
            node_id=node.attack_node_id,
            node_label=node.attack_node_id.replace("_", " ").title(),
            tactic=an.mitre_tactic if an else "Unknown",
            technique=an.mitre_technique if an else "Unknown",
            decision=node.decision.value if hasattr(node.decision, 'value') else str(node.decision),
            confidence=node.confidence_contribution,
            reasoning=node.decision_reasoning or node.evidence_summary,
        ))
    return sorted(events, key=lambda e: e.timestamp)


@router.get("/session/{session_id}/suggestions", response_model=SuggestionsResponse)
async def get_suggestions(session_id: str):
    """Use Gemma to generate prevention suggestions based on confirmed attack steps."""
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")

    graph = session.evidence_graph
    if not graph or not graph.nodes:
        return SuggestionsResponse(session_id=session_id, suggestions=[
            "Run an investigation first to generate suggestions."
        ])

    # Build context from confirmed nodes
    confirmed = [n for n in graph.nodes if n.decision.value == "YES"]
    if not confirmed:
        unclear = [n for n in graph.nodes if n.decision.value == "UNCLEAR"]
        if unclear:
            return SuggestionsResponse(session_id=session_id, suggestions=[
                "Investigation returned unclear results. Ensure log ingestion is working correctly.",
                "Consider increasing the log retention window in Elasticsearch.",
                "Review your SIEM alert thresholds — some events may be below the detection threshold.",
                "Enable verbose logging for authentication and network events.",
                "Run the investigation again after injecting fresh scenario logs.",
            ])
        return SuggestionsResponse(session_id=session_id, suggestions=[
            "No confirmed attack steps found — system appears clean.",
            "Continue monitoring for anomalous authentication patterns.",
            "Ensure all endpoints are enrolled in your EDR platform.",
        ])

    attack_summary = "\n".join([
        f"- {n.attack_node_id.replace('_', ' ').title()}: "
        f"{n.attack_node.mitre_tactic} [{n.attack_node.mitre_technique}]"
        for n in confirmed
    ])

    prompt = (
        f"You are a cybersecurity expert. The following attack steps were confirmed "
        f"in a real security incident:\n{attack_summary}\n\n"
        f"Provide exactly 5 concrete, actionable prevention recommendations to prevent this specific "
        f"attack from happening again. Number each one 1-5. "
        f"Be specific — include tool names, configuration changes, or security controls. "
        f"Do not be generic. Each recommendation should directly address one of the confirmed attack steps."
    )

    try:
        response = await generate_completion(prompt, max_tokens=450)
        # Parse numbered list
        lines = [ln.strip() for ln in response.splitlines() if ln.strip()]
        suggestions = [ln for ln in lines if ln and ln[0].isdigit()]
        if len(suggestions) < 2:
            # Fallback: just split by lines
            suggestions = [ln for ln in lines if len(ln) > 20][:5]
    except Exception as e:
        logger.error(f"Suggestions LLM call failed: {e}")
        # Deterministic fallback based on confirmed nodes
        suggestions = _fallback_suggestions(confirmed)

    return SuggestionsResponse(session_id=session_id, suggestions=suggestions)


def _fallback_suggestions(confirmed_nodes) -> List[str]:
    """Generate deterministic suggestions without LLM based on confirmed tactics."""
    base_suggestions = {
        "Credential Access": "1. Enable account lockout after 5 failed login attempts in Active Directory/PAM.",
        "Initial Access": "2. Enforce MFA on all remote access endpoints (VPN, SSH, RDP) immediately.",
        "Privilege Escalation": "3. Audit and restrict sudo/elevation policies — apply least-privilege principle.",
        "Lateral Movement": "4. Segment internal networks with firewall rules between host groups.",
        "Collection": "5. Apply Data Loss Prevention (DLP) controls on shared drives and classify sensitive files.",
        "Exfiltration": "6. Block outbound traffic to unknown external IPs; whitelist approved cloud providers.",
        "Execution": "7. Deploy application whitelisting (e.g., AppLocker) to prevent unauthorized process execution.",
        "Persistence": "8. Monitor registry run keys and startup folders with endpoint detection tools (Sysmon/EDR).",
    }
    out = []
    seen = set()
    for node in confirmed_nodes:
        tactic = node.attack_node.mitre_tactic
        if tactic in base_suggestions and tactic not in seen:
            out.append(base_suggestions[tactic])
            seen.add(tactic)
    # Always add a monitoring recommendation
    out.append(f"{len(out)+1}. Ingest all endpoint logs into your SIEM and create alert rules for the confirmed MITRE techniques.")
    return out[:5]


@router.get("/session/{session_id}", response_model=InvestigationSession)
async def get_session(session_id: str):
    """Full live session state — poll this for status, metrics, reports."""
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    return session


@router.get("/logs")
async def get_logs(q: str = "*", limit: int = 100):
    """Return recent raw logs from Elasticsearch for the log viewer panel."""
    logs, total = await _fetch_logs_from_mcp(q, limit)
    return {"logs": logs[:limit], "total": total}


@router.get("/sessions")
async def list_sessions():
    """List all sessions (for debugging)."""
    return [
        {
            "session_id": s.session_id,
            "status": s.status,
            "query": s.query[:80],
            "started_at": s.started_at.isoformat(),
        }
        for s in _sessions.values()
    ]
