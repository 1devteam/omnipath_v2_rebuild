"""
Agent Factory
Factory pattern for creating agent instances.
"""
from typing import Dict, Any, Type
from .base.base_agent import BaseAgent
from .implementations.commander_agent import CommanderAgent
from .implementations.guardian_agent import GuardianAgent
from .implementations.archivist_agent import ArchivistAgent


class AgentFactory:
    """Factory for creating agent instances."""
    
    # Registry of agent types
    _agent_registry: Dict[str, Type[BaseAgent]] = {
        "commander": CommanderAgent,
        "guardian": GuardianAgent,
        "archivist": ArchivistAgent,
    }
    
    @classmethod
    def register_agent_type(cls, agent_type: str, agent_class: Type[BaseAgent]) -> None:
        """
        Register a new agent type.
        
        Args:
            agent_type: String identifier for the agent type
            agent_class: Agent class to register
        """
        cls._agent_registry[agent_type] = agent_class
    
    @classmethod
    def create_agent(
        cls,
        agent_type: str,
        agent_id: str,
        agent_name: str,
        tenant_id: str,
        mission_payload: Dict[str, Any],
        configuration: Dict[str, Any] = None
    ) -> BaseAgent:
        """
        Create an agent instance.
        
        Args:
            agent_type: Type of agent to create
            agent_id: Unique agent identifier
            agent_name: Human-readable agent name
            tenant_id: Tenant identifier
            mission_payload: Mission data
            configuration: Optional configuration
            
        Returns:
            Agent instance
            
        Raises:
            ValueError: If agent type is not registered
        """
        if agent_type not in cls._agent_registry:
            raise ValueError(f"Unknown agent type: {agent_type}")
        
        agent_class = cls._agent_registry[agent_type]
        
        return agent_class(
            agent_id=agent_id,
            agent_name=agent_name,
            tenant_id=tenant_id,
            mission_payload=mission_payload,
            configuration=configuration
        )
    
    @classmethod
    def get_available_types(cls) -> list[str]:
        """
        Get list of available agent types.
        
        Returns:
            List of registered agent type names
        """
        return list(cls._agent_registry.keys())


# Global factory instance
agent_factory = AgentFactory()
