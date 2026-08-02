import unittest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

class TestInvestigateEndpoint(unittest.TestCase):
    def test_investigate_valid_query(self):
        # We can only test the routing and Pydantic validation cleanly 
        # without mocking the LLM service entirely. If the LLM service is down,
        # it will return 503. If it is up, it will return 200.
        response = client.post("/investigate", json={"query": "test"})
        # We expect either a successful response or a 503 if the backend is down.
        self.assertIn(response.status_code, [200, 503])
        
        if response.status_code == 200:
            data = response.json()
            self.assertIn("response", data)
            self.assertIsInstance(data["response"], str)

    def test_investigate_invalid_query(self):
        # Missing 'query' field
        response = client.post("/investigate", json={"wrong_field": "test"})
        self.assertEqual(response.status_code, 422)

if __name__ == "__main__":
    unittest.main()
