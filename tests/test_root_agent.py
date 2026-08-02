import unittest
from unittest.mock import patch, AsyncMock, MagicMock, call
from models.session import InvestigationStatus, InvestigationSession
from agents.root_agent import RootAgent, investigate_workflow
from models.metrics import StopReason, InvestigationMetrics
from models.evidence_graph import EvidenceGraph
from google.antigravity import ToolContext

class TestRootAgent(unittest.IsolatedAsyncioTestCase):
    @patch('agents.root_agent.Agent')
    async def test_root_agent_starts_session(self, mock_agent_cls):
        # Mock ADK agent and context
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        # Setup tool context
        mock_ctx = MagicMock()
        
        dummy_metrics = InvestigationMetrics()
        dummy_metrics.confidence_score = 0.75
        dummy_metrics.stop_reason = StopReason.CONFIDENCE_REACHED
        
        dummy_graph = EvidenceGraph(session_id="dummy")
        
        # Simulate that during chat(), the ADK tool was called and populated the context
        def mock_ctx_get_state(k, d=None):
            if k == "last_metrics": return dummy_metrics
            if k == "evidence_graph": return dummy_graph
            if k == "session_id": return "dummy"
            return None
            
        mock_ctx.get_state.side_effect = mock_ctx_get_state

        mock_agent_instance.chat.return_value = AsyncMock()
        mock_agent_instance.context.tool_context = mock_ctx
        
        root_agent = RootAgent()
        session = await root_agent.run_investigation("user query test")
        
        # Assertions
        self.assertIsInstance(session, InvestigationSession)
        self.assertEqual(session.query, "user query test")
        self.assertEqual(session.status, InvestigationStatus.COMPLETED)
        self.assertIsNotNone(session.completed_at)
        self.assertEqual(session.metrics.confidence_score, 0.75)
        self.assertEqual(session.metrics.stop_reason, StopReason.CONFIDENCE_REACHED)
        self.assertIs(session.evidence_graph, dummy_graph)

    @patch('agents.root_agent.Agent')
    async def test_root_agent_failure(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_ctx = MagicMock()
        
        def mock_ctx_get_state(k, d=None):
            if k == "investigation_error": return "Error string"
            return None

        mock_ctx.get_state.side_effect = mock_ctx_get_state
        mock_agent_instance.chat.return_value = AsyncMock()
        mock_agent_instance.context.tool_context = mock_ctx
        
        root_agent = RootAgent()
        session = await root_agent.run_investigation("failing query test")
        
        self.assertEqual(session.status, InvestigationStatus.FAILED)
        self.assertIsNotNone(session.completed_at)
        
    @patch('agents.root_agent.InvestigationController')
    @patch('agents.root_agent.load_attack_graph')
    async def test_tool_execution(self, mock_load_graph, mock_controller_cls):
        # Test the tool directly to ensure it instantiates M2 components correctly
        mock_controller_instance = AsyncMock()
        dummy_metrics = InvestigationMetrics()
        dummy_metrics.confidence_score = 1.0
        dummy_metrics.stop_reason = StopReason.GRAPH_COMPLETE
        
        dummy_graph = EvidenceGraph(session_id="dummy")
        
        mock_controller_instance.run.return_value = (dummy_metrics, dummy_graph)
        mock_controller_cls.return_value = mock_controller_instance
        
        mock_ctx = MagicMock()
        
        result_string = await investigate_workflow("alert!", mock_ctx)
        
        self.assertIn("GRAPH_COMPLETE", result_string)
        mock_ctx.set_state.assert_has_calls([
            call("last_metrics", dummy_metrics),
            call("evidence_graph", dummy_graph)
        ])

if __name__ == "__main__":
    unittest.main()
