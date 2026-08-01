from fastapi import FastAPI
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
    stream=sys.stdout
)
logger = logging.getLogger("mcp_server")

app = FastAPI(title="SENTINEL MCP Server")

@app.get("/healthz")
async def healthz():
    logger.info("Health check endpoint called on MCP server")
    return {"status": "ok"}
