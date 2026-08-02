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

async def _fetch_logs_from_mcp(query: str = "*") -> List[Dict[str, Any]]:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(
                f"{MCP_URL}/tools/search_logs",
                json={"query": query},
                timeout=10.0,
            )
            if r.status_code == 200:
                data = r.json()
                # data is {"text": "<json string of SearchLogsOutput>"}
                import json as _json
                text = data.get("text", "{}")
                parsed = _json.loads(text)
                return parsed.get("hits", [])
    except Exception as e:
        logger.warning(f"MCP log fetch failed: {e}")
    return []


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/investigate", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    """Start a new investigation in the background and return session ID immediately."""
    logger.info(f"Investigation request: {request.query}")
    session = InvestigationSession(query=request.query)
    _sessions[session.session_id] = session

    root_agent = RootAgent()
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
            decision=node.decision,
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
    confirmed = [n for n in graph.nodes if n.decision == "YES"]
    if not confirmed:
        return SuggestionsResponse(session_id=session_id, suggestions=[
            "No confirmed attack steps found — system appears clean."
        ])

    attack_summary = "\n".join([
        f"- {n.attack_node_id}: {n.attack_node.mitre_tactic} [{n.attack_node.mitre_technique}]"
        for n in confirmed
    ])

    prompt = (
        f"You are a cybersecurity expert. The following attack steps were confirmed "
        f"in a real incident:\n{attack_summary}\n\n"
        f"Provide exactly 5 concrete, actionable prevention recommendations. "
        f"Number each one. Be specific — not generic. Include tool names or config changes where relevant."
    )

    try:
        response = await generate_completion(prompt, max_tokens=400)
        # Parse numbered list
        lines = [ln.strip() for ln in response.splitlines() if ln.strip()]
        suggestions = [ln for ln in lines if ln and ln[0].isdigit()]
        if not suggestions:
            suggestions = lines[:5]
    except Exception as e:
        logger.error(f"Suggestions LLM call failed: {e}")
        suggestions = ["Could not generate suggestions — LLM unavailable."]

    return SuggestionsResponse(session_id=session_id, suggestions=suggestions)


@router.get("/session/{session_id}", response_model=InvestigationSession)
async def get_session(session_id: str):
    """Full live session state — poll this for status, metrics, reports."""
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    return session


@router.get("/logs")
async def get_logs(q: str = "*", limit: int = 50):
    """Return recent raw logs from Elasticsearch for the log viewer panel."""
    logs = await _fetch_logs_from_mcp(q)
    return {"logs": logs[:limit], "total": len(logs)}
