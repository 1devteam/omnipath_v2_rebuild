"""
Audit Log Domain Model
Immutable audit trail for compliance and security.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from ..base import Base


class AuditLog(Base):
    """Immutable audit log for all critical system events."""
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Event classification
    event_type = Column(String(100), nullable=False, index=True)
    event_category = Column(String(50), nullable=False, index=True)  # auth, agent, mission, config, etc.
    severity = Column(String(20), nullable=False, index=True)  # info, warning, error, critical
    
    # Actor information
    user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="SET NULL"), index=True)
    actor_type = Column(String(50), nullable=False)  # user, system, agent, api_key
    actor_identifier = Column(String(255))  # email, agent_id, api_key_prefix, etc.
    
    # Event details
    resource_type = Column(String(100))  # agent, mission, user, role, etc.
    resource_id = Column(String(255), index=True)
    action = Column(String(100), nullable=False)  # create, read, update, delete, execute, etc.
    
    # Request context
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(String(500))
    request_id = Column(String(100), index=True)
    
    # Event payload
    details = Column(Text)  # JSON string with event-specific details
    previous_state = Column(Text)  # JSON string of state before change
    new_state = Column(Text)  # JSON string of state after change
    
    # Security
    signature = Column(String(255))  # Cryptographic signature for tamper detection
    
    # Timestamp (immutable)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    # Composite indexes for common queries
    __table_args__ = (
        Index('idx_audit_tenant_time', 'tenant_id', 'created_at'),
        Index('idx_audit_user_time', 'user_id', 'created_at'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
        Index('idx_audit_category_severity', 'event_category', 'severity'),
    )
