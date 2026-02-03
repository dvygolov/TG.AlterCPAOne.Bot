# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..database import get_db
from ..config import Emoji, Roles, Permissions
from ..keyboards.inline import (
    get_team_list_keyboard,
    get_user_actions_keyboard,
    get_role_selection_keyboard,
    get_confirm_buttons,
    get_back_button
)
from ..utils.formatters import format_user_info, format_success_message, format_error_message, format_team_list
from ..utils.states import AddUserStates
from ..utils.helpers import validate_telegram_id
from ..middlewares.role import require_permission, require_role, get_role_name

router = Router(name="admin")

@router.callback_query(F.data == "team:list")
@require_permission(Permissions.VIEW_TEAM)
async def show_team_list(callback: CallbackQuery, user: User):

    db = get_db()
    users = await db.get_all_users(active_only=True)
    
    if not users:
        text = f"{Emoji.TEAM} <b>Команда</b>\n\nПока никого нет в команде."
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button("menu:team"),
            parse_mode="HTML"
        )
    else:
        text = format_team_list(users, page=1, per_page=10)
        await callback.message.edit_text(
            text,
            reply_markup=get_team_list_keyboard(users, page=1, per_page=10, current_user=user),
            parse_mode="HTML"
        )
    
    await callback.answer()
    logger.info(f"User {user.telegram_id} viewed team list")

@router.callback_query(F.data.startswith("team:list_page:"))
@require_permission(Permissions.VIEW_TEAM)
async def show_team_list_page(callback: CallbackQuery, user: User):

    page = int(callback.data.split(":")[-1])
    
    db = get_db()
    users = await db.get_all_users(active_only=True)
    
    text = format_team_list(users, page=page, per_page=10)
    await callback.message.edit_text(
        text,
        reply_markup=get_team_list_keyboard(users, page=page, per_page=10, current_user=user),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("team:view:"))
@require_permission(Permissions.VIEW_TEAM)
async def show_user_info(callback: CallbackQuery, user: User):

    user_id = int(callback.data.split(":")[-1])
    
    db = get_db()
    target_user = await db.get_user(user_id)
    
    if not target_user:
        await callback.answer("Пользователь не найден!", show_alert=True)
        return
    
    added_by_username = None
    if target_user.added_by:
        added_by_user = await db.get_user(target_user.added_by)
        if added_by_user:
            added_by_username = added_by_user.username
    
    text = format_user_info(target_user, added_by_username)
    
    await callback.message.edit_text(
        text,
        reply_markup=get_user_actions_keyboard(user_id, user),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "team:add")
@require_permission(Permissions.MANAGE_TEAM)
async def start_add_user(callback: CallbackQuery, state: FSMContext, user: User):

    text = (
        f"{Emoji.CREATE} <b>Добавление пользователя</b>\n\n"
        f"Отправь мне <b>Telegram ID</b> пользователя, которого хочешь добавить.\n\n"
        f"<i>Пользователь может узнать свой ID у бота @userinfobot</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("menu:team"),
        parse_mode="HTML"
    )
    
    await state.set_state(AddUserStates.user_id)
    await callback.answer()

@router.message(AddUserStates.user_id)
async def process_add_user_id(message: Message, state: FSMContext, user: User):

    user_id = validate_telegram_id(message.text)
    
    if not user_id:
        await message.answer(
            format_error_message("Некорректный Telegram ID. Попробуй еще раз."),
            parse_mode="HTML"
        )
        return
    
    db = get_db()
    existing_user = await db.get_user(user_id)
    
    if existing_user:
        await message.answer(
            format_error_message("Этот пользователь уже в команде!"),
            reply_markup=get_back_button("menu:team"),
            parse_mode="HTML"
        )
        await state.clear()
        return
    
    await state.update_data(user_id=user_id)
    
    text = (
        f"{Emoji.CREATE} <b>Выбор роли</b>\n\n"
        f"Выбери роль для пользователя <code>{user_id}</code>:"
    )
    
    await message.answer(
        text,
        reply_markup=get_role_selection_keyboard(user_id),
        parse_mode="HTML"
    )
    
    await state.set_state(AddUserStates.role)

@router.callback_query(F.data.startswith("team:set_role:"), AddUserStates.role)
async def process_add_user_role(callback: CallbackQuery, state: FSMContext, user: User):

    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    user_id = int(parts[2])
    role = parts[3]
    
    db = get_db()
    
    try:
        new_user = await db.add_user(
            telegram_id=user_id,
            role=role,
            added_by=user.telegram_id
        )
        
        role_name = get_role_name(role)
        success_text = format_success_message(
            f"Пользователь <code>{user_id}</code> добавлен с ролью <b>{role_name}</b>.\n\n"
            f"Он сможет использовать бота после отправки команды /start"
        )
        
        await callback.message.edit_text(
            success_text,
            reply_markup=get_back_button("team:list"),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} added user {user_id} with role {role}")
        
    except Exception as e:
        logger.error(f"Error adding user: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка при добавлении пользователя: {str(e)}"),
            reply_markup=get_back_button("menu:team"),
            parse_mode="HTML"
        )
    
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "team:roles")
@require_permission(Permissions.MANAGE_TEAM)
async def show_roles_info(callback: CallbackQuery, user: User):
    text = (
        f"<blockquote>⚙️ <b>Роли в системе</b></blockquote>\n\n"
        f"<b>👑 Owner (Владелец)</b>\n"
        f"Полный доступ ко всему. Только один.\n\n"
        f"<b>⭐ Admin (Админ)</b>\n"
        f"Управление командой, все функции фильтров и трекера.\n\n"
        f"<b>👤 Manager (Менеджер)</b>\n"
        f"Работа с кампаниями, лидами, статистикой. Без управления командой.\n\n"
        f"<b>👁 Viewer (Наблюдатель)</b>\n"
        f"Только просмотр кампаний, лидов, статистики.\n\n"
        f"<i>Чтобы изменить роль пользователя, выбери его из списка команды.</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("menu:team"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("team:change_role:"))
@require_permission(Permissions.MANAGE_TEAM)
async def start_change_role(callback: CallbackQuery, user: User):

    user_id = int(callback.data.split(":")[-1])
    
    text = (
        f"{Emoji.EDIT} <b>Изменение роли</b>\n\n"
        f"Выбери новую роль для пользователя <code>{user_id}</code>:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_role_selection_keyboard(user_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("team:set_role:"))
@require_permission(Permissions.MANAGE_TEAM)
async def process_change_role(callback: CallbackQuery, user: User):

    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    user_id = int(parts[2])
    new_role = parts[3]
    
    db = get_db()
    
    target_user = await db.get_user(user_id)
    if not target_user:
        await callback.answer("Пользователь не найден!", show_alert=True)
        return
    
    if user_id == user.telegram_id:
        await callback.answer("Нельзя изменить роль самому себе!", show_alert=True)
        return
    
    success = await db.update_user_role(user_id, new_role)
    
    if success:
        role_name = get_role_name(new_role)
        success_text = format_success_message(
            f"Роль пользователя @{target_user.username or user_id} изменена на <b>{role_name}</b>"
        )
        
        await callback.message.edit_text(
            success_text,
            reply_markup=get_back_button("team:list"),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} changed role of user {user_id} to {new_role}")
    else:
        await callback.message.edit_text(
            format_error_message("Не удалось изменить роль пользователя"),
            reply_markup=get_back_button("team:list"),
            parse_mode="HTML"
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("team:remove:"))
@require_permission(Permissions.MANAGE_TEAM)
async def confirm_remove_user(callback: CallbackQuery, user: User):

    user_id = int(callback.data.split(":")[-1])
    
    text = (
        f"{Emoji.WARNING} <b>Удаление пользователя</b>\n\n"
        f"Ты уверен, что хочешь удалить пользователя <code>{user_id}</code> из команды?\n\n"
        f"Это действие нельзя отменить!"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_confirm_buttons(f"remove_user:{user_id}", user_id, "team:list"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm:remove_user:"))
@require_permission(Permissions.MANAGE_TEAM)
async def process_remove_user(callback: CallbackQuery, user: User):

    user_id = int(callback.data.split(":")[-1])
    
    if user_id == user.telegram_id:
        await callback.answer("Нельзя удалить самого себя!", show_alert=True)
        return
    
    db = get_db()
    success = await db.remove_user(user_id)
    
    if success:
        success_text = format_success_message(
            f"Пользователь <code>{user_id}</code> удален из команды"
        )
        
        await callback.message.edit_text(
            success_text,
            reply_markup=get_back_button("team:list"),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} removed user {user_id}")
    else:
        await callback.message.edit_text(
            format_error_message("Не удалось удалить пользователя"),
            reply_markup=get_back_button("team:list"),
            parse_mode="HTML"
        )
    
    await callback.answer()
