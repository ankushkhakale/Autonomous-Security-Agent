import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from models.evidence_graph import EvidenceGraph
from models.metrics import InvestigationMetrics


class InvestigationStatus(str, Enum):
    STARTED = "STARTED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SessionReports(BaseModel):
    soc_report: Optional[str] = None
    executive_summary: Optional[str] = None

class InvestigationSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    status: InvestigationStatus = InvestigationStatus.STARTED
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    metrics: Optional[InvestigationMetrics] = None
    evidence_graph: Optional[EvidenceGraph] = None
    reports: SessionReports = Field(default_factory=SessionReports)
