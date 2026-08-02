import logging
import sys

from fastapi import FastAPI

logging.basicConfig(
    level=logging.INFO,
    format=(
        '{"time": "%(asctime)s", "level": "%(levelname)s", '
        '"message": "%(message)s"}'
    ),
    stream=sys.stdout,
)
logger = logging.getLogger("redteam_agent")

app = FastAPI(title="SENTINEL Redteam Agent")


@app.get("/healthz")
async def healthz():
    logger.info("Health check endpoint called on redteam agent")
    return {"status": "ok"}

from fastapi import BackgroundTasks
import redteam_agent.scenarios.insider_exfiltration as insider_scenario
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/trigger/{scenario}")
async def trigger_scenario(scenario: str, background_tasks: BackgroundTasks):
    if scenario == "insider":
        background_tasks.add_task(insider_scenario.inject)
        return {"status": "injecting insider scenario"}
    return {"error": "unknown scenario"}
