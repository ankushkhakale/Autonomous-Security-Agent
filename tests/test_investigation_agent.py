import unittest
from unittest.mock import patch, AsyncMock, MagicMock
from models.attack_graph import AttackNode
from models.investigation import InvestigationJudgment, InvestigationDecision, InvestigationEvidence
from agents.investigation.agent import InvestigationAgent
from agents.attack_graph.graph_router import GraphExecutor, GraphRouter, AttackGraph

class TestInvestigationAgent(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.node = AttackNode(
            mitre_tactic="A", 
            mitre_technique="B", 
            evidence_required="C", 
            tool="T", 
            confidence_weight=1.0, 
            next=None
        )
        self.agent = InvestigationAgent()

    @patch("agents.investigation.agent.generate_completion", new_callable=AsyncMock)
    @patch("agents.investigation.agent.InvestigationAgent._gather_evidence", new_callable=AsyncMock)
    async def test_yes_response(self, mock_gather, mock_llm):
        mock_gather.return_value = InvestigationEvidence(query="Q", results="R")
        mock_llm.return_value = "YES\nThe evidence supports this."
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.YES)
        self.assertEqual(judgment.reasoning, "The evidence supports this.")

    @patch("agents.investigation.agent.generate_completion", new_callable=AsyncMock)
    @patch("agents.investigation.agent.InvestigationAgent._gather_evidence", new_callable=AsyncMock)
    async def test_no_response(self, mock_gather, mock_llm):
        mock_gather.return_value = InvestigationEvidence(query="Q", results="R")
        mock_llm.return_value = "NO\nNo evidence found."
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.NO)
        self.assertEqual(judgment.reasoning, "No evidence found.")

    @patch("agents.investigation.agent.generate_completion", new_callable=AsyncMock)
    @patch("agents.investigation.agent.InvestigationAgent._gather_evidence", new_callable=AsyncMock)
    async def test_unclear_response(self, mock_gather, mock_llm):
        mock_gather.return_value = InvestigationEvidence(query="Q", results="R")
        mock_llm.return_value = "UNCLEAR\nThe logs are ambiguous."
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.UNCLEAR)
        self.assertEqual(judgment.reasoning, "The logs are ambiguous.")

    @patch("agents.investigation.agent.generate_completion", new_callable=AsyncMock)
    @patch("agents.investigation.agent.InvestigationAgent._gather_evidence", new_callable=AsyncMock)
    async def test_invalid_llm_output(self, mock_gather, mock_llm):
        mock_gather.return_value = InvestigationEvidence(query="Q", results="R")
        mock_llm.return_value = "DEFINITELY\nSome weird answer."
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.UNCLEAR)
        self.assertEqual(judgment.reasoning, "Some weird answer.")

    async def test_empty_mcp_results_and_timeout(self):
        # Test that _gather_evidence handles exceptions cleanly and returns empty results.
        # Patch sse_client so it raises an Exception during `async with`
        # To do this safely for an async context manager, we mock __aenter__ to raise.
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(side_effect=Exception("MCP Timeout"))
        mock_cm.__aexit__ = AsyncMock()
        
        with patch("agents.investigation.agent.sse_client", return_value=mock_cm):
            evidence = await self.agent._gather_evidence(self.node)
            self.assertEqual(evidence.results, "[]")
            self.assertEqual(evidence.query, "C")

    @patch("agents.investigation.agent.generate_completion", new_callable=AsyncMock)
    @patch("agents.investigation.agent.InvestigationAgent._gather_evidence", new_callable=AsyncMock)
    def test_graph_executor_consumes_agent(self, mock_gather, mock_llm):
        import asyncio
        mock_gather.return_value = InvestigationEvidence(query="Q", results="R")
        mock_llm.return_value = "YES\nOk."
        
        graph = AttackGraph(
            name="test", start="node_1", 
            nodes={"node_1": self.node}
        )
        router = GraphRouter(graph)
        
        def decision_provider(n):
            judgment = asyncio.run(self.agent.evaluate_node(n))
            return judgment.decision.value

        executor = GraphExecutor(router, decision_provider=decision_provider)
        next_node = executor.step()
        self.assertIsNone(next_node)
        self.assertTrue(router.state.completed)

if __name__ == "__main__":
    unittest.main()
