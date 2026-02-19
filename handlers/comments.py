# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User, Comment
from ..database import get_db
from ..config import Emoji, Permissions
from ..keyboards.inline import get_back_button
from ..utils.formatters import format_success_message, format_error_message
from ..utils.states import CommentStates
from ..middlewares.role import require_permission

router = Router(name="comments")

@router.callback_query(F.data.startswith("comment:add:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def start_add_comment(callback: CallbackQuery, user: User, state: FSMContext):
    parts = callback.data.split(":")
    entity_type = parts[2]
    entity_id = int(parts[3])
    
    await state.update_data(entity_type=entity_type, entity_id=entity_id)
    
    entity_names = {
        "campaign": "кампании",
        "lead": "лида"
    }
    
    text = (
        f"<blockquote>💬 <b>Добавить комментарий</b></blockquote>\n\n"
        f"Введи комментарий для {entity_names.get(entity_type, 'элемента')} #{entity_id}:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button(f"{entity_type}:view:{entity_id}"),
        parse_mode="HTML"
    )
    
    await state.set_state(CommentStates.text)
    await callback.answer()

@router.message(CommentStates.text)
async def process_comment_text(message: Message, state: FSMContext, user: User):
    data = await state.get_data()
    entity_type = data.get('entity_type')
    entity_id = data.get('entity_id')
    comment_text = message.text.strip()
    
    db = get_db()
    
    try:
        async with db.get_session() as session:
            comment = Comment(
                user_id=user.telegram_id,
                entity_type=entity_type,
                entity_id=entity_id,
                text=comment_text
            )
            session.add(comment)
            await session.commit()
            
            text = format_success_message("Комментарий добавлен!")
            await message.answer(
                text,
                reply_markup=get_back_button(f"{entity_type}:view:{entity_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} added comment to {entity_type} {entity_id}")
    
    except Exception as e:
        logger.error(f"Error adding comment: {e}")
        await message.answer(
            format_error_message(f"Ошибка: {str(e)}"),
            parse_mode="HTML"
        )
    finally:
        await state.clear()

@router.callback_query(F.data.startswith("comment:list:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def list_comments(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    entity_type = parts[2]
    entity_id = int(parts[3])
    
    db = get_db()
    
    try:
        async with db.get_session() as session:
            from sqlalchemy import select
            query = select(Comment).where(
                Comment.entity_type == entity_type,
                Comment.entity_id == entity_id
            ).order_by(Comment.created_at.desc())
            
            result = await session.execute(query)
            comments = list(result.scalars().all())
            
            if not comments:
                text = (
                    f"<blockquote>💬 <b>Комментарии</b></blockquote>\n\n"
                    f"Пока нет комментариев."
                )
            else:
                lines = [f"<blockquote>💬 <b>Комментарии ({len(comments)})</b></blockquote>\n"]
                
                for comment in comments[:10]:
                    username = comment.user.username or f"User{comment.user.telegram_id}"
                    time_str = comment.created_at.strftime("%d.%m %H:%M")
                    lines.append(
                        f"<b>@{username}</b> <i>{time_str}</i>\n"
                        f"{comment.text}\n"
                    )
                
                text = "\n".join(lines)
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"{entity_type}:view:{entity_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} viewed comments for {entity_type} {entity_id}")
    
    except Exception as e:
        logger.error(f"Error listing comments: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()
