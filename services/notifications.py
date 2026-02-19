# by ment0r_tg

from typing import Dict, Any, List, Optional
from datetime import datetime
from aiogram import Bot
from loguru import logger

from ..database import get_db
from ..config import Emoji
from ..utils.helpers import format_currency


class NotificationService:
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self.db = get_db()
    
    async def send_alert(
        self,
        user_id: int,
        title: str,
        message: str,
        alert_type: str = "info"
    ) -> bool:
        emoji_map = {
            "info": "ℹ️",
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
            "money": "💰",
            "stats": "📊"
        }
        
        emoji = emoji_map.get(alert_type, "ℹ️")
        
        text = (
            f"<blockquote>{emoji} <b>{title}</b></blockquote>\n\n"
            f"{message}"
        )
        
        try:
            await self.bot.send_message(
                chat_id=user_id,
                text=text,
                parse_mode="HTML"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send alert to {user_id}: {e}")
            return False
    
    async def notify_high_cr_lead(
        self,
        user_id: int,
        lead_id: int,
        cr: float,
        threshold: float = 10.0
    ):
        settings = await self.db.get_notification_settings(user_id)
        if not settings.high_cr_enabled:
            return
        
        threshold = settings.high_cr_threshold
        
        if cr >= threshold:
            await self.send_alert(
                user_id=user_id,
                title="Высокий CR лида",
                message=(
                    f"Лид <code>#{lead_id}</code> имеет CR <b>{cr:.2f}%</b>\n\n"
                    f"Это выше порога <code>{threshold}%</code>"
                ),
                alert_type="success"
            )
    
    async def notify_campaign_drop(
        self,
        user_id: int,
        campaign_id: int,
        campaign_name: str,
        metric: str,
        current_value: float,
        previous_value: float,
        drop_percent: float
    ):
        settings = await self.db.get_notification_settings(user_id)
        if not settings.campaign_drop_enabled:
            return
        
        if drop_percent < settings.campaign_drop_threshold:
            return
        if drop_percent >= 20:
            await self.send_alert(
                user_id=user_id,
                title="Падение метрики кампании",
                message=(
                    f"Кампания <b>{campaign_name}</b> (#{campaign_id})\n\n"
                    f"Метрика <code>{metric}</code> упала на <b>{drop_percent:.1f}%</b>\n"
                    f"Было: <code>{previous_value:.2f}</code>\n"
                    f"Стало: <code>{current_value:.2f}</code>"
                ),
                alert_type="warning"
            )
    
    async def notify_spend_limit(
        self,
        user_id: int,
        current_spend: float,
        limit: float,
        period: str = "день"
    ):
        settings = await self.db.get_notification_settings(user_id)
        if not settings.spend_limit_enabled:
            return
        
        percent_used = (current_spend / limit) * 100 if limit > 0 else 0
        
        if percent_used < settings.spend_limit_threshold:
            return
        if current_spend >= limit * 0.9:
            await self.send_alert(
                user_id=user_id,
                title="Приближение к лимиту расходов",
                message=(
                    f"Расходы за {period}: <code>{current_spend:.2f}</code>\n"
                    f"Лимит: <code>{limit:.2f}</code>\n\n"
                    f"Использовано: <b>{(current_spend/limit)*100:.1f}%</b>"
                ),
                alert_type="warning"
            )
    
    async def notify_daily_summary(
        self,
        user_id: int,
        stats: Dict[str, Any]
    ):
        settings = await self.db.get_notification_settings(user_id)
        if not settings.daily_summary_enabled:
            return
        click = stats.get('click', 0)
        leads = stats.get('cv', 0)
        revenue = stats.get('mt', 0)
        roi = stats.get('roi', 0)
        
        text = (
            f"<blockquote>📊 <b>Ежедневная сводка</b></blockquote>\n\n"
            f"🖱 <b>Клики:</b> {click:,}\n"
            f"📋 <b>Лиды:</b> {leads:,}\n"
            f"💰 <b>Доход:</b> {format_currency(revenue)}\n"
            f"📈 <b>ROI:</b> {roi:.1f}%"
        )
        
        await self.bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode="HTML"
        )
    
    async def notify_weekly_summary(
        self,
        user_id: int,
        stats: Dict[str, Any],
        comparison: Optional[Dict[str, Any]] = None
    ):
        settings = await self.db.get_notification_settings(user_id)
        if not settings.weekly_summary_enabled:
            return
        click = stats.get('click', 0)
        leads = stats.get('cv', 0)
        revenue = stats.get('mt', 0)
        roi = stats.get('roi', 0)
        
        text = (
            f"<blockquote>📊 <b>Недельная сводка</b></blockquote>\n\n"
            f"🖱 <b>Клики:</b> {click:,}\n"
            f"📋 <b>Лиды:</b> {leads:,}\n"
            f"💰 <b>Доход:</b> {format_currency(revenue)}\n"
            f"📈 <b>ROI:</b> {roi:.1f}%"
        )
        
        if comparison:
            prev_revenue = comparison.get('mt', 0)
            if prev_revenue > 0:
                change = ((revenue - prev_revenue) / prev_revenue) * 100
                text += f"\n\n📊 <b>Изменение:</b> {change:+.1f}%"
        
        await self.bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode="HTML"
        )


def get_notification_service(bot: Bot) -> NotificationService:
    return NotificationService(bot)
