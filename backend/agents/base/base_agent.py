"""
Base Agent Class
Abstract base class for all Omnipath agents with lifecycle management.
"""
import abc
import logging
from typing import Any, Dict, Optional
from datetime import datetime
from enum import Enum

from backend.models.domain import AgentState


logger = logging.getLogger(__name__)


class AgentLifecycleHook:
    """Lifecycle hooks for agent execution."""
    
    def on_validate(self) -> None:
        """Called before validation."""
        pass
    
    def on_initialize(self) -> None:
        """Called before initialization."""
        pass
    
    def on_execute(self) -> None:
        """Called before execution."""
        pass
    
    def on_success(self, result: Any) -> None:
        """Called after successful execution."""
        pass
    
    def on_failure(self, error: Exception) -> None:
        """Called after failed execution."""
        pass
    
    def on_shutdown(self) -> None:
        """Called before shutdown."""
        pass


class BaseAgent(abc.ABC):
    """
    Abstract base class for all Omnipath agents.
    
    Provides:
    - State machine for agent lifecycle
    - Validation, initialization, execution, and shutdown hooks
    - Error handling and recovery
    - Resource management
    - Dependency injection support
    """
    
    def __init__(
        self,
        agent_id: str,
        agent_name: str,
        tenant_id: str,
        mission_payload: Dict[str, Any],
        configuration: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the base agent.
        
        Args:
            agent_id: Unique agent identifier
            agent_name: Human-readable agent name
            tenant_id: Tenant identifier for multi-tenancy
            mission_payload: Mission data for execution
            configuration: Optional agent configuration
        """
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.tenant_id = tenant_id
        self.mission_payload = mission_payload
        self.configuration = configuration or {}
        
        # State management
        self.state = AgentState.PENDING
        self.initialized = False
        self.terminated = False
        
        # Execution tracking
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.execution_result: Optional[Any] = None
        self.execution_error: Optional[Exception] = None
        
        # Logging
        self.logger = logger.getChild(f"{self.__class__.__name__}[{agent_id}]")
        
        # Lifecycle hooks
        self.hooks = AgentLifecycleHook()
    
    def run(self) -> Dict[str, Any]:
        """
        Execute the complete agent lifecycle.
        
        Returns:
            Dictionary containing execution result and metadata
            
        Raises:
            Exception: If validation or execution fails
        """
        self.logger.info(f"Starting agent lifecycle for '{self.agent_name}'")
        self.start_time = datetime.utcnow()
        
        try:
            # Validation phase
            self._transition_state(AgentState.VALIDATING)
            self.hooks.on_validate()
            
            if not self.validate_mission():
                self.state = AgentState.FAILED
                raise ValueError(f"Mission validation failed for agent '{self.agent_id}'")
            
            self.logger.info("Mission validation successful")
            
            # Initialization phase
            self._transition_state(AgentState.INITIALIZING)
            self.hooks.on_initialize()
            self.initialize()
            self.initialized = True
            
            self.logger.info("Agent initialization complete")
            
            # Execution phase
            self._transition_state(AgentState.RUNNING)
            self.hooks.on_execute()
            
            result = self.execute_mission()
            self.execution_result = result
            
            # Success handling
            self._transition_state(AgentState.COMPLETED)
            self.hooks.on_success(result)
            
            self.logger.info("Mission execution completed successfully")
            
            return {
                "success": True,
                "result": result,
                "agent_id": self.agent_id,
                "state": self.state.value,
                "execution_time_seconds": self._get_execution_time()
            }
            
        except Exception as e:
            # Failure handling
            self.execution_error = e
            self._transition_state(AgentState.FAILED)
            self.hooks.on_failure(e)
            
            self.logger.exception(f"Mission execution failed: {str(e)}")
            
            return {
                "success": False,
                "error": str(e),
                "agent_id": self.agent_id,
                "state": self.state.value,
                "execution_time_seconds": self._get_execution_time()
            }
            
        finally:
            # Shutdown phase
            self._transition_state(AgentState.SHUTTING_DOWN)
            self.hooks.on_shutdown()
            self.shutdown()
            self.terminated = True
            
            self._transition_state(AgentState.TERMINATED)
            self.end_time = datetime.utcnow()
            
            self.logger.info("Agent lifecycle completed")
    
    def _transition_state(self, new_state: AgentState) -> None:
        """
        Transition agent to a new state.
        
        Args:
            new_state: Target state
        """
        old_state = self.state
        self.state = new_state
        self.logger.debug(f"State transition: {old_state.value} -> {new_state.value}")
    
    def _get_execution_time(self) -> float:
        """
        Calculate execution time in seconds.
        
        Returns:
            Execution time in seconds
        """
        if not self.start_time:
            return 0.0
        
        end = self.end_time or datetime.utcnow()
        delta = end - self.start_time
        return delta.total_seconds()
    
    # Abstract methods to be implemented by subclasses
    
    @abc.abstractmethod
    def validate_mission(self) -> bool:
        """
        Validate the mission payload before execution.
        
        Returns:
            True if valid, False otherwise
        """
        pass
    
    def initialize(self) -> None:
        """
        Initialize agent resources and dependencies.
        Override this method to add custom initialization logic.
        """
        pass
    
    @abc.abstractmethod
    def execute_mission(self) -> Any:
        """
        Execute the core mission logic.
        
        Returns:
            Mission execution result
        """
        pass
    
    def shutdown(self) -> None:
        """
        Clean up resources and perform teardown.
        Override this method to add custom shutdown logic.
        """
        pass
    
    # Utility methods
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        return self.configuration.get(key, default)
    
    def log_info(self, message: str) -> None:
        """Log an info message."""
        self.logger.info(message)
    
    def log_warning(self, message: str) -> None:
        """Log a warning message."""
        self.logger.warning(message)
    
    def log_error(self, message: str) -> None:
        """Log an error message."""
        self.logger.error(message)
