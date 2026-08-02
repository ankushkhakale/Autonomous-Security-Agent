from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
from agents.root_agent import RootAgent
from models.session import InvestigationStatus

router = APIRouter()
logger = logging.getLogger("api")

class InvestigationRequest(BaseModel):
    query: str

class InvestigationResponse(BaseModel):
    response: str

@router.post("/investigate", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    logger.info(f"Received investigation request: {request.query}")
    try:
        # Instantiate and run the ADK root agent
        root_agent = RootAgent()
        session = await root_agent.run_investigation(request.query)
        
        # Determine the response based on the session metrics
        if session.status == InvestigationStatus.FAILED:
            raise HTTPException(status_code=500, detail="Investigation failed internally.")
            
        metrics = session.metrics
        
        # Provide a formatted response as the 'response' field, preserving the external contract
        if metrics:
            response_text = (
                f"Investigation Completed.\n"
                f"Stop Reason: {metrics.stop_reason.value if metrics.stop_reason else 'Unknown'}\n"
                f"Confidence Score: {metrics.confidence_score}\n"
                f"Nodes Visited: {', '.join(metrics.visited_nodes) if metrics.visited_nodes else 'None'}\n"
                f"Successful Decisions: {metrics.successful_decisions}"
            )
        else:
            response_text = "Investigation Completed but no metrics were returned."
            
        return InvestigationResponse(response=response_text)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in investigate endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error.")
