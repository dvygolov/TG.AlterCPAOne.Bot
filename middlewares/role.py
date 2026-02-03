# by ment0r_tg

from typing import Callable, Dict, Any, Awaitable, Union, List
from functools import wraps
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..config import Roles, ROLE_PERMISSIONS

class RoleMiddleware(BaseMiddleware):

    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
    
        return await handler(event, data)


def require_role(*allowed_roles: str):

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user: User = kwargs.get('user')
            
            if not user:
                logger.error(f"User not found in kwargs for {func.__name__}")
                return
            
            if user.role not in allowed_roles:
                logger.warning(
                    f"Access denied for user {user.telegram_id} ({user.role}) "
                    f"to {func.__name__} (required: {allowed_roles})"
                )
                
                event = args[0] if args else None
                if isinstance(event, Message):
                    await event.answer(
                        "❌ <b>Доступ запрещен!</b>\n\n"
                        f"У тебя недостаточно прав для этого действия.\n"
                        f"Твоя роль: <b>{user.role}</b>\n"
                        f"Требуется: <b>{', '.join(allowed_roles)}</b>",
                        parse_mode="HTML"
                    )
                elif isinstance(event, CallbackQuery):
                    await event.answer(
                        "❌ Недостаточно прав!",
                        show_alert=True
                    )
                
                return
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def require_permission(*required_permissions: str):

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user: User = kwargs.get('user')
            
            if not user:
                logger.error(f"User not found in kwargs for {func.__name__}")
                return
            
            if user.role == Roles.OWNER:
                return await func(*args, **kwargs)
            
            user_permissions = user.get_permissions()
            
            missing_permissions = []
            for perm in required_permissions:
                if perm not in user_permissions:
                    missing_permissions.append(perm)
            
            if missing_permissions:
                logger.warning(
                    f"Permission denied for user {user.telegram_id} ({user.role}) "
                    f"to {func.__name__} (missing: {missing_permissions})"
                )
                
                event = args[0] if args else None
                if isinstance(event, Message):
                    await event.answer(
                        "❌ <b>Доступ запрещен!</b>\n\n"
                        f"У тебя нет прав для этого действия.\n"
                        f"Отсутствующие права:\n" +
                        "\n".join(f"• {p}" for p in missing_permissions),
                        parse_mode="HTML"
                    )
                elif isinstance(event, CallbackQuery):
                    await event.answer(
                        "❌ Недостаточно прав!",
                        show_alert=True
                    )
                
                return
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def require_any_permission(*required_permissions: str):

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user: User = kwargs.get('user')
            
            if not user:
                logger.error(f"User not found in kwargs for {func.__name__}")
                return
            
            if user.role == Roles.OWNER:
                return await func(*args, **kwargs)
            
            user_permissions = user.get_permissions()
            
            has_permission = any(perm in user_permissions for perm in required_permissions)
            
            if not has_permission:
                logger.warning(
                    f"Permission denied for user {user.telegram_id} ({user.role}) "
                    f"to {func.__name__} (required any of: {required_permissions})"
                )
                
                event = args[0] if args else None
                if isinstance(event, Message):
                    await event.answer(
                        "❌ <b>Доступ запрещен!</b>\n\n"
                        "У тебя нет прав для этого действия.",
                        parse_mode="HTML"
                    )
                elif isinstance(event, CallbackQuery):
                    await event.answer(
                        "❌ Недостаточно прав!",
                        show_alert=True
                    )
                
                return
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def has_role(user: User, *roles: str) -> bool:

    return user.role in roles

def has_permission(user: User, permission: str) -> bool:

    if user.role == Roles.OWNER:
        return True
    
    return user.has_permission(permission)

def has_any_permission(user: User, *permissions: str) -> bool:

    if user.role == Roles.OWNER:
        return True
    
    user_permissions = user.get_permissions()
    return any(perm in user_permissions for perm in permissions)

def get_role_emoji(role: str) -> str:

    from ..config import Emoji
    
    emojis = {
        Roles.OWNER: Emoji.OWNER,
        Roles.ADMIN: Emoji.ADMIN,
        Roles.MANAGER: Emoji.MANAGER,
        Roles.VIEWER: Emoji.VIEWER,
    }
    return emojis.get(role, "👤")

def get_role_name(role: str) -> str:

    names = {
        Roles.OWNER: "Владелец",
        Roles.ADMIN: "Администратор",
        Roles.MANAGER: "Менеджер",
        Roles.VIEWER: "Наблюдатель",
        Roles.CUSTOM: "Кастомная роль"
    }
    return names.get(role, role.capitalize())
