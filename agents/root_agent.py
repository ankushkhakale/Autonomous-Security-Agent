import logging
import os
from datetime import datetime, timezone

from google.antigravity import Agent, LocalAgentConfig, ToolContext

from agents.attack_graph.parser import load_attack_graph
from agents.enrichment.agent import EnrichmentAgent
from agents.investigation.agent import InvestigationAgent
from agents.investigation.controller import InvestigationController
from agents.reporting.agent import ReportingAgent
from models.session import InvestigationSession, InvestigationStatus, SessionReports

logger = logging.getLogger(__name__)

DEFAULT_GRAPH_PATH = os.path.join(
    os.path.dirname(__file__),
    "attack_graph",
    "graphs",
    "brute_force_lateral_movement.yaml",
)



class RootAgent:
    """
    Google ADK Root Agent that orchestrates the overall investigation session.
    It orchestrates two independent ADK sub-agents: InvestigationAgent and
    EnrichmentAgent.
    """

    async def run_investigation(self, query: str, session: InvestigationSession | None = None) -> InvestigationSession:
        """
        Public interface called by the API. Manages session lifecycle and
        invokes the ADK Agent to orchestrate the investigation.
        """
        if session is None:
            session = InvestigationSession(query=query)
        
        session.status = InvestigationStatus.RUNNING

        try:
            logger.info(
                f"ADK Root Agent session {session.session_id} received query: {query}"
            )

            metrics_out = None
            evidence_graph_out = None
            error_out = None

            async def investigate_workflow(query: str) -> str:
                """
                Executes a deterministic security investigation against the provided query/alert.
                
                Args:
                    query: The user query or alert details to investigate.
                """
                nonlocal metrics_out, evidence_graph_out, error_out
                try:
                    graph = load_attack_graph(DEFAULT_GRAPH_PATH)
                    inv_agent = InvestigationAgent()
                    controller = InvestigationController(graph, inv_agent, session_id=session.session_id)
                    session.evidence_graph = controller.evidence_graph

                    # Execute deterministic graph walk
                    metrics_out, evidence_graph_out = await controller.run()

                    return (
                        f"Investigation finished. Stop reason: "
                        f"{metrics_out.stop_reason.value if metrics_out.stop_reason else 'None'}. "
                        f"Confidence score: {metrics_out.confidence_score}. "
                        f"Visited nodes: {metrics_out.visited_nodes}. "
                        f"Successful decisions: {metrics_out.successful_decisions}. "
                        f"Unknown decisions: {metrics_out.unknown_decisions}."
                    )
                except Exception as e:
                    logger.error(f"Investigation failed during tool execution: {e}")
                    error_out = str(e)
                    return f"Investigation failed with error: {str(e)}"

            async def enrich_context(context_query: str) -> str:
                """
                Retrieves supporting context and historical metadata for an investigation.
                
                Args:
                    context_query: The context or entity to enrich.
                """
                try:
                    enrichment_agent = EnrichmentAgent()
                    return await enrichment_agent.enrich(context_query)
                except Exception as e:
                    logger.error(f"Enrichment failed during tool execution: {e}")
                    return f"Enrichment failed with error: {str(e)}"

            # Bypass ADK and directly orchestrate the workflows
            await investigate_workflow(query)
            
            if metrics_out and (metrics_out.confidence_score < 0.75 or metrics_out.unknown_decisions > 0):
                logger.info(f"Session {session.session_id} requires enrichment. Confidence: {metrics_out.confidence_score}, Unknowns: {metrics_out.unknown_decisions}")
                await enrich_context(query)

            if error_out:
                session.status = InvestigationStatus.FAILED
            else:
                session.metrics = metrics_out
                session.evidence_graph = evidence_graph_out
                
                # Generate reports
                reporting_agent = ReportingAgent()
                soc, exec = await reporting_agent.generate_reports(evidence_graph_out, query)
                session.reports = SessionReports(soc_report=soc, executive_summary=exec)
                
                session.status = InvestigationStatus.COMPLETED

        except Exception as e:
            logger.error(f"Session {session.session_id} failed abruptly: {e}")
            session.status = InvestigationStatus.FAILED

        finally:
            session.completed_at = datetime.now(timezone.utc)

        return session
