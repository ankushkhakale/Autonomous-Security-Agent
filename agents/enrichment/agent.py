"""
Enrichment Agent — supplements investigation with contextual log data.
Uses direct httpx calls to MCP instead of the SSE client.
"""
import logging
import os

import httpx

from services.llm import generate_completion

logger = logging.getLogger(__name__)

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://mcp_server:8100")


class EnrichmentAgent:
    """Gathers supporting context. Never advances the graph or declares confidence."""

    async def enrich(self, context_query: str) -> str:
        evidence = "No logs retrieved."
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{MCP_SERVER_URL}/tools/search_logs",
                    json={"query": context_query},
                    timeout=15.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, list) and data:
                        evidence = str(data[0].get("text", data[0]))
                    elif isinstance(data, dict):
                        evidence = data.get("text", str(data))
                    else:
                        evidence = str(data)
        except Exception as e:
            logger.warning(f"MCP enrichment call failed: {e}")

        prompt = (
            f"You are an Enrichment Agent providing additional security context.\n"
            f"Context query: {context_query}\n\n"
            f"Retrieved logs:\n{evidence}\n\n"
            f"Provide a concise factual summary of the retrieved evidence. "
            f"Do NOT make final decisions or declare confidence scores."
        )

        try:
            return await generate_completion(prompt, max_tokens=200)
        except Exception as e:
            logger.error(f"Enrichment LLM call failed: {e}")
            return "Enrichment unavailable."
