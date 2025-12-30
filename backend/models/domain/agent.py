"""
Agent Domain Models
Database models for the agent system.
"""
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Integer, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid
import enum

from ..base import Base


class AgentState(str, enum.Enum):
    """Agent lifecycle states."""
    PENDING = "pending"
    VALIDATING = "validating"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    SHUTTING_DOWN = "shutting_down"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"


class AgentType(str, enum.Enum):
    """Agent type classifications."""
    COMMANDER = "commander"
    GUARDIAN = "guardian"
    ARCHIVIST = "archivist"
    WORKER = "worker"
    CUSTOM = "custom"


class Agent(Base):
    """Agent model representing autonomous agents."""
    __tablename__ = "agents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text) # Added missing description field
    agent_type = Column(SQLEnum(AgentType), nullable=False, default=AgentType.WORKER)
    state = Column(SQLEnum(AgentState), nullable=False, default=AgentState.PENDING, index=True)
    
    # Tenant association
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True) # Added missing owner_id
    
    # Mission and configuration
    mission_payload = Column(Text)  # JSON string
    configuration = Column(Text)  # JSON string
    
    # Emotional state tracking
    emotional_state = Column(String(50), default="neutral")
    emotional_drift = Column(Integer, default=0)
    mood = Column(String(50), default="idle")
    
    # Execution tracking
    execution_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    last_execution = Column(DateTime(timezone=True))
    
    # Resource tracking
    memory_usage_mb = Column(Integer, default=0)
    execution_time_seconds = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    terminated_at = Column(DateTime(timezone=True))
    
    # Relationships
    tenant = relationship("Tenant", back_populates="agents")
    owner = relationship("User", back_populates="owned_agents") # Added relationship
    missions = relationship("Mission", back_populates="agent", cascade="all, delete-orphan")
    memory_entries = relationship("AgentMemory", back_populates="agent", cascade="all, delete-orphan")


class Mission(Base):
    """Mission execution records."""
    __tablename__ = "missions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    command = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    payload = Column(Text)  # JSON string
    
    # Execution tracking
    state = Column(String(50), nullable=False, default="pending", index=True)
    result = Column(Text)  # JSON string
    error_message = Column(Text)
    
    # Risk assessment
    risk_score = Column(Integer, default=0)
    guardian_approved = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    agent = relationship("Agent", back_populates="missions")


class AgentMemory(Base):
    """Agent memory storage for persistent state."""
    __tablename__ = "agent_memory"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    memory_type = Column(String(50), nullable=False, index=True)  # e.g., "core", "trace", "event"
    key = Column(String(255), nullable=False, index=True)
    value = Column(Text, nullable=False)  # JSON string
    
    # Memory metadata
    weight = Column(Integer, default=1)
    importance = Column(Integer, default=5)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    accessed_at = Column(DateTime(timezone=True))
    
    # Relationships
    agent = relationship("Agent", back_populates="memory_entries")
