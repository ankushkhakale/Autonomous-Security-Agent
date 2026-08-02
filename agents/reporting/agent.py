import logging
import json
from models.evidence_graph import EvidenceGraph
from services.llm import generate_completion

logger = logging.getLogger(__name__)

class ReportingAgent:
    """
    Agent responsible for generating the final SOC and Executive reports
    based on the EvidenceGraph.
    """

    async def generate_reports(self, graph: EvidenceGraph, query: str) -> tuple[str, str]:
        """
        Takes the accumulated evidence graph and generates two reports:
        1. SOC Technical Report
        2. Executive Summary
        
        Returns:
            (soc_report, executive_summary)
        """
        # Serialize graph to text representation
        graph_text = ""
        for node in graph.nodes:
            conf = node.confidence_contribution
            decision = node.decision.value
            tactic = node.attack_node.mitre_tactic
            technique = node.attack_node.mitre_technique
            evidence = node.evidence_summary
            
            graph_text += f"Node: {node.attack_node_id}\n"
            graph_text += f"MITRE: {tactic} [{technique}]\n"
            graph_text += f"Decision: {decision} (Confidence Contribution: {conf})\n"
            graph_text += f"Evidence: {evidence}\n\n"

        soc_prompt = (
            f"You are a Senior Security Operations Center (SOC) Analyst.\n"
            f"Write a detailed, technical SOC report for the following investigation query:\n"
            f"Query: {query}\n\n"
            f"Here is the evidence graph collected during the investigation:\n"
            f"{graph_text}\n"
            f"Requirements:\n"
            f"- Detail exactly what happened step-by-step.\n"
            f"- Cite the specific evidence provided.\n"
            f"- Include the MITRE technique tags formatted exactly like [T1110] or [T1048] directly in the text where relevant.\n"
            f"- Discuss the issues found and prevention recommendations.\n"
        )

        exec_prompt = (
            f"You are a Chief Information Security Officer (CISO) summarizing an incident for the board.\n"
            f"Write a 2-3 sentence, jargon-free executive summary for the following investigation:\n"
            f"Query: {query}\n\n"
            f"Here is the evidence graph collected during the investigation:\n"
            f"{graph_text}\n"
            f"Requirements:\n"
            f"- Do NOT use technical jargon or MITRE codes.\n"
            f"- State clearly what happened and the business impact/severity.\n"
            f"- Keep it strictly to 2-3 sentences.\n"
        )

        import asyncio

        async def _get_soc():
            try:
                return await generate_completion(soc_prompt)
            except Exception as e:
                logger.error(f"Failed to generate SOC report: {e}")
                return "Failed to generate SOC report."

        async def _get_exec():
            try:
                # Limit tokens for executive summary since it's only 2-3 sentences.
                return await generate_completion(exec_prompt, max_tokens=150)
            except Exception as e:
                logger.error(f"Failed to generate Executive summary: {e}")
                return "Failed to generate Executive summary."

        # Run both large generations concurrently
        soc_report, executive_summary = await asyncio.gather(_get_soc(), _get_exec())

        return soc_report, executive_summary
