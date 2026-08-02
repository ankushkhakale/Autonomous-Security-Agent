import unittest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from api.main import app
from models.evidence_graph import EvidenceGraph
from models.metrics import StopReason
import uuid

class TestEvidenceGraphApi(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        
    @patch("agents.root_agent.Agent")
    def test_investigation_and_evidence_graph(self, mock_agent_cls):
        # Mock ADK agent and context
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_ctx = MagicMock()
        dummy_metrics = MagicMock()
        dummy_metrics.stop_reason = StopReason.CONFIDENCE_REACHED
        dummy_metrics.confidence_score = 1.0
        
        dummy_graph = EvidenceGraph(session_id="dummy")
        
        def mock_ctx_get_state(k, d=None):
            if k == "last_metrics": return dummy_metrics
            if k == "evidence_graph": return dummy_graph
            if k == "session_id": return "dummy"
            return None
            
        mock_ctx.get_state.side_effect = mock_ctx_get_state

        mock_agent_instance.chat.return_value = AsyncMock()
        mock_agent_instance.context.tool_context = mock_ctx
        
        # Trigger an investigation to generate a session
        response = self.client.post("/investigate", json={"query": "test query"})
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn("session_id", data)
        session_id = data["session_id"]
        
        # Now fetch the evidence graph
        graph_resp = self.client.get(f"/session/{session_id}/graph")
        self.assertEqual(graph_resp.status_code, 200)
        
        graph_data = graph_resp.json()
        self.assertEqual(graph_data["session_id"], "dummy") # Mocked graph has 'dummy'
        self.assertIn("nodes", graph_data)
        self.assertIn("edges", graph_data)
        
    def test_invalid_session_handling(self):
        # Fetching a non-existent session
        fake_id = str(uuid.uuid4())
        response = self.client.get(f"/session/{fake_id}/graph")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Session not found.")

if __name__ == "__main__":
    unittest.main()
