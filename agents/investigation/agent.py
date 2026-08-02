import os
import json
import logging
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession
from models.attack_graph import AttackNode
from models.investigation import InvestigationJudgment, InvestigationDecision, InvestigationEvidence
from services.llm import generate_completion

logger = logging.getLogger(__name__)

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8100")
if not MCP_SERVER_URL.endswith("/sse"):
    MCP_SERVER_URL = f"{MCP_SERVER_URL}/sse"

class InvestigationAgent:
    """
    Agent responsible for gathering evidence via MCP and asking Gemma
    to evaluate whether the evidence satisfies an attack graph edge.
    """
    
    async def evaluate_node(self, node: AttackNode) -> InvestigationJudgment:
        """
        Gathers evidence and queries the LLM for a decision.
        """
        evidence = await self._gather_evidence(node)
        return await self._ask_gemma(node, evidence)
        
    async def _gather_evidence(self, node: AttackNode) -> InvestigationEvidence:
        query = node.evidence_required
        results_str = "[]"
        
        try:
            logger.info(f"Gathering evidence for query: {query}")
            async with sse_client(MCP_SERVER_URL) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool("search_logs", {"query": query})
                    if result.content:
                        results_str = result.content[0].text
        except Exception as e:
            logger.error(f"Failed to gather evidence via MCP: {e}")
            # Do not crash; return empty evidence
            
        return InvestigationEvidence(query=query, results=results_str)
        
    async def _ask_gemma(self, node: AttackNode, evidence: InvestigationEvidence) -> InvestigationJudgment:
        prompt = (
            f"EVIDENCE:\n{evidence.results}\n\n"
            f"REQUIREMENT:\n{node.evidence_required}\n\n"
            "Does this evidence satisfy this attack graph transition?\n"
            "Respond ONLY with one of the following words on the first line:\n"
            "YES\n"
            "NO\n"
            "UNCLEAR\n"
            "plus one short reasoning sentence on the next line."
        )
        
        try:
            raw_response = await generate_completion(prompt)
            return self._parse_llm_response(raw_response)
        except Exception as e:
            logger.error(f"Failed to get or parse Gemma response: {e}")
            return InvestigationJudgment(decision=InvestigationDecision.UNCLEAR, reasoning="LLM or validation failure.")
            
    def _parse_llm_response(self, response: str) -> InvestigationJudgment:
        lines = [line.strip() for line in response.strip().split("\n") if line.strip()]
        if not lines:
            return InvestigationJudgment(decision=InvestigationDecision.UNCLEAR, reasoning="Empty LLM response.")
            
        first_word = lines[0].split()[0].upper().strip(".,;:!")
        
        try:
            decision = InvestigationDecision(first_word)
        except ValueError:
            decision = InvestigationDecision.UNCLEAR
            
        reasoning = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
        if not reasoning:
            reasoning = "No reasoning provided."
            
        return InvestigationJudgment(decision=decision, reasoning=reasoning)
