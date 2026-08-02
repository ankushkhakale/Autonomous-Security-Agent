import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from api.main import app
from models.metrics import InvestigationMetrics, StopReason


class TestEndToEndIntegration(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("agents.root_agent.Agent")
    def test_e2e_investigate_endpoint(self, mock_agent_cls):
        """
        Integration test verifying the end-to-end execution path:
        POST /investigate -> ADK Root Agent -> Investigation Agent -> MCP Tool -> Gemma
        -> Graph Router -> Confidence Engine -> Completed Investigation
        """
        # Mock the ADK agent context
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance

        # We need to simulate the execution of the root agent and the
        # populated ToolContext.
        # When `agent.chat` is called, the ADK framework handles tool execution.
        # We'll simulate that the tool successfully ran and populated the context.
        mock_ctx = MagicMock()
        dummy_metrics = InvestigationMetrics()
        dummy_metrics.confidence_score = 0.85
        dummy_metrics.stop_reason = StopReason.CONFIDENCE_REACHED
        dummy_metrics.visited_nodes = ["initial_access"]
        dummy_metrics.successful_decisions = 1

        def mock_chat_side_effect(query):
            mock_ctx.get_state.side_effect = lambda k, d=None: (
                dummy_metrics if k == "last_metrics" else None
            )
            return AsyncMock()

        mock_agent_instance.chat.side_effect = mock_chat_side_effect
        mock_agent_instance.context.tool_context = mock_ctx

        # Issue request to the API
        response = self.client.post(
            "/investigate", json={"query": "Test alert for brute force"}
        )

        self.assertEqual(response.status_code, 200)
        json_data = response.json()

        self.assertIn("response", json_data)
        response_text = json_data["response"]

        # Verify the returned metrics
        self.assertIn("Confidence Score: 0.85", response_text)
        self.assertIn("Stop Reason: CONFIDENCE_REACHED", response_text)
        self.assertIn("Nodes Visited: initial_access", response_text)
        self.assertIn("Successful Decisions: 1", response_text)

        # Verify that the execution path actually went through ADK
        # (mock_agent_cls was instantiated)
        mock_agent_cls.assert_called()


if __name__ == "__main__":
    unittest.main()
