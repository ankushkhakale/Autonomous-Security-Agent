import unittest
from unittest.mock import AsyncMock

from agents.investigation.controller import InvestigationController
from models.attack_graph import AttackGraph, AttackNode
from models.investigation import InvestigationDecision, InvestigationJudgment
from models.metrics import StopReason


class TestInvestigationController(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.node_1 = AttackNode(
            mitre_tactic="A",
            mitre_technique="B",
            evidence_required="C",
            tool="T",
            confidence_weight=0.5,
            next="node_2",
        )
        self.node_2 = AttackNode(
            mitre_tactic="A",
            mitre_technique="B",
            evidence_required="C",
            tool="T",
            confidence_weight=0.5,
            next=None,
        )

        self.graph = AttackGraph(
            name="test",
            start="node_1",
            nodes={"node_1": self.node_1, "node_2": self.node_2},
        )

        # We patch out the agent to avoid LLM calls
        self.agent = AsyncMock()

    async def test_confidence_accumulation_and_threshold_reached(self):
        self.agent.evaluate_node.return_value = InvestigationJudgment(
            decision=InvestigationDecision.YES, reasoning="Yes."
        )

        controller = InvestigationController(
            self.graph, self.agent, confidence_threshold=0.75
        )
        metrics, evidence_graph = await controller.run()

        self.assertEqual(metrics.stop_reason, StopReason.CONFIDENCE_REACHED)
        self.assertEqual(metrics.confidence_score, 1.0)
        self.assertEqual(metrics.successful_decisions, 2)
        self.assertEqual(metrics.tool_calls, 2)
        self.assertEqual(metrics.llm_calls, 2)
        self.assertListEqual(metrics.visited_nodes, ["node_1", "node_2"])

        # Test Evidence Graph
        self.assertEqual(len(evidence_graph.nodes), 2)
        self.assertEqual(len(evidence_graph.edges), 1)

    async def test_graph_completion(self):
        self.agent.evaluate_node.return_value = InvestigationJudgment(
            decision=InvestigationDecision.YES, reasoning="Yes."
        )
        controller = InvestigationController(
            self.graph, self.agent, confidence_threshold=1.5
        )
        metrics, evidence_graph = await controller.run()

        self.assertEqual(metrics.stop_reason, StopReason.GRAPH_COMPLETE)
        self.assertEqual(metrics.confidence_score, 1.0)

    async def test_tool_call_budget_exceeded(self):
        self.agent.evaluate_node.return_value = InvestigationJudgment(
            decision=InvestigationDecision.YES, reasoning="Yes."
        )
        # We make the graph loop to exceed budget
        self.node_2.next = "node_1"

        controller = InvestigationController(
            self.graph, self.agent, confidence_threshold=100.0, max_tool_calls=5
        )
        metrics, _ = await controller.run()

        self.assertEqual(metrics.stop_reason, StopReason.TOOL_BUDGET_EXCEEDED)
        self.assertEqual(metrics.tool_calls, 5)
        self.assertEqual(metrics.successful_decisions, 5)

    async def test_unknown_threshold_reached(self):
        self.agent.evaluate_node.return_value = InvestigationJudgment(
            decision=InvestigationDecision.UNCLEAR, reasoning="Ambiguous."
        )
        self.node_2.next = "node_1"

        controller = InvestigationController(
            self.graph, self.agent, confidence_threshold=100.0, max_unknown_decisions=1
        )
        metrics, _ = await controller.run()

        # UNCLEAR sets the router state to completed, so GRAPH_COMPLETE triggers first.
        self.assertEqual(metrics.stop_reason, StopReason.GRAPH_COMPLETE)
        self.assertEqual(metrics.unknown_decisions, 1)
        self.assertEqual(metrics.successful_decisions, 0)

    async def test_unknown_threshold_before_execution(self):
        self.agent.evaluate_node.return_value = InvestigationJudgment(
            decision=InvestigationDecision.UNCLEAR, reasoning="Ambiguous."
        )
        controller = InvestigationController(
            self.graph, self.agent, max_unknown_decisions=0
        )
        metrics, _ = await controller.run()

        self.assertEqual(metrics.stop_reason, StopReason.TOO_MANY_UNKNOWNS)
        self.assertEqual(metrics.unknown_decisions, 0)

    async def test_investigation_failed(self):
        self.agent.evaluate_node.side_effect = Exception("Crash")
        controller = InvestigationController(self.graph, self.agent)
        metrics, _ = await controller.run()

        self.assertEqual(metrics.stop_reason, StopReason.INVESTIGATION_FAILED)
        self.assertEqual(metrics.tool_calls, 1)


if __name__ == "__main__":
    unittest.main()
