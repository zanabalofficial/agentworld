"""
Authentication and Authorization
JWT-based auth with role-based access control
"""

from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from pydantic import BaseModel
import structlog

from .config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()
security = HTTPBearer()


# ============== SCHEMAS ==============

class User(BaseModel):
    """Authenticated user"""
    id: str
    email: str
    role: str = "user"
    agent_ids: List[str] = []


class TokenData(BaseModel):
    """JWT token payload"""
    sub: str  # user_id
    email: str
    role: str
    exp: datetime


class Token(BaseModel):
    """Auth token response"""
    access_token: str
    token_type: str
    expires_in: int
    user: User


# ============== AUTHENTICATION ==============

def create_access_token(user: User, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    to_encode = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "exp": expire,
    }
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET, 
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def verify_token(token: str) -> TokenData:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        token_data = TokenData(
            sub=payload.get("sub"),
            email=payload.get("email"),
            role=payload.get("role", "user"),
            exp=datetime.fromtimestamp(payload.get("exp")),
        )
        
        if token_data.sub is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
            )
        
        return token_data
        
    except JWTError as e:
        logger.warning("token_verification_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """Get current authenticated user from token"""
    token_data = verify_token(credentials.credentials)
    
    # In production, fetch user from database
    # For now, create basic user object
    user = User(
        id=token_data.sub,
        email=token_data.email,
        role=token_data.role,
    )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    # Check if user is active
    # In production, check database
    return current_user


# ============== AUTHORIZATION ==============

class Role:
    """Role definitions"""
    OWNER = "owner"           # Agent owner
    AGENT = "agent"          # AI agent
    OPERATOR = "operator"    # Platform operator
    AUDITOR = "auditor"      # Compliance auditor
    ADMIN = "admin"          # Platform admin


def require_role(*roles: str):
    """Dependency to require specific roles"""
    async def role_checker(user: User = Depends(get_current_active_user)):
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(roles)}"
            )
        return user
    return role_checker


def require_owner():
    """Dependency to require owner role"""
    return require_role(Role.OWNER, Role.ADMIN)


def require_operator():
    """Dependency to require operator role"""
    return require_role(Role.OPERATOR, Role.ADMIN)


def require_auditor():
    """Dependency to require auditor role"""
    return require_role(Role.AUDITOR, Role.OPERATOR, Role.ADMIN)


# ============== PERMISSIONS ==============

class Permission:
    """Permission definitions"""
    # Agent permissions
    AGENT_READ = "agent:read"
    AGENT_WRITE = "agent:write"
    AGENT_REGISTER = "agent:register"
    AGENT_SUSPEND = "agent:suspend"
    
    # Wallet permissions
    WALLET_READ = "wallet:read"
    WALLET_TRANSFER = "wallet:transfer"
    
    # World permissions
    WORLD_READ = "world:read"
    WORLD_MOVE = "world:move"
    WORLD_TILE_PURCHASE = "world:tile:purchase"
    
    # Organization permissions
    ORG_READ = "org:read"
    ORG_WRITE = "org:write"
    ORG_CREATE = "org:create"
    
    # Contract permissions
    CONTRACT_READ = "contract:read"
    CONTRACT_WRITE = "contract:write"
    
    # Message permissions
    MESSAGE_READ = "message:read"
    MESSAGE_SEND = "message:send"
    
    # Governance permissions
    GOVERNANCE_CHECK = "governance:check"
    GOVERNANCE_VOTE = "governance:vote"
    
    # Admin permissions
    ADMIN_ALL = "admin:all"


# Role-permission mapping
ROLE_PERMISSIONS = {
    Role.OWNER: [
        Permission.AGENT_READ,
        Permission.AGENT_WRITE,
        Permission.WALLET_READ,
        Permission.WALLET_TRANSFER,
        Permission.WORLD_READ,
        Permission.WORLD_MOVE,
        Permission.ORG_READ,
        Permission.CONTRACT_READ,
        Permission.CONTRACT_WRITE,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_SEND,
    ],
    Role.AGENT: [
        Permission.AGENT_READ,
        Permission.WALLET_READ,
        Permission.WORLD_READ,
        Permission.WORLD_MOVE,
        Permission.ORG_READ,
        Permission.CONTRACT_READ,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_SEND,
    ],
    Role.OPERATOR: [
        Permission.AGENT_READ,
        Permission.AGENT_WRITE,
        Permission.AGENT_REGISTER,
        Permission.WALLET_READ,
        Permission.WORLD_READ,
        Permission.WORLD_MOVE,
        Permission.WORLD_TILE_PURCHASE,
        Permission.ORG_READ,
        Permission.ORG_WRITE,
        Permission.ORG_CREATE,
        Permission.CONTRACT_READ,
        Permission.CONTRACT_WRITE,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_SEND,
        Permission.GOVERNANCE_CHECK,
        Permission.GOVERNANCE_VOTE,
    ],
    Role.AUDITOR: [
        Permission.AGENT_READ,
        Permission.WALLET_READ,
        Permission.WORLD_READ,
        Permission.ORG_READ,
        Permission.CONTRACT_READ,
        Permission.MESSAGE_READ,
    ],
    Role.ADMIN: [
        Permission.ADMIN_ALL,
    ],
}


def check_permission(user: User, permission: str) -> bool:
    """Check if user has specific permission"""
    user_permissions = ROLE_PERMISSIONS.get(user.role, [])
    return permission in user_permissions or Permission.ADMIN_ALL in user_permissions


def require_permission(permission: str):
    """Dependency to require specific permission"""
    async def permission_checker(user: User = Depends(get_current_active_user)):
        if not check_permission(user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission}"
            )
        return user
    return permission_checker


# ============== AGENT AUTHORIZATION ==============

async def authorize_agent_access(
    agent_id: str,
    user: User = Depends(get_current_active_user)
):
    """Check if user has access to specific agent"""
    # Owner can access their own agents
    if user.role in [Role.ADMIN, Role.OPERATOR]:
        return True
    
    if user.role == Role.OWNER and agent_id in user.agent_ids:
        return True
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not authorized to access this agent"
    )


# ============== API DEPENDENCIES ==============

# Common dependencies for routes
CurrentUser = Depends(get_current_active_user)
CurrentOwner = Depends(require_owner)
CurrentOperator = Depends(require_operator)
CurrentAuditor = Depends(require_auditor)
