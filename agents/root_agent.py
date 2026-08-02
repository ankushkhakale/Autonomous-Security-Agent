import os
from datetime import datetime, timezone
import logging

from google.antigravity import Agent, LocalAgentConfig
from models.session import InvestigationSession, InvestigationStatus
from agents.attack_graph.parser import load_attack_graph
from agents.investigation.agent import InvestigationAgent
from agents.investigation.controller import InvestigationController

logger = logging.getLogger(__name__)

DEFAULT_GRAPH_PATH = os.path.join(
    os.path.dirname(__file__), 
    "attack_graph", "graphs", "brute_force_lateral_movement.yaml"
)

class RootAgent:
    """
    Google ADK Root Agent that orchestrates the overall investigation session.
    Delegates the deterministic investigation walk to the Milestone 2 controller.
    """
    def __init__(self):
        # Even though we don't strictly need LLM capabilities at the root for M2 deterministic execution,
        # we set up a real ADK Agent here per the requirements ("real Google ADK Root Agent").
        self.config = LocalAgentConfig()
        
    async def run_investigation(self, query: str) -> InvestigationSession:
        """
        Starts an investigation session, executes it deterministically via the 
        InvestigationController, and returns the completed session state.
        """
        session = InvestigationSession(query=query)
        session.status = InvestigationStatus.RUNNING
        
        try:
            # We initialize the ADK agent context
            async with Agent(self.config) as agent:
                # Load the graph
                graph = load_attack_graph(DEFAULT_GRAPH_PATH)
                
                # Set up the deterministic M2 investigation logic
                inv_agent = InvestigationAgent()
                controller = InvestigationController(graph, inv_agent)
                
                logger.info(f"Starting ADK Root Agent session {session.session_id} for query: {query}")
                
                # Execute the graph walk
                metrics = await controller.run()
                
                # Record metrics and completion
                session.metrics = metrics
                session.status = InvestigationStatus.COMPLETED
                
        except Exception as e:
            logger.error(f"Session {session.session_id} failed: {e}")
            session.status = InvestigationStatus.FAILED
            
        finally:
            session.completed_at = datetime.now(timezone.utc)
            
        return session
