import uuid
from datetime import datetime, timezone
from typing import List

from pydantic import BaseModel, Field

from models.attack_graph import AttackNode
from models.investigation import InvestigationDecision


class EvidenceNode(BaseModel):
    node_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    attack_node_id: str
    attack_node: AttackNode
    evidence_summary: str
    decision: InvestigationDecision
    decision_reasoning: str = ""
    confidence_contribution: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EvidenceEdge(BaseModel):
    source_node_id: str
    target_node_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EvidenceGraph(BaseModel):
    session_id: str
    nodes: List[EvidenceNode] = Field(default_factory=list)
    edges: List[EvidenceEdge] = Field(default_factory=list)

    def add_node(self, node: EvidenceNode):
        self.nodes.append(node)

    def add_edge(self, source_id: str, target_id: str):
        self.edges.append(
            EvidenceEdge(source_node_id=source_id, target_node_id=target_id)
        )
