# by ment0r_tg

import asyncio
import sys
from loguru import logger
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from .config import load_config, Roles, ROLE_PERMISSIONS
from .database import init_db, get_db
from .middlewares import AuthMiddleware
from .middlewares.device_detection import DeviceDetectionMiddleware
from .handlers import (
    start_router,
    admin_router,
    filters_router,
    tracker_router,
    stats_router,
    analytics_router,
    templates_router,
    comments_router,
    assignments_router,
    alerts_router,
    automation_router
)

async def on_startup(bot: Bot, config):

    logger.info("Starting bot...")
    
    db = init_db(config.database.url)
    await db.create_tables()
    logger.info("Database initialized")
    
    owner = await db.get_user(config.bot.owner_id)
    if not owner:
        await db.add_user(
            telegram_id=config.bot.owner_id,
            role=Roles.OWNER
        )
        logger.info(f"Owner {config.bot.owner_id} added to database")
    
    logger.success("Bot started successfully!")

async def on_shutdown(bot: Bot):

    logger.info("Shutting down bot...")
    
    await bot.session.close()
    
    logger.success("Bot stopped successfully!")

async def main():

    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>",
        level="INFO"
    )
    logger.add(
        "logs/bot_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} | {message}",
        level="DEBUG",
        rotation="00:00",
        retention="7 days"
    )
    
    logger.info("Initializing bot...")
    
    config = load_config()
    
    if not config.bot.token:
        logger.error("Bot token not found in environment variables!")
        return
    
    if not config.altercpa.api_token:
        logger.error("AlterCPA API token not found in environment variables!")
        return
    
    bot = Bot(
        token=config.bot.token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )
    
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    dp.message.middleware(AuthMiddleware(config.bot.owner_id))
    dp.callback_query.middleware(AuthMiddleware(config.bot.owner_id))
    
    dp.include_router(start_router)
    dp.include_router(admin_router)
    dp.include_router(filters_router)
    dp.include_router(tracker_router)
    dp.include_router(stats_router)
    dp.include_router(analytics_router)
    dp.include_router(templates_router)
    dp.include_router(comments_router)
    dp.include_router(assignments_router)
    dp.include_router(alerts_router)
    dp.include_router(automation_router)
    
    dp.message.middleware(DeviceDetectionMiddleware())
    dp.callback_query.middleware(DeviceDetectionMiddleware())
    
    try:
        await on_startup(bot, config)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.exception(f"Error during bot execution: {e}")
    finally:
        await on_shutdown(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
