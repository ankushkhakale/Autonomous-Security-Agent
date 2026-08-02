import unittest
from unittest.mock import patch, AsyncMock
from models.attack_graph import AttackNode
from models.investigation import InvestigationJudgment, InvestigationDecision
from agents.investigation.agent import InvestigationAgent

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

    @patch("agents.investigation.agent.Agent")
    async def test_yes_response(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_response = AsyncMock()
        mock_response.text.return_value = "YES\nThe evidence supports this."
        mock_agent_instance.chat.return_value = mock_response
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.YES)
        self.assertEqual(judgment.reasoning, "The evidence supports this.")

    @patch("agents.investigation.agent.Agent")
    async def test_no_response(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_response = AsyncMock()
        mock_response.text.return_value = "NO\nNo evidence found."
        mock_agent_instance.chat.return_value = mock_response
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.NO)
        self.assertEqual(judgment.reasoning, "No evidence found.")

    @patch("agents.investigation.agent.Agent")
    async def test_unclear_response(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_response = AsyncMock()
        mock_response.text.return_value = "UNCLEAR\nThe logs are ambiguous."
        mock_agent_instance.chat.return_value = mock_response
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.UNCLEAR)
        self.assertEqual(judgment.reasoning, "The logs are ambiguous.")

    @patch("agents.investigation.agent.Agent")
    async def test_invalid_llm_output(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_response = AsyncMock()
        mock_response.text.return_value = "DEFINITELY\nSome weird answer."
        mock_agent_instance.chat.return_value = mock_response
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.UNCLEAR)
        self.assertEqual(judgment.reasoning, "Some weird answer.")

    @patch("agents.investigation.agent.Agent")
    async def test_investigation_agent_failure(self, mock_agent_cls):
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value.__aenter__.return_value = mock_agent_instance
        
        mock_agent_instance.chat.side_effect = Exception("ADK agent failed")
        
        judgment = await self.agent.evaluate_node(self.node)
        self.assertEqual(judgment.decision, InvestigationDecision.UNCLEAR)
        self.assertEqual(judgment.reasoning, "LLM or validation failure.")

if __name__ == "__main__":
    unittest.main()
