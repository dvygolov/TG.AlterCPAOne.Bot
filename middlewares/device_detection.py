# by ment0r_tg

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from loguru import logger


class DeviceDetectionMiddleware(BaseMiddleware):
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        
        is_mobile = False
        
        if isinstance(event, Message):
            if event.from_user:
                is_mobile = self._detect_mobile(event.from_user)
        elif isinstance(event, CallbackQuery):
            if event.from_user:
                is_mobile = self._detect_mobile(event.from_user)
        
        data["is_mobile"] = is_mobile
        
        return await handler(event, data)
    
    def _detect_mobile(self, user) -> bool:
        return False


def is_mobile_device(data: Dict[str, Any]) -> bool:
    return data.get("is_mobile", False)
