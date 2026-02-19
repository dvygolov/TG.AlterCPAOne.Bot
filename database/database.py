# by ment0r_tg

from typing import Optional, List, Any
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select, delete, update
from loguru import logger

from .models import Base, User, Setting, Comment, CampaignAssignment, UserNotificationSettings
from ..config import Roles, ROLE_PERMISSIONS

class Database:

    
    def __init__(self, database_url: str):
    
        self.engine: AsyncEngine = create_async_engine(
            database_url,
            echo=False,
            future=True
        )
        self.session_maker = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        logger.info(f"Database initialized: {database_url}")
    
    async def create_tables(self) -> None:
    
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created")
    
    async def drop_tables(self) -> None:
    
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.warning("Database tables dropped")
    
    def get_session(self) -> AsyncSession:
    
        return self.session_maker()
    
    
    async def add_user(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        role: str = Roles.VIEWER,
        added_by: Optional[int] = None
    ) -> User:
    
        async with self.get_session() as session:
            user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                role=role,
                added_by=added_by
            )
            
            if role in ROLE_PERMISSIONS:
                user.set_permissions(ROLE_PERMISSIONS[role])
            
            session.add(user)
            await session.commit()
            await session.refresh(user)
            
            logger.info(f"User added: {telegram_id} (@{username}) with role {role}")
            return user
    
    async def get_user(self, telegram_id: int) -> Optional[User]:
    
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            return result.scalar_one_or_none()
    
    async def get_all_users(self, active_only: bool = True) -> List[User]:
    
        async with self.get_session() as session:
            query = select(User)
            if active_only:
                query = query.where(User.is_active == True)
            
            result = await session.execute(query)
            return list(result.scalars().all())
    
    async def update_user_role(self, telegram_id: int, role: str) -> bool:
    
        async with self.get_session() as session:
            user = await session.get(User, telegram_id)
            if not user:
                return False
            
            user.role = role
            
            if role in ROLE_PERMISSIONS:
                user.set_permissions(ROLE_PERMISSIONS[role])
            
            await session.commit()
            logger.info(f"User role updated: {telegram_id} -> {role}")
            return True
    
    async def update_user_permissions(self, telegram_id: int, permissions: List[str]) -> bool:
    
        async with self.get_session() as session:
            user = await session.get(User, telegram_id)
            if not user:
                return False
            
            user.set_permissions(permissions)
            await session.commit()
            logger.info(f"User permissions updated: {telegram_id}")
            return True
    
    async def deactivate_user(self, telegram_id: int) -> bool:
    
        async with self.get_session() as session:
            user = await session.get(User, telegram_id)
            if not user:
                return False
            
            user.is_active = False
            await session.commit()
            logger.info(f"User deactivated: {telegram_id}")
            return True
    
    async def remove_user(self, telegram_id: int) -> bool:
    
        async with self.get_session() as session:
            result = await session.execute(
                delete(User).where(User.telegram_id == telegram_id)
            )
            await session.commit()
            
            if result.rowcount > 0:
                logger.info(f"User removed: {telegram_id}")
                return True
            return False
    
    async def update_user_info(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> bool:
    
        async with self.get_session() as session:
            user = await session.get(User, telegram_id)
            if not user:
                return False
            
            if username is not None:
                user.username = username
            if first_name is not None:
                user.first_name = first_name
            if last_name is not None:
                user.last_name = last_name
            
            await session.commit()
            return True
    
    
    async def get_setting(self, key: str) -> Optional[str]:
    
        async with self.get_session() as session:
            setting = await session.get(Setting, key)
            return setting.value if setting else None
    
    async def set_setting(self, key: str, value: str) -> None:
    
        async with self.get_session() as session:
            setting = await session.get(Setting, key)
            
            if setting:
                setting.value = value
            else:
                setting = Setting(key=key, value=value)
                session.add(setting)
            
            await session.commit()
            logger.debug(f"Setting updated: {key}={value}")
    
    async def delete_setting(self, key: str) -> bool:
    
        async with self.get_session() as session:
            result = await session.execute(
                delete(Setting).where(Setting.key == key)
            )
            await session.commit()
            return result.rowcount > 0
    
    async def get_notification_settings(self, user_id: int) -> UserNotificationSettings:
        async with self.get_session() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(UserNotificationSettings).where(UserNotificationSettings.user_id == user_id)
            )
            settings = result.scalar_one_or_none()
            if not settings:
                settings = UserNotificationSettings(user_id=user_id)
                session.add(settings)
                await session.commit()
                await session.refresh(settings)
            return settings
    
    async def update_notification_setting(
        self,
        user_id: int,
        setting_name: str,
        value: Any
    ) -> bool:
        async with self.get_session() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(UserNotificationSettings).where(UserNotificationSettings.user_id == user_id)
            )
            settings = result.scalar_one_or_none()
            if not settings:
                settings = UserNotificationSettings(user_id=user_id)
                session.add(settings)
                await session.flush()
            
            if hasattr(settings, setting_name):
                setattr(settings, setting_name, value)
                await session.commit()
                logger.info(f"Notification setting updated: {user_id} -> {setting_name}={value}")
                return True
            return False

_db: Optional[Database] = None

def init_db(database_url: str) -> Database:

    global _db
    _db = Database(database_url)
    return _db

def get_db() -> Database:

    if _db is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _db
