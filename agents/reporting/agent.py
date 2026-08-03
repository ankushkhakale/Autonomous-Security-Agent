"""
Reporting Agent — T5.1, T5.2, T5.3

Generates:
  - SOC Technical Report: evidence-cited, MITRE-tagged, step-by-step analysis
  - Executive Summary: 2-3 jargon-free sentences for leadership
  - MITRE mapping table inline in SOC report
"""
import asyncio
import logging
from typing import List

from models.evidence_graph import EvidenceGraph, EvidenceNode
from models.investigation import InvestigationDecision
from services.llm import generate_completion

logger = logging.getLogger(__name__)


def _format_mitre_tag(technique: str) -> str:
    """Extract T-code from technique string like 'T1110 - Brute Force' → [T1110]."""
    parts = technique.strip().split(" ")
    if parts and parts[0].startswith("T") and parts[0][1:].isdigit():
        return f"[{parts[0]}]"
    return f"[{technique[:10]}]"


def _build_graph_text(nodes: List[EvidenceNode]) -> str:
    """Build a detailed human-readable graph summary for the LLM."""
    lines = []
    for i, node in enumerate(nodes, 1):
        an = node.attack_node
        tag = _format_mitre_tag(an.mitre_technique)
        verdict = "CONFIRMED" if node.decision == InvestigationDecision.YES else \
                  "NOT FOUND" if node.decision == InvestigationDecision.NO else "UNCLEAR"
        conf_pct = round(node.confidence_contribution * 100)

        lines.append(f"--- Step {i}: {node.attack_node_id.replace('_', ' ').upper()} ---")
        lines.append(f"Verdict: {verdict}  |  Confidence contribution: +{conf_pct}%")
        lines.append(f"MITRE Tactic: {an.mitre_tactic}")
        lines.append(f"MITRE Technique: {an.mitre_technique}  →  Tag: {tag}")
        lines.append(f"Evidence required: {an.evidence_required}")
        lines.append(f"LLM reasoning: {node.decision_reasoning or node.evidence_summary}")
        lines.append("")
    return "\n".join(lines)


def _build_mitre_chain(nodes: List[EvidenceNode]) -> str:
    """Build the MITRE ATT&CK tactic chain as a compact string for the report."""
    confirmed = [n for n in nodes if n.decision == InvestigationDecision.YES]
    if not confirmed:
        return "No tactics confirmed."
    chain = []
    for n in confirmed:
        tag = _format_mitre_tag(n.attack_node.mitre_technique)
        chain.append(f"{tag} {n.attack_node.mitre_tactic}")
    return " → ".join(chain)


class ReportingAgent:
    """
    T5.1 SOC report: full, evidence-cited technical report with MITRE tags.
    T5.2 Executive summary: jargon-free 2-3 sentence output.
    T5.3 MITRE mapping: every node's tactic/technique flows into the SOC report as [T-code] chips.
    """

    async def generate_reports(
        self, graph: EvidenceGraph, query: str
    ) -> tuple[str, str]:
        """
        Returns (soc_report, executive_summary).
        """
        if not graph or not graph.nodes:
            return (
                "No investigation data available to generate a report.",
                "Investigation did not produce results.",
            )

        graph_text = _build_graph_text(graph.nodes)
        mitre_chain = _build_mitre_chain(graph.nodes)

        confirmed_count = sum(1 for n in graph.nodes if n.decision == InvestigationDecision.YES)
        total_count = len(graph.nodes)
        overall_confidence = sum(
            n.confidence_contribution for n in graph.nodes
            if n.decision == InvestigationDecision.YES
        )
        confidence_pct = round(overall_confidence * 100)

        # ── SOC Report prompt (T5.1 + T5.3) ────────────────────────────────────
        soc_prompt = (
            f"You are a Senior SOC Analyst writing a formal incident report.\n"
            f"Investigation query: \"{query}\"\n\n"
            f"INVESTIGATION RESULTS ({confirmed_count}/{total_count} steps confirmed, "
            f"overall confidence: {confidence_pct}%):\n\n"
            f"{graph_text}\n"
            f"MITRE ATT&CK Chain: {mitre_chain}\n\n"
            f"Write a structured SOC Technical Incident Report with these sections:\n"
            f"## SOC Report: [give it a title]\n"
            f"**Date:** [today]\n"
            f"**Severity:** [Critical/High/Medium/Low based on confidence and confirmed steps]\n\n"
            f"**Executive Finding:** [1-2 sentences]\n\n"
            f"**Step-by-Step Analysis:**\n"
            f"For each confirmed step, cite it with its MITRE technique tag exactly like [T1110].\n"
            f"For each unconfirmed step, state it was not found.\n\n"
            f"**MITRE ATT&CK Mapping:**\n"
            f"List each tactic and technique tag.\n\n"
            f"**Indicators of Compromise:**\n"
            f"List any users, IPs, or artifacts mentioned in the evidence.\n\n"
            f"**Prevention Recommendations:**\n"
            f"3 specific, actionable recommendations for the confirmed attack path.\n"
        )

        # ── Executive Summary prompt (T5.2) ─────────────────────────────────────
        exec_prompt = (
            f"You are a CISO summarizing a security incident for the board of directors.\n"
            f"Investigation query: \"{query}\"\n\n"
            f"Technical findings:\n{graph_text}\n"
            f"Confidence: {confidence_pct}%. "
            f"Confirmed attack steps: {confirmed_count} of {total_count}.\n\n"
            f"Write EXACTLY 2-3 sentences. Rules:\n"
            f"- NO technical jargon, NO MITRE codes, NO acronyms.\n"
            f"- Explain what happened in plain English.\n"
            f"- State clearly whether this is a confirmed incident or unconfirmed.\n"
            f"- Mention the business risk level.\n"
            f"Output only the 2-3 sentences, nothing else."
        )

        async def _get_soc() -> str:
            try:
                return await generate_completion(soc_prompt, max_tokens=600)
            except Exception as e:
                logger.error(f"SOC report LLM call failed: {e}")
                return self._fallback_soc(graph, query, graph_text, mitre_chain, confidence_pct)

        async def _get_exec() -> str:
            try:
                return await generate_completion(exec_prompt, max_tokens=150)
            except Exception as e:
                logger.error(f"Exec summary LLM call failed: {e}")
                return self._fallback_exec(graph, confidence_pct)

        soc_report, executive_summary = await asyncio.gather(_get_soc(), _get_exec())
        return soc_report, executive_summary

    def _fallback_soc(
        self,
        graph: EvidenceGraph,
        query: str,
        graph_text: str,
        mitre_chain: str,
        confidence_pct: int,
    ) -> str:
        """Deterministic fallback SOC report if LLM is unavailable."""
        confirmed = [n for n in graph.nodes if n.decision == InvestigationDecision.YES]
        not_found = [n for n in graph.nodes if n.decision == InvestigationDecision.NO]
        unclear = [n for n in graph.nodes if n.decision == InvestigationDecision.UNCLEAR]

        lines = [
            f"## SOC Report: Investigation of '{query}'",
            f"**Date:** (auto-generated)",
            f"**Confidence Score:** {confidence_pct}%",
            f"**MITRE Chain:** {mitre_chain}",
            "",
            "**Step-by-Step Analysis:**",
        ]
        for node in graph.nodes:
            tag = _format_mitre_tag(node.attack_node.mitre_technique)
            verdict = "✓ CONFIRMED" if node.decision == InvestigationDecision.YES else \
                      "✗ NOT FOUND" if node.decision == InvestigationDecision.NO else "? UNCLEAR"
            lines.append(
                f"- {node.attack_node_id.replace('_', ' ').title()} {tag}: {verdict} — "
                f"{node.decision_reasoning or node.evidence_summary}"
            )
        lines += [
            "",
            f"**Confirmed steps:** {len(confirmed)} | "
            f"**Not found:** {len(not_found)} | "
            f"**Unclear:** {len(unclear)}",
        ]
        return "\n".join(lines)

    def _fallback_exec(self, graph: EvidenceGraph, confidence_pct: int) -> str:
        """Deterministic fallback executive summary if LLM is unavailable."""
        confirmed = [n for n in graph.nodes if n.decision == InvestigationDecision.YES]
        if not confirmed:
            return (
                "Our automated security system investigated recent activity and found no confirmed threats. "
                "The investigation is complete with low confidence, and no immediate business impact is indicated."
            )
        tactics = [n.attack_node.mitre_tactic for n in confirmed]
        tactic_str = " and ".join(set(tactics))
        return (
            f"Our automated security system detected a confirmed security incident involving {tactic_str.lower()} "
            f"with {confidence_pct}% confidence. "
            f"Immediate containment actions are recommended."
        )
