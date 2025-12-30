from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.models.base import get_db
from backend.services.auth.auth_service import AuthService
from backend.models.domain import User, Tenant
from backend.api.schemas import UserResponse, Token
from pydantic import BaseModel

auth_router = APIRouter()

# Placeholder for Pydantic schemas
class UserCreate(BaseModel):
    email: str
    username: str
    password: str
    full_name: str
    tenant_name: str

@auth_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    
    # Check if user already exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    try:
        new_user = auth_service.register_user(
            email=user_data.email,
            username=user_data.username,
            password=user_data.password,
            full_name=user_data.full_name,
            tenant_name=user_data.tenant_name
        )
        return new_user
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@auth_router.post("/token", response_model=Token)
def login_for_access_token(form_data: dict, db: Session = Depends(get_db)):
    # Simplified login for simulation
    auth_service = AuthService(db)
    user = auth_service.authenticate_user(form_data.get("username"), form_data.get("password"))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Simplified role list for token creation
    roles = [role.name for role in user.roles]
    
    access_token = auth_service.create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        roles=roles
    )
    return {"access_token": access_token, "token_type": "bearer"}
