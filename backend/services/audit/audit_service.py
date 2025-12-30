"""
Audit Service
Provides immutable audit logging for compliance and security.
"""
from typing import Optional, Dict, Any
from datetime import datetime
import json
import hashlib
import hmac
from sqlalchemy.orm import Session

from backend.models.domain import AuditLog, User
from backend.config.settings import settings


class AuditService:
    """Service for creating and managing audit logs."""
    
    def __init__(self, db: Session):
        self.signing_key = settings.SECRET_KEY.encode()
        self.db = db
    
    def _generate_signature(self, log_data: Dict[str, Any]) -> str:
        """
        Generate a cryptographic signature for an audit log entry.
        
        Args:
            log_data: Dictionary of log data
            
        Returns:
            HMAC signature as hex string
        """
        # Create a canonical representation of the log data
        canonical = json.dumps(log_data, sort_keys=True)
        
        # Generate HMAC-SHA256 signature
        signature = hmac.new(
            self.signing_key,
            canonical.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    def log_event(
        self,
        event_type: str,
        event_category: str,
        action: str,
        severity: str = "info",
        user_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
        actor_type: str = "system",
        actor_identifier: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        previous_state: Optional[Dict[str, Any]] = None,
        new_state: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Create an audit log entry.
        
        Args:
            event_type: Type of event (e.g., "user_login", "agent_created")
            event_category: Category (auth, agent, mission, config, etc.)
            action: Action performed (create, read, update, delete, execute)
            severity: Severity level (info, warning, error, critical)
            user_id: ID of the user performing the action
            tenant_id: ID of the tenant
            actor_type: Type of actor (user, system, agent, api_key)
            actor_identifier: Identifier for the actor
            resource_type: Type of resource affected
            resource_id: ID of the resource affected
            ip_address: IP address of the request
            user_agent: User agent string
            request_id: Request correlation ID
            details: Additional event-specific details
            previous_state: State before the change
            new_state: State after the change
            
        Returns:
            Created AuditLog object
        """
        # Prepare log data for signature
        log_data = {
            "event_type": event_type,
            "event_category": event_category,
            "action": action,
            "severity": severity,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "actor_type": actor_type,
            "actor_identifier": actor_identifier,
            "resource_type": resource_type,
            "resource_id": resource_id,
# "timestamp": datetime.utcnow().isoformat() # Exclude volatile timestamp
        }
        
        # Generate signature
        signature = self._generate_signature(log_data)
        
        # Create audit log entry
        audit_log = AuditLog(
            event_type=event_type,
            event_category=event_category,
            severity=severity,
            user_id=user_id,
            tenant_id=tenant_id,
            actor_type=actor_type,
            actor_identifier=actor_identifier,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
            details=json.dumps(details) if details else None,
            previous_state=json.dumps(previous_state) if previous_state else None,
            new_state=json.dumps(new_state) if new_state else None,
            signature=signature
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def verify_log_integrity(self, audit_log: AuditLog) -> bool:
        """
        Verify the integrity of an audit log entry.
        """
        # Reconstruct the log data
        log_data = {
            "event_type": audit_log.event_type,
            "event_category": audit_log.event_category,
            "action": audit_log.action,
            "severity": audit_log.severity,
            "user_id": audit_log.user_id,
            "tenant_id": audit_log.tenant_id,
            "actor_type": audit_log.actor_type,
            "actor_identifier": audit_log.actor_identifier,
            "resource_type": audit_log.resource_type,
            "resource_id": audit_log.resource_id,
# "timestamp": audit_log.created_at.isoformat() # Exclude volatile timestamp
        }
        
        # Generate expected signature
        expected_signature = self._generate_signature(log_data)
        
        # Compare signatures
        return hmac.compare_digest(expected_signature, audit_log.signature or "")
    
    # Convenience methods for common audit events
    
    def log_authentication(
        self,
        user_id: str,
        tenant_id: str,
        success: bool,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log an authentication attempt."""
        return self.log_event(
            event_type="user_login" if success else "user_login_failed",
            event_category="auth",
            action="authenticate",
            severity="info" if success else "warning",
            user_id=user_id if success else None,
            tenant_id=tenant_id,
            actor_type="user",
            actor_identifier=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details
        )
    
    def log_agent_lifecycle(
        self,
        action: str,
        agent_id: str,
        tenant_id: str,
        user_id: Optional[str] = None,
        previous_state: Optional[Dict[str, Any]] = None,
        new_state: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log an agent lifecycle event."""
        return self.log_event(
            event_type=f"agent_{action}",
            event_category="agent",
            action=action,
            severity="info",
            user_id=user_id,
            tenant_id=tenant_id,
            actor_type="user" if user_id else "system",
            resource_type="agent",
            resource_id=agent_id,
            previous_state=previous_state,
            new_state=new_state,
            details=details
        )
    
    def log_mission_execution(
        self,
        mission_id: str,
        agent_id: str,
        tenant_id: str,
        success: bool,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log a mission execution."""
        return self.log_event(
            event_type="mission_executed" if success else "mission_failed",
            event_category="mission",
            action="execute",
            severity="info" if success else "error",
            tenant_id=tenant_id,
            actor_type="agent",
            actor_identifier=agent_id,
            resource_type="mission",
            resource_id=mission_id,
            details=details
        )
