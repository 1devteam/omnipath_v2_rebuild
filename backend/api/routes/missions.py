"""
Mission API Routes
Endpoints for mission execution and management.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import json

from backend.models.base import get_db
from backend.models.domain import Mission, Agent
from backend.middleware.auth.auth_middleware import require_authentication, require_permission, AuthContext
from backend.services.rbac.rbac_service import Permission
from backend.services.audit.audit_service import audit_service
from backend.agents.agent_factory import agent_factory


router = APIRouter()


# Request/Response Models

class MissionExecuteRequest(BaseModel):
    """Mission execution request."""
    agent_id: str
    command: str
    message: str
    payload: Optional[dict] = None


class MissionResponse(BaseModel):
    """Mission response."""
    id: str
    agent_id: str
    command: str
    state: str
    risk_score: int
    guardian_approved: bool
    created_at: str
    
    class Config:
        from_attributes = True


# Routes

@router.post("/execute", response_model=dict, status_code=status.HTTP_200_OK)
async def execute_mission(
    request: MissionExecuteRequest,
    auth_context: AuthContext = Depends(require_permission(Permission.MISSION_EXECUTE)),
    db: Session = Depends(get_db)
):
    """Execute a mission on an agent."""
    # Get agent
    agent = db.query(Agent).filter(
        Agent.id == request.agent_id,
        Agent.tenant_id == auth_context.tenant_id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    # Create mission record
    mission = Mission(
        agent_id=agent.id,
        command=request.command,
        message=request.message,
        payload=json.dumps(request.payload) if request.payload else None,
        state="pending"
    )
    
    db.add(mission)
    db.commit()
    db.refresh(mission)
    
    # Execute agent
    try:
        # Parse configuration
        config = json.loads(agent.configuration) if agent.configuration else {}
        mission_payload = {
            "command": request.command,
            "message": request.message,
            **(request.payload or {})
        }
        
        # Create agent instance
        agent_instance = agent_factory.create_agent(
            agent_type=agent.agent_type.value,
            agent_id=agent.id,
            agent_name=agent.name,
            tenant_id=agent.tenant_id,
            mission_payload=mission_payload,
            configuration=config
        )
        
        # Run agent
        from datetime import datetime
        mission.started_at = datetime.utcnow()
        mission.state = "running"
        db.commit()
        
        result = agent_instance.run()
        
        # Update mission with result
        mission.completed_at = datetime.utcnow()
        mission.state = "completed" if result["success"] else "failed"
        mission.result = json.dumps(result)
        
        # Update agent statistics
        agent.execution_count += 1
        if result["success"]:
            agent.success_count += 1
        else:
            agent.failure_count += 1
        agent.last_execution = datetime.utcnow()
        
        db.commit()
        
        # Log execution
        audit_service.log_mission_execution(
            db=db,
            mission_id=mission.id,
            agent_id=agent.id,
            tenant_id=auth_context.tenant_id,
            success=result["success"],
            details=result
        )
        
        return {
            "mission_id": mission.id,
            "agent_id": agent.id,
            "success": result["success"],
            "result": result
        }
        
    except Exception as e:
        mission.state = "failed"
        mission.error_message = str(e)
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Mission execution failed: {str(e)}"
        )


@router.get("/", response_model=List[MissionResponse])
async def list_missions(
    agent_id: Optional[str] = None,
    auth_context: AuthContext = Depends(require_permission(Permission.MISSION_READ)),
    db: Session = Depends(get_db)
):
    """List missions for the current tenant."""
    query = db.query(Mission).join(Agent).filter(Agent.tenant_id == auth_context.tenant_id)
    
    if agent_id:
        query = query.filter(Mission.agent_id == agent_id)
    
    missions = query.all()
    return missions


@router.get("/{mission_id}", response_model=MissionResponse)
async def get_mission(
    mission_id: str,
    auth_context: AuthContext = Depends(require_permission(Permission.MISSION_READ)),
    db: Session = Depends(get_db)
):
    """Get a specific mission."""
    mission = db.query(Mission).join(Agent).filter(
        Mission.id == mission_id,
        Agent.tenant_id == auth_context.tenant_id
    ).first()
    
    if not mission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mission not found"
        )
    
    return mission
