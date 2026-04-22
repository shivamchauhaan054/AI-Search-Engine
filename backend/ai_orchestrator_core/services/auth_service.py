import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from ai_orchestrator_core.models.sql_models import UserModel, MerchantModel
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.services.db_service import AsyncSessionLocal

logger = get_logger(__name__)

class AuthService:
    
    def verify_password(self, plain_password, hashed_password):
        try:
            return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
        except ValueError:
            return False

    def get_password_hash(self, password):
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    async def create_user(self, email: str, password: str, phone: str = None) -> UserModel:
        async with AsyncSessionLocal() as session:
            # Check existing
            result = await session.execute(select(UserModel).where(UserModel.email == email))
            if result.scalar_one_or_none():
                raise ValueError("Email already registered")

            user = UserModel(
                id=str(uuid.uuid4()),
                email=email,
                password_hash=self.get_password_hash(password),
                phone=phone,
                is_verified=False # Requires OTP
            )
            session.add(user)
            await session.commit()
            return user

    async def verify_user(self, email: str) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserModel).where(UserModel.email == email))
            user = result.scalar_one_or_none()
            if not user:
                return False
            
            user.is_verified = True
            await session.commit()
            return True

    async def authenticate_user(self, email: str, password: str) -> tuple[UserModel, MerchantModel | None]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserModel).where(UserModel.email == email))
            user = result.scalar_one_or_none()
            
            if not user or not self.verify_password(password, user.password_hash):
                return None, None
                
            # Fetch merchant profile if exists
            m_result = await session.execute(select(MerchantModel).where(MerchantModel.user_id == user.id))
            merchant = m_result.scalar_one_or_none()
            
            return user, merchant

    async def create_merchant_profile(self, user_email: str, store_name: str, store_url: str, logo_url: str = None) -> MerchantModel:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserModel).where(UserModel.email == user_email))
            user = result.scalar_one_or_none()
            
            if not user:
                raise ValueError("User not found")
                
            # Check if store already exists
            m_result = await session.execute(select(MerchantModel).where(MerchantModel.user_id == user.id))
            if m_result.scalar_one_or_none():
                raise ValueError("Merchant profile already exists for this user")

            merchant = MerchantModel(
                id=str(uuid.uuid4()),
                user_id=user.id,
                store_name=store_name,
                store_url=store_url,
                logo_url=logo_url
            )
            session.add(merchant)
            await session.commit()
            return merchant

# Singleton
_auth_service = AuthService()

def get_auth_service():
    return _auth_service
