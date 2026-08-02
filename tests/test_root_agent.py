import unittest
from unittest.mock import patch, AsyncMock
from models.session import InvestigationStatus, InvestigationSession
from agents.root_agent import RootAgent
from models.metrics import StopReason
from models.investigation import InvestigationJudgment, InvestigationDecision

class TestRootAgent(unittest.IsolatedAsyncioTestCase):
    @patch('agents.root_agent.InvestigationController')
    @patch('agents.root_agent.load_attack_graph')
    @patch('agents.root_agent.Agent')
    async def test_root_agent_starts_session(self, mock_agent_cls, mock_load_graph, mock_controller_cls):
        # Setup mocks
        mock_graph = AsyncMock()
        mock_load_graph.return_value = mock_graph
        
        # Mock ADK agent context manager
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_controller_instance = AsyncMock()
        # Mock run to return dummy metrics
        dummy_metrics = AsyncMock()
        dummy_metrics.confidence_score = 0.75
        dummy_metrics.stop_reason = StopReason.CONFIDENCE_REACHED
        mock_controller_instance.run.return_value = dummy_metrics
        mock_controller_cls.return_value = mock_controller_instance
        
        root_agent = RootAgent()
        session = await root_agent.run_investigation("user query test")
        
        # Assertions
        self.assertIsInstance(session, InvestigationSession)
        self.assertEqual(session.query, "user query test")
        self.assertEqual(session.status, InvestigationStatus.COMPLETED)
        self.assertIsNotNone(session.completed_at)
        self.assertEqual(session.metrics.confidence_score, 0.75)
        self.assertEqual(session.metrics.stop_reason, StopReason.CONFIDENCE_REACHED)

    @patch('agents.root_agent.InvestigationController')
    @patch('agents.root_agent.load_attack_graph')
    @patch('agents.root_agent.Agent')
    async def test_root_agent_failure(self, mock_agent_cls, mock_load_graph, mock_controller_cls):
        # Setup mocks
        mock_graph = AsyncMock()
        mock_load_graph.return_value = mock_graph
        
        # Mock ADK agent context manager
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_controller_instance = AsyncMock()
        mock_controller_instance.run.side_effect = Exception("Controller crash")
        mock_controller_cls.return_value = mock_controller_instance
        
        root_agent = RootAgent()
        session = await root_agent.run_investigation("failing query test")
        
        self.assertEqual(session.status, InvestigationStatus.FAILED)
        self.assertIsNotNone(session.completed_at)

if __name__ == "__main__":
    unittest.main()
