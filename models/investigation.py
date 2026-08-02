from enum import Enum

from pydantic import BaseModel, Field


class InvestigationDecision(str, Enum):
    YES = "YES"
    NO = "NO"
    UNCLEAR = "UNCLEAR"


class InvestigationEvidence(BaseModel):
    query: str
    results: str


class InvestigationJudgment(BaseModel):
    decision: InvestigationDecision
    reasoning: str = Field(..., min_length=1)
