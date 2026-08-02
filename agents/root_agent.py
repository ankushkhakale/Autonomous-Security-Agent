import os
import json
from datetime import datetime, timezone
import logging

from google.antigravity import Agent, LocalAgentConfig, ToolContext
from models.session import InvestigationSession, InvestigationStatus
from models.metrics import InvestigationMetrics, StopReason
from agents.attack_graph.parser import load_attack_graph
from agents.investigation.agent import InvestigationAgent
from agents.investigation.controller import InvestigationController
from agents.enrichment.agent import EnrichmentAgent

logger = logging.getLogger(__name__)

DEFAULT_GRAPH_PATH = os.path.join(
    os.path.dirname(__file__), 
    "attack_graph", "graphs", "brute_force_lateral_movement.yaml"
)

async def investigate_workflow(query: str, ctx: ToolContext) -> str:
    """
    Executes a deterministic security investigation against the provided query/alert.
    
    Args:
        query: The user query or alert details to investigate.
        ctx: The injected tool context.
    """
    try:
        session_id = ctx.get_state("session_id", "default_session")
        graph = load_attack_graph(DEFAULT_GRAPH_PATH)
        inv_agent = InvestigationAgent()
        controller = InvestigationController(graph, inv_agent, session_id=session_id)
        
        # Execute deterministic graph walk
        metrics, evidence_graph = await controller.run()
        
        # Persist metrics and evidence graph in context state
        ctx.set_state("last_metrics", metrics)
        ctx.set_state("evidence_graph", evidence_graph)
        
        return (
            f"Investigation finished. Stop reason: {metrics.stop_reason.value if metrics.stop_reason else 'None'}. "
            f"Confidence score: {metrics.confidence_score}. "
            f"Visited nodes: {metrics.visited_nodes}. "
            f"Successful decisions: {metrics.successful_decisions}. "
            f"Unknown decisions: {metrics.unknown_decisions}."
        )
    except Exception as e:
        logger.error(f"Investigation failed during tool execution: {e}")
        ctx.set_state("investigation_error", str(e))
        return f"Investigation failed with error: {str(e)}"

async def enrich_context(context_query: str, ctx: ToolContext) -> str:
    """
    Retrieves supporting context and historical metadata for an investigation.
    
    Args:
        context_query: The context or entity to enrich.
        ctx: The injected tool context.
    """
    try:
        enrichment_agent = EnrichmentAgent()
        return await enrichment_agent.enrich(context_query)
    except Exception as e:
        logger.error(f"Enrichment failed during tool execution: {e}")
        return f"Enrichment failed with error: {str(e)}"

class RootAgent:
    """
    Google ADK Root Agent that orchestrates the overall investigation session.
    It orchestrates two independent ADK sub-agents: InvestigationAgent and EnrichmentAgent.
    """
    def __init__(self):
        self.config = LocalAgentConfig(
            tools=[investigate_workflow, enrich_context],
            system_instructions=(
                "You are the SENTINEL Root Agent orchestrating security investigations. "
                "1. Always start by using the `investigate_workflow` tool to perform the deterministic investigation. "
                "2. If the investigation returns unknown decisions or a low confidence score, "
                "use the `enrich_context` tool to retrieve supporting metadata (e.g. related hosts, IP reputation) "
                "for the entities involved. "
                "3. Finally, return the summarized enriched investigation state."
            )
        )
        
    async def run_investigation(self, query: str) -> InvestigationSession:
        """
        Public interface called by the API. Manages session lifecycle and
        invokes the ADK Agent to orchestrate the investigation.
        """
        session = InvestigationSession(query=query)
        session.status = InvestigationStatus.RUNNING
        
        try:
            logger.info(f"ADK Root Agent session {session.session_id} received query: {query}")
            
            # The ADK Agent orchestrates the tools
            async with Agent(self.config) as agent:
                ctx = agent.context.tool_context
                ctx.set_state("session_id", session.session_id)
                
                # Initiate conversation with ADK Agent
                response = await agent.chat(query)
                
                metrics = ctx.get_state("last_metrics", None)
                evidence_graph = ctx.get_state("evidence_graph", None)
                error = ctx.get_state("investigation_error", None)
                
                if error:
                    session.status = InvestigationStatus.FAILED
                else:
                    session.metrics = metrics
                    session.evidence_graph = evidence_graph
                    session.status = InvestigationStatus.COMPLETED
                    
        except Exception as e:
            logger.error(f"Session {session.session_id} failed abruptly: {e}")
            session.status = InvestigationStatus.FAILED
            
        finally:
            session.completed_at = datetime.now(timezone.utc)
            
        return session
