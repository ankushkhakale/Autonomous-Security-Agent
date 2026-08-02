import logging
import os
import sys

from fastapi import FastAPI

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api.routers import investigate
from services.llm import check_health

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format=(
        '{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}'
    ),
    stream=sys.stdout,
)
logger = logging.getLogger("api")

app = FastAPI(title="SENTINEL API")

from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(investigate.router)


@app.get("/healthz")
async def healthz():
    logger.info("Health check endpoint called")
    ollama_ok = await check_health()
    if not ollama_ok:
        return {"status": "degraded", "ollama": "unhealthy"}
    return {"status": "ok", "ollama": "healthy"}
