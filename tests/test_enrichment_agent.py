import unittest
from unittest.mock import patch, AsyncMock
from agents.enrichment.agent import EnrichmentAgent

class TestEnrichmentAgent(unittest.IsolatedAsyncioTestCase):
    @patch("agents.enrichment.agent.Agent")
    async def test_enrich(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_response = AsyncMock()
        mock_response.text.return_value = "Enriched details: IP 1.2.3.4 is known malicious."
        mock_agent_instance.chat.return_value = mock_response
        
        agent = EnrichmentAgent()
        result = await agent.enrich("IP 1.2.3.4")
        
        self.assertEqual(result, "Enriched details: IP 1.2.3.4 is known malicious.")
        mock_agent_instance.chat.assert_called_with("Please enrich this context: IP 1.2.3.4")
        
    @patch("agents.enrichment.agent.Agent")
    async def test_enrich_failure(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_agent_instance.chat.side_effect = Exception("MCP Error")
        
        agent = EnrichmentAgent()
        result = await agent.enrich("IP 1.2.3.4")
        
        self.assertEqual(result, "Failed to fetch enrichment data.")

if __name__ == "__main__":
    unittest.main()
