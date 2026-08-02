import os
import tempfile
import unittest
from pathlib import Path

from agents.attack_graph.parser import GraphParseError, load_attack_graph
from models.attack_graph import AttackGraph


class TestAttackGraphParser(unittest.TestCase):
    def setUp(self):
        # Determine the path to the real graph from the project root
        self.project_root = Path(__file__).parent.parent
        self.real_graph_path = (
            self.project_root
            / "agents"
            / "attack_graph"
            / "graphs"
            / "brute_force_lateral_movement.yaml"
        )

    def test_graph_loads_successfully(self):
        graph = load_attack_graph(self.real_graph_path)
        self.assertIsInstance(graph, AttackGraph)
        self.assertEqual(graph.name, "brute_force_lateral_movement")
        self.assertEqual(graph.start, "brute_force_attempt")

    def test_all_four_nodes_exist(self):
        graph = load_attack_graph(self.real_graph_path)
        expected_nodes = {
            "brute_force_attempt",
            "auth_success",
            "privilege_escalation",
            "lateral_movement",
        }
        self.assertEqual(set(graph.nodes.keys()), expected_nodes)

    def test_node_ordering(self):
        graph = load_attack_graph(self.real_graph_path)

        # Verify the sequence
        node1 = graph.nodes["brute_force_attempt"]
        self.assertEqual(node1.next, "auth_success")

        node2 = graph.nodes["auth_success"]
        self.assertEqual(node2.next, "privilege_escalation")

        node3 = graph.nodes["privilege_escalation"]
        self.assertEqual(node3.next, "lateral_movement")

    def test_terminal_node_detected(self):
        graph = load_attack_graph(self.real_graph_path)
        node4 = graph.nodes["lateral_movement"]
        self.assertIsNone(node4.next)

    def test_confidence_weights_parsed(self):
        graph = load_attack_graph(self.real_graph_path)
        # Check weights of the specific nodes
        self.assertEqual(graph.nodes["brute_force_attempt"].confidence_weight, 0.20)
        self.assertEqual(graph.nodes["auth_success"].confidence_weight, 0.25)
        self.assertEqual(graph.nodes["privilege_escalation"].confidence_weight, 0.25)
        self.assertEqual(graph.nodes["lateral_movement"].confidence_weight, 0.30)

        # Their sum should be 1.0
        # (handled in validation, but good to check parsed values)
        total_weight = sum(n.confidence_weight for n in graph.nodes.values())
        self.assertAlmostEqual(total_weight, 1.0)

    def test_invalid_yaml_fails(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".yaml") as f:
            f.write(
                "name: test\nstart: missing_node\nnodes:\n  n1:\n"
                "    mitre_tactic: A\n    mitre_technique: B\n"
                "    evidence_required: C\n    tool: D\n"
                "    confidence_weight: 1.0\n    next: null"
            )
            temp_path = f.name

        try:
            with self.assertRaises(GraphParseError) as cm:
                load_attack_graph(temp_path)
            # The start node "missing_node" is not in nodes
            self.assertIn("Start node 'missing_node' not found", str(cm.exception))
        finally:
            os.unlink(temp_path)

    def test_invalid_yaml_syntax_fails(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".yaml") as f:
            f.write("invalid: [yaml: :")
            temp_path = f.name

        try:
            with self.assertRaises(GraphParseError) as cm:
                load_attack_graph(temp_path)
            self.assertIn("Invalid YAML syntax", str(cm.exception))
        finally:
            os.unlink(temp_path)

    def test_invalid_weights_fails(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".yaml") as f:
            f.write(
                "name: test\nstart: n1\nnodes:\n  n1:\n"
                "    mitre_tactic: A\n    mitre_technique: B\n"
                "    evidence_required: C\n    tool: D\n"
                "    confidence_weight: 0.5\n    next: null"
            )
            temp_path = f.name

        try:
            with self.assertRaises(GraphParseError) as cm:
                load_attack_graph(temp_path)
            self.assertIn("Confidence weights must sum to 1.0", str(cm.exception))
        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    unittest.main()
