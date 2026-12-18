from datetime import datetime

from pydantic import BaseModel


class AssignmentRequest(BaseModel):
    manager_id: int


class AssignmentResponse(BaseModel):
    id: int
    client_id: int
    manager_id: int
    assigned_at: datetime