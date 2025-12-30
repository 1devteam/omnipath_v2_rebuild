from sqlalchemy.orm import Session
from backend.models.domain import Agent, AgentType
from .base_agent import BaseAgent
from .commander_agent import CommanderAgent
from .guardian_agent import GuardianAgent
import json

class AgentFactory:
    def __init__(self, db: Session):
        self.db = db

    def create_agent(self, name: str, description: str, agent_type: AgentType, tenant_id: str, owner_id: str, config: dict) -> Agent:
        agent = Agent(
            name=name,
            description=description,
            agent_type=agent_type,
            tenant_id=tenant_id,
            owner_id=owner_id,
            configuration=json.dumps(config) # Serialize dict to JSON string for storage
        )
        self.db.add(agent)
        self.db.commit()
        self.db.refresh(agent)
        return agent

    def get_agent_instance(self, agent_model: Agent):
        if agent_model.agent_type == AgentType.COMMANDER:
            return CommanderAgent(self.db, agent_model)
        elif agent_model.agent_type == AgentType.GUARDIAN:
            return GuardianAgent(self.db, agent_model)
        else:
            return BaseAgent(self.db, agent_model)
