from typing import Dict, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class AttackNode(BaseModel):
    mitre_tactic: str
    mitre_technique: str
    evidence_required: str
    tool: str
    confidence_weight: float = Field(ge=0.0, le=1.0)
    next: Optional[str] = None


class AttackGraph(BaseModel):
    name: str
    start: str
    nodes: Dict[str, AttackNode]

    @field_validator("nodes")
    @classmethod
    def validate_graph(
        cls, nodes: Dict[str, AttackNode], info
    ) -> Dict[str, AttackNode]:
        """Validate the graph structure (e.g. weights sum to 1.0)."""
        if not nodes:
            raise ValueError("Graph must contain at least one node")

        # We can only check weights if nodes exist
        total_weight = sum(node.confidence_weight for node in nodes.values())
        if not (0.99 <= total_weight <= 1.01):  # Allow small floating point variances
            raise ValueError(f"Confidence weights must sum to 1.0, got {total_weight}")

        # Check transitions (next node must exist)
        for node_id, node in nodes.items():
            if node.next is not None and node.next not in nodes:
                raise ValueError(
                    f"Node '{node_id}' transitions to non-existent node '{node.next}'"
                )

        return nodes

    @model_validator(mode="after")
    def validate_graph_structure(self) -> "AttackGraph":
        # Check start node
        if self.start not in self.nodes:
            raise ValueError(f"Start node '{self.start}' not found in nodes")
        return self
