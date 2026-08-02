import os
import json
import logging
from google.antigravity import Agent, LocalAgentConfig
from models.attack_graph import AttackNode
from models.investigation import InvestigationJudgment, InvestigationDecision, InvestigationEvidence

logger = logging.getLogger(__name__)

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8100")
if not MCP_SERVER_URL.endswith("/sse"):
    MCP_SERVER_URL = f"{MCP_SERVER_URL}/sse"

class InvestigationAgent:
    """
    Agent responsible for gathering evidence via MCP and asking Gemma
    to evaluate whether the evidence satisfies an attack graph edge.
    Implemented as a real Google ADK sub-agent.
    """
    def __init__(self):
        self.config = LocalAgentConfig(
            mcp_servers=[{
                "name": "investigation_toolset",
                "url": MCP_SERVER_URL,
                "type": "http"
            }],
            system_instructions=(
                "You are an Investigation Agent evaluating attack graph transitions. "
                "Your objective is to find evidence to satisfy the given requirement using your bound MCP tools. "
                "DO NOT ask follow-up questions. "
                "You must respond ONLY with 'YES', 'NO', or 'UNCLEAR' on the first line, "
                "and one short reasoning sentence on the next line."
            )
        )
    
    async def evaluate_node(self, node: AttackNode) -> InvestigationJudgment:
        """
        Gathers evidence and queries the LLM for a decision.
        """
        prompt = (
            f"Please search for evidence to satisfy this requirement: {node.evidence_required}. "
            "Use your investigation_toolset to search logs. "
            "Evaluate whether the evidence satisfies this attack graph transition. "
            "Respond ONLY with one of the following words on the first line: YES, NO, or UNCLEAR. "
            "Then provide one short reasoning sentence on the next line."
        )
        
        try:
            async with Agent(self.config) as agent:
                response = await agent.chat(prompt)
                response_text = await response.text()
                
            # Parse the LLM response
            return self._parse_llm_response(response_text)
            
        except Exception as e:
            logger.error(f"InvestigationAgent failed during evaluation: {e}")
            return InvestigationJudgment(
                decision=InvestigationDecision.UNCLEAR, 
                reasoning="LLM or validation failure."
            )
            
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
