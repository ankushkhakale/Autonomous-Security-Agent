from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class StopReason(str, Enum):
    CONFIDENCE_REACHED = "CONFIDENCE_REACHED"
    GRAPH_COMPLETE = "GRAPH_COMPLETE"
    TOOL_BUDGET_EXCEEDED = "TOOL_BUDGET_EXCEEDED"
    TOO_MANY_UNKNOWNS = "TOO_MANY_UNKNOWNS"
    INVESTIGATION_FAILED = "INVESTIGATION_FAILED"


class InvestigationMetrics(BaseModel):
    confidence_score: float = 0.0
    visited_nodes: List[str] = Field(default_factory=list)
    successful_decisions: int = 0
    unknown_decisions: int = 0
    tool_calls: int = 0
    llm_calls: int = 0
    stop_reason: Optional[StopReason] = None
