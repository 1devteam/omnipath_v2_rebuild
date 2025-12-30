"""
Agent API Routes
Endpoints for agent management and operations.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from backend.models.base import get_db
from backend.models.domain import Agent, AgentType, AgentState
from backend.middleware.auth.auth_middleware import require_authentication, require_permission, AuthContext
from backend.services.rbac.rbac_service import Permission
from backend.services.audit.audit_service import audit_service


router = APIRouter()


# Request/Response Models

class AgentCreateRequest(BaseModel):
    """Agent creation request."""
    name: str
    agent_type: AgentType
    mission_payload: dict
    configuration: Optional[dict] = None


class AgentResponse(BaseModel):
    """Agent response."""
    id: str
    name: str
    agent_type: str
    state: str
    tenant_id: str
    emotional_state: str
    mood: str
    execution_count: int
    
    class Config:
        from_attributes = True


# Routes

@router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    request: AgentCreateRequest,
    auth_context: AuthContext = Depends(require_permission(Permission.AGENT_CREATE)),
    db: Session = Depends(get_db)
):
    """Create a new agent."""
    import json
    
    # Create agent
    agent = Agent(
        name=request.name,
        agent_type=request.agent_type,
        tenant_id=auth_context.tenant_id,
        mission_payload=json.dumps(request.mission_payload),
        configuration=json.dumps(request.configuration) if request.configuration else None,
        state=AgentState.PENDING
    )
    
    db.add(agent)
    db.commit()
    db.refresh(agent)
    
    # Log creation
    audit_service.log_agent_lifecycle(
        db=db,
        action="create",
        agent_id=agent.id,
        tenant_id=auth_context.tenant_id,
        user_id=auth_context.user_id,
        new_state={"name": agent.name, "type": agent.agent_type.value}
    )
    
    return agent


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    auth_context: AuthContext = Depends(require_permission(Permission.AGENT_READ)),
    db: Session = Depends(get_db)
):
    """List all agents for the current tenant."""
    agents = db.query(Agent).filter(Agent.tenant_id == auth_context.tenant_id).all()
    return agents


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    auth_context: AuthContext = Depends(require_permission(Permission.AGENT_READ)),
    db: Session = Depends(get_db)
):
    """Get a specific agent."""
    agent = db.query(Agent).filter(
        Agent.id == agent_id,
        Agent.tenant_id == auth_context.tenant_id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: str,
    auth_context: AuthContext = Depends(require_permission(Permission.AGENT_DELETE)),
    db: Session = Depends(get_db)
):
    """Delete an agent."""
    agent = db.query(Agent).filter(
        Agent.id == agent_id,
        Agent.tenant_id == auth_context.tenant_id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    # Log deletion
    audit_service.log_agent_lifecycle(
        db=db,
        action="delete",
        agent_id=agent.id,
        tenant_id=auth_context.tenant_id,
        user_id=auth_context.user_id,
        previous_state={"name": agent.name, "type": agent.agent_type.value}
    )
    
    db.delete(agent)
    db.commit()
    
    return None
