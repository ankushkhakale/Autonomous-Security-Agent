from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TimeRange(BaseModel):
    start: Optional[datetime] = Field(None, description="Start time of the range")
    end: Optional[datetime] = Field(None, description="End time of the range")


class LogEvent(BaseModel):
    """Flexible log event — accepts any extra fields via model_config extra='allow'."""
    model_config = {"extra": "allow"}

    timestamp: datetime
    event_type: str
    action: str
    user: str
    src_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    port: Optional[int] = None
    dest_port: Optional[int] = None
    command: Optional[str] = None
    command_line: Optional[str] = None
    file_path: Optional[str] = None
    bytes_read: Optional[int] = None
    bytes_sent: Optional[int] = None
    process_name: Optional[str] = None
    protocol: Optional[str] = None


class SearchLogsOutput(BaseModel):
    hits: List[LogEvent]
    total: int
