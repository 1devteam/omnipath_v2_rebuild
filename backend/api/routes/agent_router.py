from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.models.base import get_db
from backend.models.domain import Agent, AgentType, User, Mission
from backend.services.agent.agent_factory import AgentFactory
from backend.api.schemas import AgentResponse, MissionResponse
from pydantic import BaseModel
import json

agent_router = APIRouter()

# Placeholder for Pydantic schemas
class AgentCreate(BaseModel):
    name: str
    description: str
    agent_type: AgentType
    config: dict

@agent_router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def create_agent(agent_data: AgentCreate, db: Session = Depends(get_db)):
    # Simplified authentication for E2E test
    user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found for simulation")
        
    user_id = user.id
    tenant_id = user.tenant_id
    
    # Check if the agent type is valid
    if agent_data.agent_type not in AgentType:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid agent type")
    
    try:
        agent_factory = AgentFactory(db)
        new_agent = agent_factory.create_agent(
            name=agent_data.name,
            description=agent_data.description,
            agent_type=agent_data.agent_type,
            tenant_id=tenant_id,
            owner_id=user_id,
            config=agent_data.config
        )
        return new_agent
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

class MissionCreate(BaseModel):
    command: str
    message: str
    payload: dict

@agent_router.post("/{agent_id}/mission", response_model=MissionResponse, status_code=status.HTTP_202_ACCEPTED)
def execute_mission(agent_id: str, mission_data: MissionCreate, db: Session = Depends(get_db)):
    # Simplified mission execution for E2E test
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
        
    # Create a new mission record
    mission = Mission(
        agent_id=agent_id,
        command=mission_data.command,
        message=mission_data.message,
        payload=json.dumps(mission_data.payload) # Serialize dict to JSON string
    )
    
    db.add(mission)
    db.commit()
    db.refresh(mission)
    
    # Simulate async execution by returning the mission object
    return mission
