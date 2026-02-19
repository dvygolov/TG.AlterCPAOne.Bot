# by ment0r_tg

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..config import Emoji, Permissions
from ..keyboards.inline import get_main_menu, get_filter_menu, get_tracker_menu, get_stats_menu, get_team_menu, get_back_button
from ..utils.formatters import format_user_profile
from ..middlewares.role import get_role_emoji, get_role_name

router = Router(name="start")

BOT_NAME = "Mentor Team"

@router.message(Command("start"))
async def cmd_start(message: Message, user: User):
    role_emoji = get_role_emoji(user.role)
    role_name = get_role_name(user.role)
    
    welcome_text = (
        f"<blockquote>🎯 <b>{BOT_NAME}</b>\n{role_emoji} {role_name}</blockquote>\n\n"
        f"👋 <b>Привет, {message.from_user.first_name}!</b>\n\n"
        f"<b>⚡ Возможности:</b>\n"
        f"├ 🔍 Фильтрация трафика\n"
        f"├ 📊 Трекинг лидов\n"
        f"├ 📈 Расширенная аналитика\n"
        f"├ 📋 Шаблоны кампаний\n"
        f"├ 🔔 Умные уведомления\n"
        f"├ 🤖 Автоматизация\n"
        f"├ 💬 Комментарии\n"
        f"└ 👥 Командная работа\n\n"
        f"<i>👇 Выбери раздел</i>"
    )
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu(user),
        parse_mode="HTML"
    )
    
    logger.info(f"User {user.telegram_id} started the bot")

@router.callback_query(F.data == "menu:main")
async def show_main_menu(callback: CallbackQuery, user: User):
    role_emoji = get_role_emoji(user.role)
    role_name = get_role_name(user.role)
    
    text = (
        f"<blockquote>🎯 <b>{BOT_NAME}</b>\n{role_emoji} {role_name}</blockquote>\n\n"
        f"<b>🏠 Главное меню</b>\n\n"
        f"<b>✨ Новое в 2026:</b>\n"
        f"• 📊 Графики и дашборды\n"
        f"• 📋 Шаблоны кампаний\n"
        f"• 🔔 Умные уведомления\n"
        f"• 🤖 Автоматизация\n"
        f"• 💬 Комментарии\n\n"
        f"<i>👇 Выбери раздел</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_main_menu(user),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:filters")
async def show_filters_menu(callback: CallbackQuery, user: User):
    from ..keyboards.inline import get_templates_list_keyboard
    from ..services.templates import TemplateService
    from ..database import get_db
    
    text = (
        f"<b>🔍 Фильтры трафика</b>\n\n"
        f"┌ 📋 <b>Кампании</b>\n"
        f"│    Список и управление\n"
        f"├ ➕ <b>Создать</b>\n"
        f"│    Новая кампания\n"
        f"├ 📋 <b>Шаблоны</b>\n"
        f"│    Сохраненные шаблоны\n"
        f"├ 🚫 <b>Блокировка</b>\n"
        f"│    IP и headers\n"
        f"└ 🔎 <b>Проверка</b>\n"
        f"     Тест визита\n\n"
        f"<i>👇 Выбери действие</i>"
    )
    
    menu = get_filter_menu(user)
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        from aiogram.types import InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder.from_markup(menu)
        builder.row(InlineKeyboardButton(text="📋 Шаблоны", callback_data="templates:list"))
        menu = builder.as_markup()
    
    await callback.message.edit_text(
        text,
        reply_markup=menu,
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:tracker")
async def show_tracker_menu(callback: CallbackQuery, user: User):
    text = (
        f"<b>📊 Трекер лидов</b>\n\n"
        f"┌ 📋 <b>Все лиды</b>\n"
        f"│    Просмотр и фильтрация\n"
        f"├ 📤 <b>Postback</b>\n"
        f"│    Отправка статусов\n"
        f"└ 💰 <b>Расходы</b>\n"
        f"     Импорт spend для ROI\n\n"
        f"<i>👇 Выбери действие</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_tracker_menu(user),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:stats")
async def show_stats_menu(callback: CallbackQuery, user: User):
    from ..keyboards.inline import get_analytics_menu_keyboard
    
    text = (
        f"<b>📈 Статистика</b>\n\n"
        f"┌ 📅 <b>Периоды</b>\n"
        f"│    Сегодня • Вчера • Неделя\n"
        f"│    Месяц • Свой период\n"
        f"├ 📊 <b>Группировки</b>\n"
        f"│    20+ вариантов анализа\n"
        f"├ 📈 <b>Аналитика</b>\n"
        f"│    Графики • Сравнения • Дашборд\n"
        f"└ 📤 <b>Экспорт</b>\n"
        f"     Выгрузка в CSV\n\n"
        f"<i>👇 Выбери раздел</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_analytics_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:team")
async def show_team_menu(callback: CallbackQuery, user: User):
    text = (
        f"<b>👥 Команда</b>\n\n"
        f"┌ 👤 <b>Участники</b>\n"
        f"│    Список команды\n"
        f"├ ➕ <b>Добавить</b>\n"
        f"│    Новый участник\n"
        f"└ ⚙️ <b>Роли</b>\n"
        f"     Права доступа\n\n"
        f"<i>👇 Выбери действие</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_team_menu(user),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:profile")
async def show_profile(callback: CallbackQuery, user: User):
    profile_text = format_user_profile(user)
    
    await callback.message.edit_text(
        profile_text,
        reply_markup=get_back_button("menu:main"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "menu:help")
async def show_help(callback: CallbackQuery, user: User):
    help_text = (
        f"<b>❓ Справка</b>\n\n"
        f"<b>🔍 Фильтры</b>\n"
        f"├ Создание кампаний\n"
        f"├ Настройка правил\n"
        f"├ Блокировка IP/headers\n"
        f"└ Скачивание index.php\n\n"
        f"<b>📊 Трекер</b>\n"
        f"├ Просмотр лидов\n"
        f"├ Отправка postback\n"
        f"└ Импорт расходов\n\n"
        f"<b>📈 Статистика</b>\n"
        f"├ 20+ группировок\n"
        f"├ Фильтры по ОС/браузерам\n"
        f"└ Экспорт в CSV\n\n"
        f"<b>👥 Команда</b>\n"
        f"├ Добавление участников\n"
        f"└ Управление ролями"
    )
    
    await callback.message.edit_text(
        help_text,
        reply_markup=get_back_button("menu:main"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery):
    await callback.answer()
