from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.models.domain import AgentType, AgentState

# --- Base Schemas ---

class BaseSchema(BaseModel):
    class Config:
        from_attributes = True # Equivalent to orm_mode = True in Pydantic V1

# --- User Schemas ---

class RoleResponse(BaseSchema):
    name: str
    description: Optional[str]
    permissions: List[str]

class UserResponse(BaseSchema):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    is_active: bool
    is_superuser: bool
    tenant_id: str
    created_at: datetime
    roles: List[RoleResponse] = []

# --- Agent Schemas ---

class AgentResponse(BaseSchema):
    id: str
    name: str
    description: Optional[str]
    agent_type: AgentType
    state: AgentState
    tenant_id: str
    owner_id: Optional[str]
    configuration: Optional[str]
    created_at: datetime

# --- Mission Schemas ---

class MissionResponse(BaseSchema):
    id: str
    agent_id: str
    command: str
    message: str
    payload: Optional[str]
    state: str
    risk_score: int
    guardian_approved: bool
    created_at: datetime

class Token(BaseSchema):
    access_token: str
    token_type: str
