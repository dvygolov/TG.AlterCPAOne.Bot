# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..database import get_db
from ..config import Emoji, Permissions
from ..services.notifications import NotificationService
from ..keyboards.inline import get_back_button, get_notification_settings_keyboard
from ..utils.formatters import format_success_message, format_error_message
from ..utils.states import NotificationThresholdStates
from ..middlewares.role import require_permission

router = Router(name="alerts")

def get_notification_service(bot) -> NotificationService:
    from ..services.notifications import NotificationService
    return NotificationService(bot)

@router.callback_query(F.data == "alerts:settings")
@require_permission(Permissions.VIEW_STATS)
async def show_alerts_settings(callback: CallbackQuery, user: User):
    db = get_db()
    settings = await db.get_notification_settings(user.telegram_id)
    
    text = (
        f"<blockquote>🔔 <b>Настройки уведомлений</b></blockquote>\n\n"
        f"Настрой уведомления о важных событиях:\n\n"
        f"• Высокий CR лидов: {'✅ Включено' if settings.high_cr_enabled else '❌ Выключено'} (порог: {settings.high_cr_threshold}%)\n"
        f"• Падение метрик: {'✅ Включено' if settings.campaign_drop_enabled else '❌ Выключено'} (порог: {settings.campaign_drop_threshold}%)\n"
        f"• Лимиты расходов: {'✅ Включено' if settings.spend_limit_enabled else '❌ Выключено'} (порог: {settings.spend_limit_threshold}%)\n"
        f"• Ежедневные сводки: {'✅ Включено' if settings.daily_summary_enabled else '❌ Выключено'}\n"
        f"• Недельные сводки: {'✅ Включено' if settings.weekly_summary_enabled else '❌ Выключено'}\n\n"
        f"<i>Используй кнопки ниже для переключения</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_notification_settings_keyboard(settings),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("notify:toggle:"))
@require_permission(Permissions.VIEW_STATS)
async def toggle_notification(callback: CallbackQuery, user: User):
    setting_name = callback.data.split(":")[-1]
    
    db = get_db()
    settings = await db.get_notification_settings(user.telegram_id)
    
    current_value = getattr(settings, setting_name, None)
    if current_value is None:
        await callback.answer("Неизвестная настройка", show_alert=True)
        return
    
    new_value = not current_value
    await db.update_notification_setting(user.telegram_id, setting_name, new_value)
    
    settings = await db.get_notification_settings(user.telegram_id)
    
    text = (
        f"<blockquote>🔔 <b>Настройки уведомлений</b></blockquote>\n\n"
        f"Настрой уведомления о важных событиях:\n\n"
        f"• Высокий CR лидов: {'✅ Включено' if settings.high_cr_enabled else '❌ Выключено'} (порог: {settings.high_cr_threshold}%)\n"
        f"• Падение метрик: {'✅ Включено' if settings.campaign_drop_enabled else '❌ Выключено'} (порог: {settings.campaign_drop_threshold}%)\n"
        f"• Лимиты расходов: {'✅ Включено' if settings.spend_limit_enabled else '❌ Выключено'} (порог: {settings.spend_limit_threshold}%)\n"
        f"• Ежедневные сводки: {'✅ Включено' if settings.daily_summary_enabled else '❌ Выключено'}\n"
        f"• Недельные сводки: {'✅ Включено' if settings.weekly_summary_enabled else '❌ Выключено'}\n\n"
        f"<i>Используй кнопки ниже для переключения</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_notification_settings_keyboard(settings),
        parse_mode="HTML"
    )
    
    status = "включено" if new_value else "выключено"
    await callback.answer(f"Уведомление {status}")

@router.callback_query(F.data == "notify:thresholds")
@require_permission(Permissions.VIEW_STATS)
async def show_thresholds_menu(callback: CallbackQuery, user: User):
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    db = get_db()
    settings = await db.get_notification_settings(user.telegram_id)
    
    text = (
        f"<blockquote>⚙️ <b>Настройка порогов</b></blockquote>\n\n"
        f"Текущие пороги:\n"
        f"• Высокий CR: <code>{settings.high_cr_threshold}%</code>\n"
        f"• Падение метрик: <code>{settings.campaign_drop_threshold}%</code>\n"
        f"• Лимит расходов: <code>{settings.spend_limit_threshold}%</code>\n\n"
        f"Выбери параметр для изменения:"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Высокий CR", callback_data="notify:set_threshold:high_cr_threshold")
    builder.button(text="📉 Падение метрик", callback_data="notify:set_threshold:campaign_drop_threshold")
    builder.button(text="💰 Лимит расходов", callback_data="notify:set_threshold:spend_limit_threshold")
    builder.button(text="◀️ Назад", callback_data="alerts:settings")
    builder.adjust(1)
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("notify:set_threshold:"))
@require_permission(Permissions.VIEW_STATS)
async def start_set_threshold(callback: CallbackQuery, user: User, state: FSMContext):
    setting_name = callback.data.split(":")[-1]
    
    setting_labels = {
        "high_cr_threshold": "Высокий CR лидов",
        "campaign_drop_threshold": "Падение метрик кампаний",
        "spend_limit_threshold": "Лимит расходов"
    }
    
    label = setting_labels.get(setting_name, "Порог")
    
    await state.update_data(setting_name=setting_name)
    await state.set_state(NotificationThresholdStates.threshold_value)
    
    text = (
        f"<blockquote>⚙️ <b>Настройка порога</b></blockquote>\n\n"
        f"Параметр: <b>{label}</b>\n\n"
        f"Введи новое значение порога (число):"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("notify:thresholds"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(NotificationThresholdStates.threshold_value)
async def process_threshold_value(message: Message, state: FSMContext, user: User):
    data = await state.get_data()
    setting_name = data.get("setting_name")
    
    try:
        threshold_value = float(message.text.strip())
        
        if threshold_value < 0 or threshold_value > 100:
            await message.answer("Порог должен быть от 0 до 100", parse_mode="HTML")
            return
        
        db = get_db()
        await db.update_notification_setting(user.telegram_id, setting_name, threshold_value)
        
        text = format_success_message(f"Порог обновлен: {threshold_value}%")
        await message.answer(
            text,
            reply_markup=get_back_button("alerts:settings"),
            parse_mode="HTML"
        )
        
        await state.clear()
        
    except ValueError:
        await message.answer("Введи корректное число", parse_mode="HTML")
