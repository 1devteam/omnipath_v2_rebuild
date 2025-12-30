"""
Authentication Middleware
FastAPI dependencies for JWT and API key authentication.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.models.base import get_db
from backend.models.domain import User, APIKey, Tenant
from backend.services.auth.auth_service import auth_service
from backend.services.rbac.rbac_service import rbac_service


# HTTP Bearer token scheme
security = HTTPBearer()


class AuthContext:
    """Authentication context containing user/tenant information."""
    
    def __init__(
        self,
        user: Optional[User] = None,
        tenant: Optional[Tenant] = None,
        api_key: Optional[APIKey] = None,
        auth_type: str = "none"
    ):
        self.user = user
        self.tenant = tenant
        self.api_key = api_key
        self.auth_type = auth_type  # "jwt", "api_key", or "none"
    
    @property
    def tenant_id(self) -> Optional[str]:
        """Get tenant ID from context."""
        if self.tenant:
            return self.tenant.id
        if self.user:
            return self.user.tenant_id
        return None
    
    @property
    def user_id(self) -> Optional[str]:
        """Get user ID from context."""
        return self.user.id if self.user else None
    
    @property
    def is_authenticated(self) -> bool:
        """Check if the request is authenticated."""
        return self.auth_type != "none"


async def get_current_user_from_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current user from JWT token.
    
    Args:
        credentials: HTTP authorization credentials
        db: Database session
        
    Returns:
        User object
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials
    
    # Decode token
    payload = auth_service.decode_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify token type
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    return user


async def get_current_user_from_api_key(
    x_api_key: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[Tenant]:
    """
    Get tenant from API key.
    
    Args:
        x_api_key: API key from header
        db: Database session
        
    Returns:
        Tenant object if API key is valid, None otherwise
    """
    if not x_api_key:
        return None
    
    # Hash the provided key
    key_hash = auth_service.hash_api_key(x_api_key)
    
    # Find API key in database
    api_key = db.query(APIKey).filter(APIKey.key_hash == key_hash).first()
    
    if not api_key:
        return None
    
    if not api_key.is_active:
        return None
    
    # Check expiration
    if api_key.expires_at and api_key.expires_at < datetime.utcnow():
        return None
    
    # Update last used timestamp
    api_key.last_used = datetime.utcnow()
    db.commit()
    
    return api_key.tenant


async def get_auth_context(
    db: Session = Depends(get_db),
    x_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
) -> AuthContext:
    """
    Get authentication context from either JWT or API key.
    Tries JWT first, then API key.
    
    Args:
        db: Database session
        x_api_key: Optional API key header
        authorization: Optional authorization header
        
    Returns:
        AuthContext object
    """
    # Try JWT authentication first
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "")
        payload = auth_service.decode_token(token)
        
        if payload and payload.get("type") == "access":
            user_id = payload.get("sub")
            user = db.query(User).filter(User.id == user_id).first()
            
            if user and user.is_active:
                return AuthContext(
                    user=user,
                    tenant=user.tenant,
                    auth_type="jwt"
                )
    
    # Try API key authentication
    if x_api_key:
        key_hash = auth_service.hash_api_key(x_api_key)
        api_key = db.query(APIKey).filter(APIKey.key_hash == key_hash).first()
        
        if api_key and api_key.is_active:
            if not api_key.expires_at or api_key.expires_at > datetime.utcnow():
                api_key.last_used = datetime.utcnow()
                db.commit()
                
                return AuthContext(
                    tenant=api_key.tenant,
                    api_key=api_key,
                    auth_type="api_key"
                )
    
    # No valid authentication
    return AuthContext()


async def require_authentication(
    auth_context: AuthContext = Depends(get_auth_context)
) -> AuthContext:
    """
    Require authentication (either JWT or API key).
    
    Args:
        auth_context: Authentication context
        
    Returns:
        AuthContext object
        
    Raises:
        HTTPException: If not authenticated
    """
    if not auth_context.is_authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return auth_context


def require_permission(required_permission: str):
    """
    Create a dependency that requires a specific permission.
    
    Args:
        required_permission: Permission string required
        
    Returns:
        Dependency function
    """
    async def permission_checker(
        auth_context: AuthContext = Depends(require_authentication),
        db: Session = Depends(get_db)
    ) -> AuthContext:
        # API keys have limited permissions (read-only by default)
        if auth_context.auth_type == "api_key":
            # API keys can only perform read operations
            if not required_permission.endswith(":read"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="API keys can only perform read operations"
                )
            return auth_context
        
        # Check user permissions
        if not auth_context.user:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User authentication required for this operation"
            )
        
        if not rbac_service.has_permission(auth_context.user, required_permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {required_permission}"
            )
        
        return auth_context
    
    return permission_checker


# Import datetime for API key expiration check
from datetime import datetime
