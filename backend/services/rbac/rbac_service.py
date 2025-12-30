"""
Role-Based Access Control (RBAC) Service
Manages roles, permissions, and authorization checks.
"""
from typing import Optional, List
import json
from sqlalchemy.orm import Session

from backend.models.domain import User, Role


class Permission:
    """Permission constants for the system."""
    
    # Agent permissions
    AGENT_CREATE = "agent:create"
    AGENT_READ = "agent:read"
    AGENT_UPDATE = "agent:update"
    AGENT_DELETE = "agent:delete"
    AGENT_EXECUTE = "agent:execute"
    
    # Mission permissions
    MISSION_CREATE = "mission:create"
    MISSION_READ = "mission:read"
    MISSION_UPDATE = "mission:update"
    MISSION_DELETE = "mission:delete"
    MISSION_EXECUTE = "mission:execute"
    
    # User permissions
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_ASSIGN_ROLE = "user:assign_role"
    
    # Tenant permissions
    TENANT_READ = "tenant:read"
    TENANT_UPDATE = "tenant:update"
    TENANT_DELETE = "tenant:delete"
    
    # Billing permissions
    BILLING_READ = "billing:read"
    BILLING_UPDATE = "billing:update"
    
    # System permissions
    SYSTEM_ADMIN = "system:admin"
    AUDIT_READ = "audit:read"


class RBACService:
    """Service for role-based access control."""
    
    # Default role definitions
    DEFAULT_ROLES = {
        "system_admin": {
            "description": "Full system administrator with all permissions",
            "permissions": [
                Permission.SYSTEM_ADMIN,
                Permission.AGENT_CREATE, Permission.AGENT_READ, Permission.AGENT_UPDATE, 
                Permission.AGENT_DELETE, Permission.AGENT_EXECUTE,
                Permission.MISSION_CREATE, Permission.MISSION_READ, Permission.MISSION_UPDATE,
                Permission.MISSION_DELETE, Permission.MISSION_EXECUTE,
                Permission.USER_CREATE, Permission.USER_READ, Permission.USER_UPDATE,
                Permission.USER_DELETE, Permission.USER_ASSIGN_ROLE,
                Permission.TENANT_READ, Permission.TENANT_UPDATE, Permission.TENANT_DELETE,
                Permission.BILLING_READ, Permission.BILLING_UPDATE,
                Permission.AUDIT_READ,
            ],
            "is_system_role": True
        },
        "tenant_admin": {
            "description": "Tenant administrator with full control within their tenant",
            "permissions": [
                Permission.AGENT_CREATE, Permission.AGENT_READ, Permission.AGENT_UPDATE,
                Permission.AGENT_DELETE, Permission.AGENT_EXECUTE,
                Permission.MISSION_CREATE, Permission.MISSION_READ, Permission.MISSION_UPDATE,
                Permission.MISSION_DELETE, Permission.MISSION_EXECUTE,
                Permission.USER_CREATE, Permission.USER_READ, Permission.USER_UPDATE,
                Permission.USER_DELETE, Permission.USER_ASSIGN_ROLE,
                Permission.TENANT_READ, Permission.TENANT_UPDATE,
                Permission.BILLING_READ,
            ],
            "is_system_role": True
        },
        "tenant_user": {
            "description": "Standard tenant user with agent and mission access",
            "permissions": [
                Permission.AGENT_CREATE, Permission.AGENT_READ, Permission.AGENT_UPDATE,
                Permission.AGENT_DELETE, Permission.AGENT_EXECUTE,
                Permission.MISSION_CREATE, Permission.MISSION_READ, Permission.MISSION_EXECUTE,
                Permission.USER_READ,
            ],
            "is_system_role": True
        },
        "tenant_viewer": {
            "description": "Read-only access to tenant resources",
            "permissions": [
                Permission.AGENT_READ,
                Permission.MISSION_READ,
                Permission.USER_READ,
            ],
            "is_system_role": True
        }
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def initialize_default_roles(self) -> None:
        """
        Initialize default system roles in the database.
        """
        for role_name, role_data in self.DEFAULT_ROLES.items():
            existing_role = self.db.query(Role).filter(Role.name == role_name).first()
            
            if not existing_role:
                role = Role(
                    name=role_name,
                    description=role_data["description"],
                    permissions=role_data["permissions"],
                    is_system_role=role_data["is_system_role"]
                )
                self.db.add(role)
        
        self.db.commit()
    
    def get_user_permissions(self, user: User) -> List[str]:
        """
        Get all permissions for a user based on their roles.
        """
        permissions = set()
        
        for role in user.roles:
            # Permissions are stored as a list due to the JSONString TypeDecorator
            permissions.update(role.permissions)
        
        return list(permissions)
    
    def has_permission(self, user: User, required_permission: str) -> bool:
        """
        Check if a user has a specific permission.
        """
        # Superusers have all permissions
        if user.is_superuser:
            return True
        
        user_permissions = self.get_user_permissions(user)
        
        # Check for system admin permission (grants all)
        if Permission.SYSTEM_ADMIN in user_permissions or "*" in user_permissions:
            return True
        
        return required_permission in user_permissions
    
    def assign_role(self, user: User, role_name: str) -> bool:
        """
        Assign a role to a user.
        """
        role = self.db.query(Role).filter(Role.name == role_name).first()
        
        if not role:
            return False
        
        if role not in user.roles:
            user.roles.append(role)
            self.db.commit()
        
        return True
    
    def remove_role(self, user: User, role_name: str) -> bool:
        """
        Remove a role from a user.
        """
        role = self.db.query(Role).filter(Role.name == role_name).first()
        
        if not role:
            return False
        
        if role in user.roles:
            user.roles.remove(role)
            self.db.commit()
        
        return True
