"""
Investigation Agent — evaluates attack-graph nodes against Elasticsearch evidence.

MCP integration: calls the MCP server's REST /call endpoint directly with httpx
instead of the SSE streaming client, which is unstable under concurrent use.
"""
import logging
import os

import httpx

from models.attack_graph import AttackNode
from models.investigation import InvestigationDecision, InvestigationJudgment
from services.llm import generate_completion

logger = logging.getLogger(__name__)

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://mcp_server:8100")


async def _fetch_evidence(query: str) -> str:
    """
    Query the MCP server's search_logs tool and return raw log text.
    Uses direct HTTP POST — avoids the SSE TaskGroup concurrency issues.
    """
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{MCP_SERVER_URL}/tools/search_logs",
                json={"query": query},
                timeout=15.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                # MCP tool responses vary; handle both list and dict
                if isinstance(data, list) and data:
                    return str(data[0].get("text", data[0]))
                if isinstance(data, dict):
                    return data.get("text", str(data))
                return str(data)
    except Exception as e:
        logger.warning(f"MCP direct call failed ({e}), falling back to empty evidence")
    return "No logs retrieved."


class InvestigationAgent:
    """
    Gathers log evidence via MCP then asks Gemma to decide YES / NO / UNCLEAR.
    """

    async def evaluate_node(self, node: AttackNode) -> InvestigationJudgment:
        evidence = await _fetch_evidence(node.evidence_required)

        prompt = (
            f"You are a security analyst. Evaluate whether the following log evidence "
            f"satisfies the attack-graph requirement.\n\n"
            f"Requirement: {node.evidence_required}\n\n"
            f"Evidence:\n{evidence}\n\n"
            f"Respond ONLY with one word on the first line: YES, NO, or UNCLEAR.\n"
            f"Then write one short sentence explaining your reasoning on the next line."
        )

        try:
            # 64 tokens is enough for YES/NO + one sentence
            response_text = await generate_completion(prompt, max_tokens=64)
            return self._parse_response(response_text)
        except Exception as e:
            logger.error(f"LLM call failed during node evaluation: {e}")
            return InvestigationJudgment(
                decision=InvestigationDecision.UNCLEAR,
                reasoning=f"LLM unavailable: {e}",
            )

    def _parse_response(self, response: str) -> InvestigationJudgment:
        lines = [ln.strip() for ln in response.strip().splitlines() if ln.strip()]
        if not lines:
            return InvestigationJudgment(
                decision=InvestigationDecision.UNCLEAR,
                reasoning="Empty LLM response.",
            )

        first_word = lines[0].split()[0].upper().rstrip(".,;:!")
        try:
            decision = InvestigationDecision(first_word)
        except ValueError:
            decision = InvestigationDecision.UNCLEAR

        reasoning = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
        return InvestigationJudgment(decision=decision, reasoning=reasoning or "No reasoning provided.")
