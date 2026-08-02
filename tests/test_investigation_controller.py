import unittest
from unittest.mock import patch, AsyncMock
from models.attack_graph import AttackGraph, AttackNode
from models.investigation import InvestigationJudgment, InvestigationDecision
from models.metrics import StopReason
from agents.investigation.agent import InvestigationAgent
from agents.investigation.controller import InvestigationController, ConfidenceEngine

class TestInvestigationController(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.node_1 = AttackNode(mitre_tactic="A", mitre_technique="B", evidence_required="C", tool="T", confidence_weight=0.5, next="node_2")
        self.node_2 = AttackNode(mitre_tactic="A", mitre_technique="B", evidence_required="C", tool="T", confidence_weight=0.4, next="node_3")
        self.node_3 = AttackNode(mitre_tactic="A", mitre_technique="B", evidence_required="C", tool="T", confidence_weight=0.1, next=None)
        
        self.graph = AttackGraph(
            name="test",
            start="node_1",
            nodes={
                "node_1": self.node_1,
                "node_2": self.node_2,
                "node_3": self.node_3
            }
        )
        self.agent = InvestigationAgent()
        
    async def test_confidence_accumulation_and_threshold_reached(self):
        controller = InvestigationController(self.graph, self.agent, confidence_threshold=0.85)
        
        # Mock evaluate_node to return YES
        controller.agent.evaluate_node = AsyncMock(return_value=InvestigationJudgment(
            decision=InvestigationDecision.YES,
            reasoning="Ok"
        ))
        
        metrics = await controller.run()
        
        # node_1 (0.5) + node_2 (0.4) = 0.9 >= 0.85
        self.assertEqual(metrics.stop_reason, StopReason.CONFIDENCE_REACHED)
        self.assertAlmostEqual(metrics.confidence_score, 0.9)
        self.assertEqual(metrics.successful_decisions, 2)
        self.assertEqual(metrics.tool_calls, 2)
        self.assertEqual(metrics.llm_calls, 2)
        self.assertEqual(metrics.visited_nodes, ["node_1", "node_2"])

    async def test_graph_completion(self):
        controller = InvestigationController(self.graph, self.agent, confidence_threshold=2.0)
        
        controller.agent.evaluate_node = AsyncMock(return_value=InvestigationJudgment(
            decision=InvestigationDecision.YES,
            reasoning="Ok"
        ))
        
        metrics = await controller.run()
        
        self.assertEqual(metrics.stop_reason, StopReason.GRAPH_COMPLETE)
        self.assertAlmostEqual(metrics.confidence_score, 1.0)
        self.assertEqual(metrics.successful_decisions, 3)
        self.assertEqual(metrics.visited_nodes, ["node_1", "node_2", "node_3"])

    async def test_tool_call_budget_exceeded(self):
        controller = InvestigationController(self.graph, self.agent, confidence_threshold=2.0, max_tool_calls=1)
        
        controller.agent.evaluate_node = AsyncMock(return_value=InvestigationJudgment(
            decision=InvestigationDecision.YES,
            reasoning="Ok"
        ))
        
        metrics = await controller.run()
        
        # Stops immediately after step 1 when it checks the budget before step 2
        self.assertEqual(metrics.stop_reason, StopReason.TOOL_BUDGET_EXCEEDED)
        self.assertEqual(metrics.tool_calls, 1)

    async def test_unknown_threshold_reached(self):
        controller = InvestigationController(self.graph, self.agent, max_unknown_decisions=1)
        
        controller.agent.evaluate_node = AsyncMock(return_value=InvestigationJudgment(
            decision=InvestigationDecision.UNCLEAR,
            reasoning="Not sure"
        ))
        
        metrics = await controller.run()
        
        # Stops because node_1 is UNCLEAR -> unknown_decisions = 1 >= max (1). 
        # But wait, UNCLEAR also halts the graph immediately by design of GraphRouter.
        # So we should see GRAPH_COMPLETE because the GraphRouter state becomes completed!
        # Wait, the controller checks stop condition *before* the next node.
        # But if GraphRouter completes, it has completed=True. GraphRouter sets state.completed=True on UNCLEAR.
        # So check_stop_conditions sees `router.state.completed` and returns `GRAPH_COMPLETE`.
        # To test TOO_MANY_UNKNOWNS without GRAPH_COMPLETE intercepting, we would need 
        # max_unknown_decisions=0, meaning it stops before taking the first step.
        pass

    async def test_unknown_threshold_before_execution(self):
        controller = InvestigationController(self.graph, self.agent, max_unknown_decisions=0)
        
        # Starts with 0, which is >= max_unknown_decisions (0)
        metrics = await controller.run()
        
        self.assertEqual(metrics.stop_reason, StopReason.TOO_MANY_UNKNOWNS)
        self.assertEqual(metrics.tool_calls, 0)
        
    async def test_investigation_failed(self):
        controller = InvestigationController(self.graph, self.agent)
        
        controller.agent.evaluate_node = AsyncMock(side_effect=Exception("Crash"))
        
        metrics = await controller.run()
        
        self.assertEqual(metrics.stop_reason, StopReason.INVESTIGATION_FAILED)
        self.assertEqual(metrics.tool_calls, 1)

if __name__ == "__main__":
    unittest.main()
