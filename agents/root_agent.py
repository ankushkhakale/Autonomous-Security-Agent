"""
Root Agent — orchestrates the full investigation lifecycle.
Accepts an optional `scenario` hint to select the appropriate attack graph.
Falls back to auto-detection if no hint is provided.
"""
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from agents.attack_graph.parser import load_attack_graph
from agents.enrichment.agent import EnrichmentAgent
from agents.investigation.agent import InvestigationAgent
from agents.investigation.controller import InvestigationController
from agents.reporting.agent import ReportingAgent
from models.session import InvestigationSession, InvestigationStatus, SessionReports

logger = logging.getLogger(__name__)

GRAPHS_DIR = os.path.join(os.path.dirname(__file__), "attack_graph", "graphs")

# Map scenario IDs → YAML graph files
SCENARIO_GRAPH_MAP = {
    "brute_force":          "brute_force_lateral_movement.yaml",
    "brute_force_lateral_movement": "brute_force_lateral_movement.yaml",
    "insider":              "insider_exfiltration.yaml",
    "insider_exfiltration": "insider_exfiltration.yaml",
    "phishing":             "phishing_to_malware.yaml",
    "phishing_to_malware":  "phishing_to_malware.yaml",
}

DEFAULT_GRAPH = "brute_force_lateral_movement.yaml"


def _resolve_graph_path(scenario: Optional[str]) -> str:
    """Resolve scenario hint → absolute YAML path, fall back to default."""
    if scenario and scenario in SCENARIO_GRAPH_MAP:
        filename = SCENARIO_GRAPH_MAP[scenario]
        logger.info(f"Using graph for scenario '{scenario}': {filename}")
    else:
        if scenario:
            logger.warning(f"Unknown scenario '{scenario}', using default graph.")
        filename = DEFAULT_GRAPH
    return os.path.join(GRAPHS_DIR, filename)


class RootAgent:
    """
    Orchestrates the full investigation session.
    Accepts an optional scenario hint to select the appropriate attack graph.
    """

    def __init__(self, scenario: Optional[str] = None):
        self.scenario = scenario

    async def run_investigation(
        self, query: str, session: Optional[InvestigationSession] = None
    ) -> InvestigationSession:
        """
        Public interface called by the API.
        Manages session lifecycle, runs investigation + enrichment + reporting.
        """
        if session is None:
            session = InvestigationSession(query=query)

        session.status = InvestigationStatus.RUNNING
        logger.info(
            f"Root Agent — session {session.session_id} | scenario: {self.scenario} | query: {query}"
        )

        metrics_out = None
        evidence_graph_out = None
        error_out = None

        try:
            # ── Phase 1: Graph Walk (Investigation) ────────────────────────────
            graph_path = _resolve_graph_path(self.scenario)
            attack_graph = load_attack_graph(graph_path)

            inv_agent = InvestigationAgent()
            controller = InvestigationController(
                graph=attack_graph,
                agent=inv_agent,
                session_id=session.session_id,
            )
            # Expose evidence graph immediately so polling works during run
            session.evidence_graph = controller.evidence_graph

            metrics_out, evidence_graph_out = await controller.run()
            session.evidence_graph = evidence_graph_out  # update with final state

            logger.info(
                f"Session {session.session_id} — investigation complete. "
                f"Stop reason: {metrics_out.stop_reason}. "
                f"Confidence: {metrics_out.confidence_score:.2f}. "
                f"Nodes visited: {metrics_out.visited_nodes}"
            )

            # ── Phase 2: Enrichment (optional — only if below threshold) ───────
            if metrics_out.confidence_score < 0.75 or metrics_out.unknown_decisions > 0:
                logger.info(
                    f"Session {session.session_id} — running enrichment. "
                    f"Confidence: {metrics_out.confidence_score:.2f}, "
                    f"Unknowns: {metrics_out.unknown_decisions}"
                )
                try:
                    enrichment_agent = EnrichmentAgent()
                    await enrichment_agent.enrich(query)
                except Exception as e:
                    logger.warning(f"Enrichment failed (non-fatal): {e}")

            # ── Phase 3: Reporting (T5.1 + T5.2 + T5.3) ──────────────────────
            session.metrics = metrics_out

            reporting_agent = ReportingAgent()
            soc, exec_summary = await reporting_agent.generate_reports(
                evidence_graph_out, query
            )
            session.reports = SessionReports(
                soc_report=soc,
                executive_summary=exec_summary,
            )

            session.status = InvestigationStatus.COMPLETED
            logger.info(f"Session {session.session_id} — COMPLETED.")

        except Exception as e:
            logger.error(
                f"Session {session.session_id} — FAILED with exception: {e}",
                exc_info=True,
            )
            error_out = str(e)
            session.status = InvestigationStatus.FAILED

            # Still try to generate a partial report from whatever evidence we have
            if evidence_graph_out and evidence_graph_out.nodes:
                try:
                    session.evidence_graph = evidence_graph_out
                    reporting_agent = ReportingAgent()
                    soc, exec_summary = await reporting_agent.generate_reports(
                        evidence_graph_out, query
                    )
                    session.reports = SessionReports(
                        soc_report=soc,
                        executive_summary=exec_summary,
                    )
                except Exception as re:
                    logger.warning(f"Partial report generation also failed: {re}")

        finally:
            session.completed_at = datetime.now(timezone.utc)

        return session
