"""
Authentication Service
Handles JWT tokens, API keys, and password management.
"""
from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt
import secrets
import hashlib
from sqlalchemy.orm import Session

from backend.config.settings import settings
from backend.models.domain import User, APIKey


class AuthService:
    """Authentication service for users and API keys."""
    
    def __init__(self, db: Session):
        # Use a simpler scheme in testing to avoid bcrypt's internal self-test issues
        schemes = ["sha256_crypt"] if settings.ENVIRONMENT == "testing" else ["bcrypt"]
            
        self.pwd_context = CryptContext(schemes=schemes, deprecated="auto")
        self.secret_key = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.db = db
    
    # Password Management
    
    def hash_password(self, password: str) -> str:
        """Hash a password using the configured scheme."""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    # JWT Token Management
    
    def create_access_token(
        self,
        user_id: str,
        tenant_id: str,
        roles: list[str],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token.
        
        Args:
            user_id: User identifier
            tenant_id: Tenant identifier
            roles: List of role names
            expires_delta: Optional custom expiration time
            
        Returns:
            Encoded JWT token
        """
        if expires_delta is None:
            expires_delta = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        
        expire = datetime.utcnow() + expires_delta
        
        payload = {
            "sub": user_id,
            "tenant_id": tenant_id,
            "roles": roles,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def create_refresh_token(
        self,
        user_id: str,
        tenant_id: str
    ) -> str:
        """
        Create a JWT refresh token.
        
        Args:
            user_id: User identifier
            tenant_id: Tenant identifier
            
        Returns:
            Encoded JWT refresh token
        """
        expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        
        payload = {
            "sub": user_id,
            "tenant_id": tenant_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def decode_token(self, token: str) -> Optional[dict]:
        """
        Decode and verify a JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Token payload if valid, None otherwise
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            return None
    
    # API Key Management
    
    def generate_api_key(self) -> tuple[str, str, str]:
        """
        Generate a new API key.
        
        Returns:
            Tuple of (full_key, key_hash, key_prefix)
        """
        # Generate cryptographically secure random key
        full_key = secrets.token_urlsafe(settings.API_KEY_LENGTH)
        
        # Create hash for storage
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()
        
        # Extract prefix for identification
        key_prefix = full_key[:8]
        
        return full_key, key_hash, key_prefix
    
    def hash_api_key(self, api_key: str) -> str:
        """Hash an API key for storage or comparison."""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def verify_api_key(self, provided_key: str, stored_hash: str) -> bool:
        """
        Verify an API key against its stored hash.
        
        Args:
            provided_key: The API key provided by the client
            stored_hash: The stored hash from the database
            
        Returns:
            True if the key is valid, False otherwise
        """
        provided_hash = self.hash_api_key(provided_key)
        return secrets.compare_digest(provided_hash, stored_hash)
    
    # User Management (Placeholder for registration/authentication logic)
    
    def register_user(self, email: str, username: str, password: str, full_name: str, tenant_name: str) -> User:
        """Registers a new user and tenant."""
        # This is a simplified version for testing purposes
        from backend.models.domain import Tenant, Role
        
        # 1. Create or get Tenant
        tenant = self.db.query(Tenant).filter(Tenant.name == tenant_name).first()
        if not tenant:
            tenant = Tenant(name=tenant_name)
            self.db.add(tenant)
            self.db.flush() # Flush to get the ID
        
        # 2. Create User
        hashed_password = self.hash_password(password)
        user = User(
            email=email,
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
            tenant_id=tenant.id
        )
        self.db.add(user)
        self.db.flush()
        
        # 3. Assign default role (tenant_admin)
        role = self.db.query(Role).filter(Role.name == "tenant_admin").first()
        if role:
            user.roles.append(role)
        
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticates a user by email and password."""
        user = self.db.query(User).filter(User.email == email).first()
        if user and self.verify_password(password, user.hashed_password):
            return user
        return None
