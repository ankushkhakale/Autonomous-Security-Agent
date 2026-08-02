"""
LLM service — thin wrapper around Ollama's /api/generate endpoint.

Key design decisions:
- A global asyncio.Semaphore(1) serialises all calls so Ollama (single-process)
  is never hit concurrently, which causes 500 errors under load.
- num_ctx is kept at 2048 to give the model enough room for evidence prompts.
- num_predict caps output so node-evaluation calls finish fast.
- Retry once on transient 500 with a short back-off.
"""
import asyncio
import logging
import os

import httpx

logger = logging.getLogger(__name__)

OLLAMA_URL   = os.getenv("OLLAMA_URL",   "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")

# Serialise all Ollama calls — the Docker container is single-threaded
_ollama_sem = asyncio.Semaphore(1)


async def generate_completion(prompt: str, max_tokens: int = 256) -> str:
    """
    Send a prompt to Ollama and return the response string.
    Serialised via semaphore; retries once on 500.
    """
    url = f"{OLLAMA_URL}/api/generate"
    payload = {
        "model":   OLLAMA_MODEL,
        "prompt":  prompt,
        "stream":  False,
        "options": {
            "num_ctx":     2048,   # context window — enough for evidence prompts
            "num_predict": max_tokens,
            "temperature": 0.1,    # low temp → deterministic YES/NO answers
        },
    }

    async with _ollama_sem:
        for attempt in range(2):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=payload, timeout=120.0)
                    response.raise_for_status()
                    return response.json().get("response", "")
            except httpx.HTTPStatusError as e:
                if attempt == 0 and e.response.status_code == 500:
                    logger.warning(f"Ollama 500 on attempt {attempt+1}, retrying after 3s…")
                    await asyncio.sleep(3)
                    continue
                logger.error(f"HTTP error from Ollama: {e}")
                raise
            except httpx.RequestError as e:
                logger.error(f"Request error connecting to Ollama: {e}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error calling Ollama: {e}")
                raise
    return ""  # unreachable but satisfies type-checker


async def check_health() -> bool:
    """Verify Ollama is reachable and has the expected model available."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags", timeout=5.0)
            if response.status_code != 200:
                return False
            models = [m.get("name") for m in response.json().get("models", [])]
            return any(m == OLLAMA_MODEL or m.startswith(OLLAMA_MODEL) for m in models)
    except Exception as e:
        logger.error(f"Health check failed for Ollama: {e}")
        return False
