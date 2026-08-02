from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
import httpx
from services.llm import generate_completion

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
        response_text = await generate_completion(request.query)
        return InvestigationResponse(response=response_text)
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP Error calling LLM: {e}")
        raise HTTPException(status_code=503, detail="LLM service unavailable or returned an error.")
    except httpx.RequestError as e:
        logger.error(f"Connection Error calling LLM: {e}")
        raise HTTPException(status_code=503, detail="Could not connect to LLM service.")
    except Exception as e:
        logger.error(f"Unexpected error in investigate endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error.")
