from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TimeRange(BaseModel):
    start: Optional[datetime] = Field(None, description="Start time of the range")
    end: Optional[datetime] = Field(None, description="End time of the range")


class LogEvent(BaseModel):
    timestamp: datetime
    event_type: str
    action: str
    user: str
    src_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    port: Optional[int] = None
    command: Optional[str] = None


class SearchLogsOutput(BaseModel):
    hits: List[LogEvent]
    total: int
