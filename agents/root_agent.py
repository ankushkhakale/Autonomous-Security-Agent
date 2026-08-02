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

logger = logging.getLogger(__name__)

DEFAULT_GRAPH_PATH = os.path.join(
    os.path.dirname(__file__), 
    "attack_graph", "graphs", "brute_force_lateral_movement.yaml"
)

async def start_investigation_workflow(query: str, ctx: ToolContext) -> str:
    """
    Executes a deterministic security investigation against the provided query/alert.
    
    Args:
        query: The user query or alert details to investigate.
        ctx: The injected tool context.
    """
    try:
        graph = load_attack_graph(DEFAULT_GRAPH_PATH)
        inv_agent = InvestigationAgent()
        controller = InvestigationController(graph, inv_agent)
        
        # Execute deterministic graph walk
        metrics = await controller.run()
        
        # Persist metrics in context state so the RootAgent can retrieve it later
        ctx.set_state("last_metrics", metrics)
        
        return (
            f"Investigation finished. Stop reason: {metrics.stop_reason.value if metrics.stop_reason else 'None'}. "
            f"Confidence score: {metrics.confidence_score}. "
            f"Visited nodes: {metrics.visited_nodes}. "
            f"Successful decisions: {metrics.successful_decisions}."
        )
    except Exception as e:
        logger.error(f"Investigation failed during tool execution: {e}")
        ctx.set_state("investigation_error", str(e))
        return f"Investigation failed with error: {str(e)}"


class RootAgent:
    """
    Google ADK Root Agent that orchestrates the overall investigation session.
    It converses with the user and dynamically calls the investigation tool.
    """
    def __init__(self):
        # The ADK Agent is configured with the tool required to run the deterministic M2 logic.
        self.config = LocalAgentConfig(
            tools=[start_investigation_workflow],
            system_instructions=(
                "You are the SENTINEL Root Agent. "
                "Your job is to orchestrate security investigations. "
                "Whenever a user asks you to investigate an alert, you MUST use the "
                "start_investigation_workflow tool to perform the investigation, then report "
                "the results back to the user clearly."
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
            
            # The ADK Agent actually processes the query, decides to call the tool, and formulates a response.
            async with Agent(self.config) as agent:
                # Retrieve the tool context to share state with tools
                ctx = agent.context.tool_context
                
                # Initiate conversation with ADK Agent
                response = await agent.chat(query)
                
                # ADK execution is done. Try to fetch metrics saved by the tool.
                metrics: InvestigationMetrics = ctx.get_state("last_metrics", None)
                error: str = ctx.get_state("investigation_error", None)
                
                if error:
                    session.status = InvestigationStatus.FAILED
                else:
                    session.metrics = metrics
                    session.status = InvestigationStatus.COMPLETED
                    
        except Exception as e:
            logger.error(f"Session {session.session_id} failed abruptly: {e}")
            session.status = InvestigationStatus.FAILED
            
        finally:
            session.completed_at = datetime.now(timezone.utc)
            
        return session
