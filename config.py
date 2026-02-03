# by ment0r_tg

import os
from dataclasses import dataclass
from typing import Final
from dotenv import load_dotenv

load_dotenv()

@dataclass
class BotConfig:

    token: str
    owner_id: int

@dataclass
class AlterCPAConfig:

    api_token: str
    base_url: str = "https://www.altercpa.one"

@dataclass
class DatabaseConfig:

    url: str

@dataclass
class AppConfig:

    log_level: str
    timezone: str

@dataclass
class Config:

    bot: BotConfig
    altercpa: AlterCPAConfig
    database: DatabaseConfig
    app: AppConfig

def load_config() -> Config:

    return Config(
        bot=BotConfig(
            token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            owner_id=int(os.getenv("OWNER_ID", "0"))
        ),
        altercpa=AlterCPAConfig(
            api_token=os.getenv("ALTERCPA_API_TOKEN", "")
        ),
        database=DatabaseConfig(
            url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db")
        ),
        app=AppConfig(
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            timezone=os.getenv("TIMEZONE", "UTC")
        )
    )

class Roles:

    OWNER: Final[str] = "owner"
    ADMIN: Final[str] = "admin"
    MANAGER: Final[str] = "manager"
    VIEWER: Final[str] = "viewer"
    CUSTOM: Final[str] = "custom"
    
    ALL: Final[list[str]] = [OWNER, ADMIN, MANAGER, VIEWER, CUSTOM]

class Permissions:

    MANAGE_TEAM: Final[str] = "manage_team"
    VIEW_TEAM: Final[str] = "view_team"
    
    CREATE_CAMPAIGN: Final[str] = "create_campaign"
    EDIT_CAMPAIGN: Final[str] = "edit_campaign"
    DELETE_CAMPAIGN: Final[str] = "delete_campaign"
    VIEW_CAMPAIGNS: Final[str] = "view_campaigns"
    DOWNLOAD_FILTER: Final[str] = "download_filter"
    BLOCK_IP: Final[str] = "block_ip"
    CHECK_VISIT: Final[str] = "check_visit"
    
    SEND_POSTBACK: Final[str] = "send_postback"
    IMPORT_SPEND: Final[str] = "import_spend"
    VIEW_LEADS: Final[str] = "view_leads"
    
    VIEW_STATS: Final[str] = "view_stats"
    EXPORT_DATA: Final[str] = "export_data"

ROLE_PERMISSIONS: Final[dict[str, list[str]]] = {
    Roles.OWNER: [
        Permissions.MANAGE_TEAM,
        Permissions.VIEW_TEAM,
        Permissions.CREATE_CAMPAIGN,
        Permissions.EDIT_CAMPAIGN,
        Permissions.DELETE_CAMPAIGN,
        Permissions.VIEW_CAMPAIGNS,
        Permissions.DOWNLOAD_FILTER,
        Permissions.BLOCK_IP,
        Permissions.CHECK_VISIT,
        Permissions.SEND_POSTBACK,
        Permissions.IMPORT_SPEND,
        Permissions.VIEW_LEADS,
        Permissions.VIEW_STATS,
        Permissions.EXPORT_DATA,
    ],
    Roles.ADMIN: [
        Permissions.VIEW_TEAM,
        Permissions.CREATE_CAMPAIGN,
        Permissions.EDIT_CAMPAIGN,
        Permissions.DELETE_CAMPAIGN,
        Permissions.VIEW_CAMPAIGNS,
        Permissions.DOWNLOAD_FILTER,
        Permissions.BLOCK_IP,
        Permissions.CHECK_VISIT,
        Permissions.SEND_POSTBACK,
        Permissions.IMPORT_SPEND,
        Permissions.VIEW_LEADS,
        Permissions.VIEW_STATS,
        Permissions.EXPORT_DATA,
    ],
    Roles.MANAGER: [
        Permissions.VIEW_CAMPAIGNS,
        Permissions.EDIT_CAMPAIGN,
        Permissions.BLOCK_IP,
        Permissions.SEND_POSTBACK,
        Permissions.VIEW_LEADS,
        Permissions.VIEW_STATS,
        Permissions.EXPORT_DATA,
    ],
    Roles.VIEWER: [
        Permissions.VIEW_CAMPAIGNS,
        Permissions.VIEW_LEADS,
        Permissions.VIEW_STATS,
    ],
    Roles.CUSTOM: []
}

class Emoji:

    APPROVE: Final[str] = "🟢"
    HOLD: Final[str] = "🟡"
    NEW: Final[str] = "🔵"
    CANCEL: Final[str] = "🔴"
    TRASH: Final[str] = "⚫"
    
    CREATE: Final[str] = "➕"
    EDIT: Final[str] = "✏️"
    DELETE: Final[str] = "🗑️"
    VIEW: Final[str] = "👁️"
    DOWNLOAD: Final[str] = "📥"
    UPLOAD: Final[str] = "📤"
    BLOCK: Final[str] = "🚫"
    CHECK: Final[str] = "✅"
    CANCEL_ACTION: Final[str] = "❌"
    BACK: Final[str] = "◀️"
    FORWARD: Final[str] = "▶️"
    
    FILTER: Final[str] = "🔍"
    TRACKER: Final[str] = "📊"
    STATS: Final[str] = "📈"
    TEAM: Final[str] = "👥"
    SETTINGS: Final[str] = "⚙️"
    HELP: Final[str] = "❓"
    INFO: Final[str] = "ℹ️"
    
    OWNER: Final[str] = "👑"
    ADMIN: Final[str] = "⭐"
    MANAGER: Final[str] = "🔧"
    VIEWER: Final[str] = "👀"
    
    SUCCESS: Final[str] = "✅"
    ERROR: Final[str] = "❌"
    WARNING: Final[str] = "⚠️"
    MONEY: Final[str] = "💰"
    CLOCK: Final[str] = "🕐"
    FIRE: Final[str] = "🔥"
    CHART: Final[str] = "📊"

class Messages:
    START = "Привет! Это бот для управления AlterCPA.\n\nИспользуй меню ниже для навигации."
    HELP = "Доступные функции:\n\n🔍 Фильтры - управление кампаниями\n📊 Трекер - работа с лидами\n📈 Статистика - аналитика\n👥 Команда - управление пользователями"
    ACCESS_DENIED = "{emoji} <b>Доступ запрещен!</b>\n\nУ тебя нет прав для этого действия."
    NOT_REGISTERED = "{emoji} <b>Ты не зарегистрирован!</b>\n\nОбратись к администратору."
    ERROR = "{emoji} <b>Произошла ошибка!</b>\n\n<code>{error}</code>"
    SUCCESS = "{emoji} <b>Успешно!</b>\n\n{message}"
