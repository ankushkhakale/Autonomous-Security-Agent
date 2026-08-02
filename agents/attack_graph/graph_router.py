from typing import Callable, List, Literal, Optional

from pydantic import BaseModel, Field

from models.attack_graph import AttackGraph, AttackNode


class InvestigationState(BaseModel):
    current_node: Optional[str] = None
    visited_nodes: List[str] = Field(default_factory=list)
    completed: bool = False


class GraphRouter:
    """
    Deterministic state machine for traversing an AttackGraph.
    """

    def __init__(self, graph: AttackGraph):
        self.graph = graph
        self.state = InvestigationState(current_node=graph.start)

    def get_current_node(self) -> Optional[AttackNode]:
        if self.state.completed or not self.state.current_node:
            return None
        return self.graph.nodes.get(self.state.current_node)

    def process_decision(
        self, decision: Literal["YES", "NO", "UNCLEAR"]
    ) -> Optional[str]:
        """
        Accepts a decision for the current node and returns the ID of the next node.
        Updates internal InvestigationState.
        """
        if self.state.completed or not self.state.current_node:
            raise ValueError(
                "Cannot process decision: investigation is already "
                "completed or has no current node."
            )

        current_node_id = self.state.current_node
        node = self.graph.nodes[current_node_id]

        # Mark as visited if not already
        if current_node_id not in self.state.visited_nodes:
            self.state.visited_nodes.append(current_node_id)

        if decision == "YES":
            next_node_id = node.next
            if next_node_id is None:
                # Terminal node reached
                self.state.completed = True
                self.state.current_node = None
                return None
            else:
                # Move to next node
                self.state.current_node = next_node_id
                return next_node_id
        else:
            # NO or UNCLEAR halts the investigation path deterministically
            self.state.completed = True
            self.state.current_node = None
            return None


class GraphExecutor:
    """
    Executes one investigation step at a time using a decision provider.
    """

    def __init__(
        self,
        router: GraphRouter,
        decision_provider: Optional[
            Callable[[AttackNode], Literal["YES", "NO", "UNCLEAR"]]
        ] = None,
    ):
        self.router = router
        self.decision_provider = decision_provider or (lambda node: "YES")

    def step(self) -> Optional[str]:
        """
        Executes a single step: gets current node, gets decision, updates router.
        Returns the next node ID, or None if completed.
        """
        node = self.router.get_current_node()
        if not node:
            return None

        decision = self.decision_provider(node)
        return self.router.process_decision(decision)

    def run_to_completion(self):
        """
        Runs the graph traversal until completion.
        """
        while not self.router.state.completed:
            self.step()
