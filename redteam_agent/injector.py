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
