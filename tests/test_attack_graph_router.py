import unittest

from agents.attack_graph.graph_router import (
    GraphExecutor,
    GraphRouter,
)
from models.attack_graph import AttackGraph, AttackNode


class TestAttackGraphRouter(unittest.TestCase):
    def setUp(self):
        self.mock_graph = AttackGraph(
            name="test_graph",
            start="node_1",
            nodes={
                "node_1": AttackNode(
                    mitre_tactic="A",
                    mitre_technique="B",
                    evidence_required="C",
                    tool="T",
                    confidence_weight=0.5,
                    next="node_2",
                ),
                "node_2": AttackNode(
                    mitre_tactic="A",
                    mitre_technique="B",
                    evidence_required="C",
                    tool="T",
                    confidence_weight=0.5,
                    next=None,
                ),
            },
        )

    def test_yes_transitions_and_terminal_node(self):
        router = GraphRouter(self.mock_graph)
        executor = GraphExecutor(router, decision_provider=lambda n: "YES")

        # Starts at node_1
        self.assertEqual(router.state.current_node, "node_1")
        self.assertFalse(router.state.completed)
        self.assertEqual(len(router.state.visited_nodes), 0)

        # Step 1: node_1 -> YES -> node_2
        next_node = executor.step()
        self.assertEqual(next_node, "node_2")
        self.assertEqual(router.state.current_node, "node_2")
        self.assertIn("node_1", router.state.visited_nodes)
        self.assertFalse(router.state.completed)

        # Step 2: node_2 -> YES -> None (terminal)
        next_node = executor.step()
        self.assertIsNone(next_node)
        self.assertTrue(router.state.completed)
        self.assertIsNone(router.state.current_node)
        self.assertIn("node_2", router.state.visited_nodes)

        # Executing again should do nothing and return None
        self.assertIsNone(executor.step())

    def test_no_transitions_halt_execution(self):
        router = GraphRouter(self.mock_graph)
        executor = GraphExecutor(router, decision_provider=lambda n: "NO")

        # Step 1: node_1 -> NO -> Halt
        next_node = executor.step()
        self.assertIsNone(next_node)
        self.assertTrue(router.state.completed)
        self.assertIsNone(router.state.current_node)
        self.assertIn("node_1", router.state.visited_nodes)
        # node_2 should not be visited
        self.assertNotIn("node_2", router.state.visited_nodes)

    def test_invalid_transitions_fail_cleanly(self):
        router = GraphRouter(self.mock_graph)
        # Manually complete the state to test exception
        router.state.completed = True

        with self.assertRaisesRegex(ValueError, "Cannot process decision"):
            router.process_decision("YES")

    def test_run_to_completion(self):
        router = GraphRouter(self.mock_graph)
        executor = GraphExecutor(router, decision_provider=lambda n: "YES")

        executor.run_to_completion()
        self.assertTrue(router.state.completed)
        self.assertEqual(router.state.visited_nodes, ["node_1", "node_2"])


if __name__ == "__main__":
    unittest.main()
