import unittest
from unittest.mock import patch, AsyncMock, MagicMock
from models.session import InvestigationStatus, InvestigationSession
from agents.root_agent import RootAgent, start_investigation_workflow
from models.metrics import StopReason, InvestigationMetrics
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
        
        # Simulate that during chat(), the ADK tool was called and populated the context
        def mock_chat_side_effect(query):
            mock_ctx.get_state.side_effect = lambda k, d=None: dummy_metrics if k == "last_metrics" else None
            return AsyncMock()

        mock_agent_instance.chat.side_effect = mock_chat_side_effect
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

    @patch('agents.root_agent.Agent')
    async def test_root_agent_failure(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_ctx = MagicMock()
        
        def mock_chat_side_effect(query):
            mock_ctx.get_state.side_effect = lambda k, d=None: "Error string" if k == "investigation_error" else None
            return AsyncMock()

        mock_agent_instance.chat.side_effect = mock_chat_side_effect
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
        mock_controller_instance.run.return_value = dummy_metrics
        mock_controller_cls.return_value = mock_controller_instance
        
        mock_ctx = MagicMock()
        
        result_string = await start_investigation_workflow("alert!", mock_ctx)
        
        self.assertIn("GRAPH_COMPLETE", result_string)
        mock_ctx.set_state.assert_called_with("last_metrics", dummy_metrics)

if __name__ == "__main__":
    unittest.main()
