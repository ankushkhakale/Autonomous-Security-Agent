import logging
from typing import Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agents.root_agent import RootAgent
from models.evidence_graph import EvidenceGraph
from models.session import InvestigationSession, InvestigationStatus

router = APIRouter()
logger = logging.getLogger("api")


class InvestigationRequest(BaseModel):
    query: str


class InvestigationResponse(BaseModel):
    response: str
    session_id: str


# In-memory store for sessions
_sessions: Dict[str, InvestigationSession] = {}


@router.post("/investigate", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    logger.info(f"Received investigation request: {request.query}")
    try:
        # Instantiate and run the ADK root agent
        root_agent = RootAgent()
        session = await root_agent.run_investigation(request.query)

        # Store the session
        _sessions[session.session_id] = session

        # Determine the response based on the session metrics
        if session.status == InvestigationStatus.FAILED:
            raise HTTPException(
                status_code=500, detail="Investigation failed internally."
            )

        metrics = session.metrics

        # Provide a formatted response as the 'response' field
        if metrics:
            stop_reason = (
                metrics.stop_reason.value if metrics.stop_reason else "Unknown"
            )
            nodes_visited = (
                ", ".join(metrics.visited_nodes) if metrics.visited_nodes else "None"
            )
            response_text = (
                f"Investigation Completed.\n"
                f"Stop Reason: {stop_reason}\n"
                f"Confidence Score: {metrics.confidence_score}\n"
                f"Nodes Visited: {nodes_visited}\n"
                f"Successful Decisions: {metrics.successful_decisions}"
            )
        else:
            response_text = "Investigation Completed but no metrics were returned."

        return InvestigationResponse(
            response=response_text, session_id=session.session_id
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in investigate endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error.")


@router.get("/session/{session_id}/graph", response_model=EvidenceGraph)
async def get_evidence_graph(session_id: str):
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    if not session.evidence_graph:
        raise HTTPException(
            status_code=404, detail="Evidence graph not found for this session."
        )

    return session.evidence_graph
