import logging
import os

from google.antigravity import Agent, LocalAgentConfig

logger = logging.getLogger(__name__)

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8100")
if not MCP_SERVER_URL.endswith("/sse"):
    MCP_SERVER_URL = f"{MCP_SERVER_URL}/sse"


class EnrichmentAgent:
    """
    Agent responsible for performing supporting lookups.
    It never advances the attack graph or decides YES/NO.
    Implemented as a real Google ADK sub-agent with its own MCP toolset.
    """

    def __init__(self):
        self.config = LocalAgentConfig(
            mcp_servers=[
                {"name": "enrichment_toolset", "url": MCP_SERVER_URL, "type": "http"}
            ],
            system_instructions=(
                "You are an Enrichment Agent. Your job is to provide additional "
                "context, metadata, and historical lookups using your bound MCP tools. "
                "You MUST NOT make final decisions, declare confidence scores, "
                "or advance an investigation. "
                "Just retrieve the requested data and provide a concise "
                "factual summary."
            ),
        )

    async def enrich(self, context_query: str) -> str:
        """
        Gathers supporting evidence/metadata and returns a summarized enrichment string.
        """
        try:
            async with Agent(self.config) as agent:
                response = await agent.chat(
                    f"Please enrich this context: {context_query}"
                )
                return await response.text()
        except Exception as e:
            logger.error(f"EnrichmentAgent failed during enrichment: {e}")
            return "Failed to fetch enrichment data."
