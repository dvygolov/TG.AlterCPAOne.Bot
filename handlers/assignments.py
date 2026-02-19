# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User, CampaignAssignment
from ..database import get_db
from ..config import Emoji, Permissions
from ..keyboards.inline import get_back_button, get_users_selection_keyboard
from ..utils.formatters import format_success_message, format_error_message
from ..middlewares.role import require_permission
from sqlalchemy import select

router = Router(name="assignments")

@router.callback_query(F.data.startswith("assign:campaign:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def start_assign_campaign(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    db = get_db()
    
    try:
        users = await db.get_all_users(active_only=True)
        
        if not users:
            await callback.answer("Нет пользователей для назначения", show_alert=True)
            return
        
        await state.update_data(campaign_id=campaign_id)
        
        from ..keyboards.inline import get_users_selection_keyboard
        text = (
            f"<blockquote>👤 <b>Назначить ответственного</b></blockquote>\n\n"
            f"Кампания: <code>#{campaign_id}</code>\n\n"
            f"Выбери пользователя:"
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_users_selection_keyboard(users, f"assign:select:{campaign_id}"),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error starting assignment: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("assign:select:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def process_assignment(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    campaign_id = int(parts[2])
    assignee_id = int(parts[3])
    
    db = get_db()
    
    try:
        async with db.get_session() as session:
            existing = await session.execute(
                select(CampaignAssignment).where(
                    CampaignAssignment.campaign_id == campaign_id,
                    CampaignAssignment.user_id == assignee_id
                )
            )
            
            if existing.scalar_one_or_none():
                await callback.answer("Пользователь уже назначен на эту кампанию", show_alert=True)
                return
            
            assignment = CampaignAssignment(
                campaign_id=campaign_id,
                user_id=assignee_id,
                assigned_by=user.telegram_id
            )
            session.add(assignment)
            await session.commit()
            
            assignee = await db.get_user(assignee_id)
            assignee_name = assignee.username if assignee else f"User{assignee_id}"
            
            text = format_success_message(
                f"Ответственный назначен!\n\n"
                f"Кампания: <code>#{campaign_id}</code>\n"
                f"Ответственный: <b>@{assignee_name}</b>"
            )
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} assigned campaign {campaign_id} to {assignee_id}")
    
    except Exception as e:
        logger.error(f"Error processing assignment: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("assign:view:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def view_assignments(callback: CallbackQuery, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    db = get_db()
    
    try:
        async with db.get_session() as session:
            query = select(CampaignAssignment).where(
                CampaignAssignment.campaign_id == campaign_id
            )
            result = await session.execute(query)
            assignments = list(result.scalars().all())
            
            if not assignments:
                text = (
                    f"<blockquote>👤 <b>Ответственные</b></blockquote>\n\n"
                    f"На кампанию #{campaign_id} пока никто не назначен."
                )
            else:
                lines = [f"<blockquote>👤 <b>Ответственные ({len(assignments)})</b></blockquote>\n"]
                
                for assignment in assignments:
                    assignee = await db.get_user(assignment.user_id)
                    assignee_name = assignee.username if assignee else f"User{assignment.user_id}"
                    time_str = assignment.assigned_at.strftime("%d.%m.%Y")
                    lines.append(f"• <b>@{assignee_name}</b> (с {time_str})")
                
                text = "\n".join(lines)
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Error viewing assignments: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()
