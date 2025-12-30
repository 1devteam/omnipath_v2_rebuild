"""
Authentication API Routes
Endpoints for user authentication, registration, and token management.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List

from backend.models.base import get_db
from backend.models.domain import User, Tenant, Role
from backend.services.auth.auth_service import auth_service
from backend.services.rbac.rbac_service import rbac_service
from backend.services.audit.audit_service import audit_service


router = APIRouter()


# Request/Response Models

class UserRegisterRequest(BaseModel):
    """User registration request."""
    email: EmailStr
    username: str
    password: str
    full_name: str
    tenant_name: str


class UserLoginRequest(BaseModel):
    """User login request."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    tenant_id: str


class UserResponse(BaseModel):
    """User response."""
    id: str
    email: str
    username: str
    full_name: str
    tenant_id: str
    is_active: bool
    roles: List[str]
    
    class Config:
        from_attributes = True


# Routes

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new user and create a tenant.
    
    This endpoint creates both a new tenant and the first user (tenant admin).
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username already exists
    existing_username = db.query(User).filter(User.username == request.username).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create tenant
    tenant_slug = request.tenant_name.lower().replace(" ", "-")
    tenant = Tenant(
        name=request.tenant_name,
        slug=tenant_slug
    )
    db.add(tenant)
    db.flush()
    
    # Hash password
    hashed_password = auth_service.hash_password(request.password)
    
    # Create user
    user = User(
        email=request.email,
        username=request.username,
        hashed_password=hashed_password,
        full_name=request.full_name,
        tenant_id=tenant.id,
        is_active=True
    )
    db.add(user)
    db.flush()
    
    # Assign tenant_admin role
    rbac_service.assign_role(db, user, "tenant_admin")
    
    # Commit transaction
    db.commit()
    db.refresh(user)
    
    # Log registration
    audit_service.log_event(
        db=db,
        event_type="user_registered",
        event_category="auth",
        action="create",
        severity="info",
        user_id=user.id,
        tenant_id=tenant.id,
        actor_type="user",
        actor_identifier=user.email,
        resource_type="user",
        resource_id=user.id
    )
    
    # Generate tokens
    roles = [role.name for role in user.roles]
    access_token = auth_service.create_access_token(user.id, tenant.id, roles)
    refresh_token = auth_service.create_refresh_token(user.id, tenant.id)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,
        tenant_id=tenant.id
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate a user and return access tokens.
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not auth_service.verify_password(request.password, user.hashed_password):
        # Log failed login attempt
        audit_service.log_authentication(
            db=db,
            user_id=user.id,
            tenant_id=user.tenant_id,
            success=False,
            details={"reason": "invalid_password"}
        )
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Log successful login
    audit_service.log_authentication(
        db=db,
        user_id=user.id,
        tenant_id=user.tenant_id,
        success=True
    )
    
    # Update last login
    from datetime import datetime
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Generate tokens
    roles = [role.name for role in user.roles]
    access_token = auth_service.create_access_token(user.id, user.tenant_id, roles)
    refresh_token = auth_service.create_refresh_token(user.id, user.tenant_id)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,
        tenant_id=user.tenant_id
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """
    Refresh an access token using a refresh token.
    """
    # Decode refresh token
    payload = auth_service.decode_token(refresh_token)
    
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Get user
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    roles = [role.name for role in user.roles]
    new_access_token = auth_service.create_access_token(user.id, user.tenant_id, roles)
    new_refresh_token = auth_service.create_refresh_token(user.id, user.tenant_id)
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        user_id=user.id,
        tenant_id=user.tenant_id
    )
