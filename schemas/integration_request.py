from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from utils import get_current_datetime_in_utc


class CreateIntegrationRequest(BaseModel):
    action: str
    clubId: str
    status: str = "pending"
    additionalInfo: Dict[str, Any]
    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
