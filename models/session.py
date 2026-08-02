import uuid
from enum import Enum
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Optional
from models.metrics import InvestigationMetrics
from models.evidence_graph import EvidenceGraph

class InvestigationStatus(str, Enum):
    STARTED = "STARTED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class InvestigationSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    status: InvestigationStatus = InvestigationStatus.STARTED
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    metrics: Optional[InvestigationMetrics] = None
    evidence_graph: Optional[EvidenceGraph] = None
