import logging
from typing import Optional
from models.attack_graph import AttackGraph, AttackNode
from models.metrics import InvestigationMetrics, StopReason
from models.investigation import InvestigationDecision
from agents.attack_graph.graph_router import GraphRouter, GraphExecutor
from agents.investigation.agent import InvestigationAgent

logger = logging.getLogger(__name__)

class ConfidenceEngine:
    """
    Tracks investigation confidence and metrics.
    """
    def __init__(self):
        self.metrics = InvestigationMetrics()
        
    def record_decision(self, node: AttackNode, decision: InvestigationDecision):
        # We assume node ids are tracked by router; here we track tactics/techniques if needed, 
        # or just count them. Let's record the node ID in visited_nodes in controller or here.
        if decision == InvestigationDecision.YES:
            self.metrics.confidence_score += node.confidence_weight
            self.metrics.successful_decisions += 1
        elif decision == InvestigationDecision.UNCLEAR:
            self.metrics.unknown_decisions += 1
            
    def record_tool_call(self):
        self.metrics.tool_calls += 1
        
    def record_llm_call(self):
        self.metrics.llm_calls += 1


class InvestigationController:
    """
    Decides whether the investigation should continue or stop.
    Integrates with GraphExecutor and InvestigationAgent.
    """
    def __init__(
        self, 
        graph: AttackGraph, 
        agent: InvestigationAgent, 
        confidence_threshold: float = 0.75, 
        max_tool_calls: int = 12,
        max_unknown_decisions: int = 3
    ):
        self.graph = graph
        self.agent = agent
        self.router = GraphRouter(graph)
        self.executor = GraphExecutor(self.router)
        self.engine = ConfidenceEngine()
        
        self.confidence_threshold = confidence_threshold
        self.max_tool_calls = max_tool_calls
        self.max_unknown_decisions = max_unknown_decisions

    def check_stop_conditions(self) -> Optional[StopReason]:
        if self.engine.metrics.confidence_score >= self.confidence_threshold:
            return StopReason.CONFIDENCE_REACHED
            
        if self.router.state.completed:
            return StopReason.GRAPH_COMPLETE
            
        if self.engine.metrics.tool_calls >= self.max_tool_calls:
            return StopReason.TOOL_BUDGET_EXCEEDED
            
        if self.engine.metrics.unknown_decisions >= self.max_unknown_decisions:
            return StopReason.TOO_MANY_UNKNOWNS
            
        return None

    async def run(self) -> InvestigationMetrics:
        """
        Executes the investigation until a stop condition is met.
        """
        while True:
            # Check stop conditions before executing the next step
            stop_reason = self.check_stop_conditions()
            if stop_reason:
                self.engine.metrics.stop_reason = stop_reason
                logger.info(f"Investigation stopped: {stop_reason.value}. Confidence: {self.engine.metrics.confidence_score}")
                break
                
            current_node = self.router.get_current_node()
            if not current_node:
                self.engine.metrics.stop_reason = StopReason.GRAPH_COMPLETE
                break
                
            # Log the node we are visiting for metrics
            current_node_id = self.router.state.current_node
            if current_node_id and current_node_id not in self.engine.metrics.visited_nodes:
                self.engine.metrics.visited_nodes.append(current_node_id)
                
            # Record anticipated calls for evaluate_node
            self.engine.record_tool_call()
            self.engine.record_llm_call()
            
            try:
                # Async evaluate node
                judgment = await self.agent.evaluate_node(current_node)
            except Exception as e:
                logger.error(f"Investigation failed during node evaluation: {e}")
                self.engine.metrics.stop_reason = StopReason.INVESTIGATION_FAILED
                break
                
            self.engine.record_decision(current_node, judgment.decision)
            
            # Integrate with the synchronous GraphExecutor
            # We temporarily set the decision provider to return the judgment we just acquired
            self.executor.decision_provider = lambda n: judgment.decision.value
            self.executor.step()
            
        return self.engine.metrics
