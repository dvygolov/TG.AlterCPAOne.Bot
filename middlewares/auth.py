# by ment0r_tg

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TelegramUser, Message, CallbackQuery
from loguru import logger

from ..database import Database, get_db
from ..config import Roles, ROLE_PERMISSIONS

class AuthMiddleware(BaseMiddleware):

    
    def __init__(self, owner_id: int):
    
        super().__init__()
        self.owner_id = owner_id
        logger.info(f"AuthMiddleware initialized with owner_id={owner_id}")
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
    
        telegram_user = None
        
        if isinstance(event, Message):
            telegram_user = event.from_user
        elif isinstance(event, CallbackQuery):
            telegram_user = event.from_user
        
        if not telegram_user:
            return await handler(event, data)
        
        telegram_id = telegram_user.id
        db = get_db()
        
        user = await db.get_user(telegram_id)
        
        if telegram_id == self.owner_id and not user:
            logger.info(f"Auto-registering owner: {telegram_id}")
            user = await db.add_user(
                telegram_id=telegram_id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
                role=Roles.OWNER
            )
        
        if not user:
            logger.warning(f"Unauthorized access attempt from {telegram_id} (@{telegram_user.username})")
            
            if isinstance(event, Message):
                await event.answer(
                    "❌ <b>Доступ запрещен!</b>\n\n"
                    "Ты не зарегистрирован в системе.\n"
                    "Обратись к администратору для получения доступа.",
                    parse_mode="HTML"
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "❌ Доступ запрещен!",
                    show_alert=True
                )
            
            return
        
        if not user.is_active:
            logger.warning(f"Inactive user access attempt: {telegram_id}")
            
            if isinstance(event, Message):
                await event.answer(
                    "❌ <b>Аккаунт деактивирован!</b>\n\n"
                    "Обратись к администратору.",
                    parse_mode="HTML"
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "❌ Аккаунт деактивирован!",
                    show_alert=True
                )
            
            return
        
        if (user.username != telegram_user.username or 
            user.first_name != telegram_user.first_name or 
            user.last_name != telegram_user.last_name):
            
            await db.update_user_info(
                telegram_id=telegram_id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name
            )
        
        data["user"] = user
        data["db"] = db
        
        logger.debug(f"User authorized: {telegram_id} (@{user.username}) - {user.role}")
        
        return await handler(event, data)
