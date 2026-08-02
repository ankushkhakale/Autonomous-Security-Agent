import os
import httpx
import logging

logger = logging.getLogger(__name__)

# Fetch environment variables
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")

async def generate_completion(prompt: str) -> str:
    """
    Sends a prompt to the Ollama container running Gemma 3 and returns the response string.
    """
    url = f"{OLLAMA_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False
    }
    
    logger.info(f"Sending prompt to Ollama at {url} using model {OLLAMA_MODEL}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=60.0)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error generating completion from Ollama: {e}")
        raise
    except httpx.RequestError as e:
        logger.error(f"Request error connecting to Ollama: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error calling Ollama: {e}")
        raise

async def check_health() -> bool:
    """
    Verifies that Ollama is reachable and has the expected model available.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags", timeout=5.0)
            if response.status_code != 200:
                return False
            data = response.json()
            # Check if our model is in the list of available models
            models = [m.get("name") for m in data.get("models", [])]
            return any(m == OLLAMA_MODEL or m.startswith(OLLAMA_MODEL) for m in models)
    except Exception as e:
        logger.error(f"Health check failed for Ollama: {e}")
        return False
