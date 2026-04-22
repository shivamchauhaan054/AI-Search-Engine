from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from ai_orchestrator_core.auth.security import verify_clerk_token
from ai_orchestrator_core.models.user_model import TokenData
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.models.user_model import User
from motor.motor_asyncio import AsyncIOMotorClient

logger = get_logger(__name__)
settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

async def get_db():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_database]
    return db

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = verify_clerk_token(token)
    if payload is None:
        raise credentials_exception
        
    clerk_id: str = payload.get("sub")
    email: str = payload.get("email") or payload.get("email_address") or ""
    
    if clerk_id is None:
        raise credentials_exception

    db = await get_db()
    user = await db.users.find_one({"clerkId": clerk_id})
    
    if user:
         # Use EMAIL as the ID for Vector Namespace Stability (Requested by User)
         stable_id = user.get("email", email)
         return User(
            id=stable_id, 
            email=stable_id,
            name=user.get("name", "User"),
            role=user.get("role", "user"),
            created_at=user.get("created_at"),
            is_active=user.get("is_active", True)
        )
    
    # Fallback for transient users
    return User(
        id=email, # Use Email as ID
        email=email,
        name="Clerk User",
        role="user",
        created_at=None,
        is_active=True
    )

async def get_current_user_optional(token: str = Depends(oauth2_scheme_optional)):
    if not token:
        return None
        
    payload = verify_clerk_token(token)
    if payload is None:
        return None # Invalid token, treat as anonymous
        
    clerk_id: str = payload.get("sub")
    email: str = payload.get("email") or payload.get("email_address") or ""
    
    if clerk_id is None:
        return None

    db = await get_db()
    user = await db.users.find_one({"clerkId": clerk_id})
    
    if user:
         # Use EMAIL as the ID for Vector Namespace Stability (Requested by User)
         stable_id = user.get("email", email) 
         return User(
            id=stable_id,
            email=stable_id,
            name=user.get("name", "User"),
            role=user.get("role", "user"),
            created_at=user.get("created_at"),
            is_active=user.get("is_active", True)
        )
    
    return User(
        id=email, # Use Email as ID
        email=email,
        name="Clerk User",
        role="user",
        created_at=None,
        is_active=True
    )

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
