# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger
from datetime import datetime, timedelta

from ..database.models import User
from ..config import Emoji, Permissions
from ..api import TrackerAPI
from ..keyboards.inline import (
    get_leads_list_keyboard,
    get_lead_actions,
    get_confirm_buttons,
    get_back_button
)
from ..utils.formatters import (
    format_lead_detailed,
    format_leads_list,
    format_success_message,
    format_error_message
)
from ..utils.states import PostbackStates, ImportSpendStates
from ..utils.helpers import get_relative_date, format_currency
from ..middlewares.role import require_permission

router = Router(name="tracker")

def get_tracker_api() -> TrackerAPI:

    from ..config import load_config
    config = load_config()
    return TrackerAPI(config.altercpa.api_token)

@router.callback_query(F.data == "tracker:leads")
@require_permission(Permissions.VIEW_LEADS)
async def show_leads_list(callback: CallbackQuery, user: User):

    api = get_tracker_api()
    
    try:
        to_date = get_relative_date(0)
        from_date = get_relative_date(7)
        
        response = await api.get_leads(
            from_date=from_date,
            to_date=to_date
        )
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
            await callback.answer()
            await api.close()
            return
        
        leads = api.parse_leads_list(response)
        
        if not leads:
            text = f"{Emoji.TRACKER} <b>Лиды</b>\n\nЛидов за последние 7 дней нет."
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
        else:
            leads.sort(key=lambda x: x.get('time', 0), reverse=True)
            
            text = format_leads_list(leads, page=1, per_page=10)
            await callback.message.edit_text(
                text,
                reply_markup=get_leads_list_keyboard(leads, page=1, per_page=10),
                parse_mode="HTML"
            )
        
        logger.info(f"User {user.telegram_id} viewed leads list")
        
    except Exception as e:
        logger.error(f"Error fetching leads: {e}")
        err_text = str(e)
        if "401" in err_text or '"error":"key"' in err_text or "'error':'key'" in err_text:
            err_text = "Неверный или просроченный API-ключ AlterCPA. Проверь ALTERCPA_API_TOKEN в .env"
        await callback.message.edit_text(
            format_error_message(f"Ошибка загрузки лидов: {err_text}"),
            reply_markup=get_back_button("menu:tracker"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("tracker:leads_page:"))
@require_permission(Permissions.VIEW_LEADS)
async def show_leads_page(callback: CallbackQuery, user: User):

    page = int(callback.data.split(":")[-1])
    
    api = get_tracker_api()
    
    try:
        to_date = get_relative_date(0)
        from_date = get_relative_date(7)
        
        response = await api.get_leads(from_date=from_date, to_date=to_date)
        leads = api.parse_leads_list(response)
        leads.sort(key=lambda x: x.get('time', 0), reverse=True)
        
        text = format_leads_list(leads, page=page, per_page=10)
        await callback.message.edit_text(
            text,
            reply_markup=get_leads_list_keyboard(leads, page=page, per_page=10),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error fetching leads: {e}")
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("lead:view:"))
@require_permission(Permissions.VIEW_LEADS)
async def show_lead_details(callback: CallbackQuery, user: User):

    lead_id = int(callback.data.split(":")[-1])
    
    api = get_tracker_api()
    
    try:
        to_date = get_relative_date(0)
        from_date = get_relative_date(30)
        
        response = await api.get_leads(from_date=from_date, to_date=to_date)
        leads = api.parse_leads_list(response)
        
        lead = next((l for l in leads if l.get('id') == lead_id), None)
        
        if not lead:
            await callback.answer("Лид не найден!", show_alert=True)
            await api.close()
            return
        
        text = format_lead_detailed(lead)
        
        from ..database import get_db
        db = get_db()
        
        async with db.get_session() as session:
            from sqlalchemy import select
            comments_query = select(Comment).where(
                Comment.entity_type == "lead",
                Comment.entity_id == lead_id
            )
            comments_result = await session.execute(comments_query)
            comments_count = len(list(comments_result.scalars().all()))
            
            if comments_count > 0:
                text += f"\n\n💬 <b>Комментариев:</b> {comments_count}"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_lead_actions(lead_id, user),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed lead {lead_id}")
        
    except Exception as e:
        logger.error(f"Error fetching lead: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "tracker:postback")
@require_permission(Permissions.SEND_POSTBACK)
async def start_postback(callback: CallbackQuery, state: FSMContext, user: User):

    text = (
        f"{Emoji.UPLOAD} <b>Отправка postback</b>\n\n"
        f"<b>Шаг 1/2:</b> ID клика\n\n"
        f"Отправь ID клика для отправки postback.\n\n"
        f"<i>Например: ac1337</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("menu:tracker"),
        parse_mode="HTML"
    )
    
    await state.set_state(PostbackStates.click_id)
    await callback.answer()

@router.message(PostbackStates.click_id)
async def process_postback_click_id(message: Message, state: FSMContext):

    click_id = message.text.strip()
    
    await state.update_data(click_id=click_id)
    
    text = (
        f"{Emoji.UPLOAD} <b>Отправка postback</b>\n\n"
        f"<b>Шаг 2/2:</b> Статус и цена\n\n"
        f"Отправь данные в формате:\n"
        f"<code>статус цена</code>\n\n"
        f"Статусы: new, hold, approve, cancel, trash\n\n"
        f"<i>Например:\n"
        f"approve 25\n"
        f"или просто: approve</i>"
    )
    
    await message.answer(
        text,
        parse_mode="HTML"
    )
    
    await state.set_state(PostbackStates.status)

@router.message(PostbackStates.status)
async def process_postback_status(message: Message, state: FSMContext, user: User):

    parts = message.text.strip().split()
    
    if not parts:
        await message.answer(
            format_error_message("Некорректный формат. Попробуй еще раз."),
            parse_mode="HTML"
        )
        return
    
    status = parts[0].lower()
    price = None
    
    if len(parts) > 1:
        try:
            price = float(parts[1])
        except ValueError:
            pass
    
    data = await state.get_data()
    click_id = data.get('click_id')
    
    api = get_tracker_api()
    
    try:
        response = await api.send_postback(
            click=click_id,
            status=status,
            price=price
        )
        
        if api.check_response(response):
            lead_id = response.get('id')
            lead_status = response.get('stage', status)
            
            success_text = format_success_message(
                f"Postback успешно отправлен!\n\n"
                f"<b>Лид:</b> #{lead_id}\n"
                f"<b>Статус:</b> {lead_status}\n"
                f"<b>Клик:</b> <code>{click_id}</code>"
            )
            
            if price:
                success_text += f"\n<b>Цена:</b> {format_currency(price)}"
            
            await message.answer(
                success_text,
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} sent postback for click {click_id}")
        else:
            error_msg = api.get_error_message(response)
            await message.answer(
                format_error_message(error_msg),
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Error sending postback: {e}")
        await message.answer(
            format_error_message(f"Ошибка отправки: {str(e)}"),
            reply_markup=get_back_button("menu:tracker"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()

@router.callback_query(F.data == "tracker:import_spend")
@require_permission(Permissions.IMPORT_SPEND)
async def start_import_spend(callback: CallbackQuery, state: FSMContext, user: User):

    text = (
        f"{Emoji.UPLOAD} <b>Импорт расходов</b>\n\n"
        f"<b>Шаг 1/3:</b> Период\n\n"
        f"Отправь даты в формате:\n"
        f"<code>YYYY-MM-DD YYYY-MM-DD</code>\n\n"
        f"<i>Например:\n"
        f"2024-01-01 2024-01-31</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("menu:tracker"),
        parse_mode="HTML"
    )
    
    await state.set_state(ImportSpendStates.period_from)
    await callback.answer()

@router.message(ImportSpendStates.period_from)
async def process_import_period(message: Message, state: FSMContext):

    parts = message.text.strip().split()
    
    if len(parts) != 2:
        await message.answer(
            format_error_message("Нужно две даты через пробел. Попробуй еще раз."),
            parse_mode="HTML"
        )
        return
    
    from_date = parts[0]
    to_date = parts[1]
    
    await state.update_data(from_date=from_date, to_date=to_date)
    
    text = (
        f"{Emoji.UPLOAD} <b>Импорт расходов</b>\n\n"
        f"<b>Шаг 2/3:</b> Стоимость\n\n"
        f"Отправь стоимость в формате:\n"
        f"<code>сумма валюта</code>\n\n"
        f"<i>Например:\n"
        f"1500 USD\n"
        f"или\n"
        f"0.50 EUR (цена за клик)</i>\n\n"
        f"Для CPC добавь <code>cpc</code> в начале:\n"
        f"<code>cpc 0.50 USD</code>"
    )
    
    await message.answer(
        text,
        parse_mode="HTML"
    )
    
    await state.set_state(ImportSpendStates.cost_value)

@router.message(ImportSpendStates.cost_value)
async def process_import_cost(message: Message, state: FSMContext, user: User):

    parts = message.text.strip().split()
    
    if len(parts) < 2:
        await message.answer(
            format_error_message("Некорректный формат. Попробуй еще раз."),
            parse_mode="HTML"
        )
        return
    
    is_cpc = parts[0].lower() == 'cpc'
    
    if is_cpc:
        if len(parts) < 3:
            await message.answer(
                format_error_message("Некорректный формат для CPC. Попробуй еще раз."),
                parse_mode="HTML"
            )
            return
        value = float(parts[1])
        currency = parts[2].upper()
    else:
        value = float(parts[0])
        currency = parts[1].upper()
    
    data = await state.get_data()
    from_date = data.get('from_date')
    to_date = data.get('to_date')
    
    api = get_tracker_api()
    
    try:
        if is_cpc:
            response = await api.import_spend(
                cpc=value,
                from_date=from_date,
                to_date=to_date,
                currency=currency
            )
        else:
            response = await api.import_spend(
                cost=value,
                from_date=from_date,
                to_date=to_date,
                currency=currency
            )
        
        if api.check_response(response):
            success_text = format_success_message(
                f"Расходы успешно импортированы!\n\n"
                f"<b>Период:</b> {from_date} - {to_date}\n"
                f"<b>{'CPC' if is_cpc else 'Сумма'}:</b> {format_currency(value, currency)}\n"
                f"<b>Обработано:</b> {response.get('ok', 0)} записей"
            )
            
            await message.answer(
                success_text,
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} imported spend: {value} {currency}")
        else:
            error_msg = api.get_error_message(response)
            await message.answer(
                format_error_message(error_msg),
                reply_markup=get_back_button("menu:tracker"),
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Error importing spend: {e}")
        await message.answer(
            format_error_message(f"Ошибка импорта: {str(e)}"),
            reply_markup=get_back_button("menu:tracker"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()

@router.callback_query(F.data.startswith("lead:change_status:"))
@require_permission(Permissions.SEND_POSTBACK)
async def change_lead_status(callback: CallbackQuery, user: User):
    lead_id = int(callback.data.split(":")[-1])
    
    text = f"<blockquote>{Emoji.EDIT} <b>Изменить статус лида #{lead_id}</b></blockquote>\n\nВыбери новый статус:"
    
    from ..keyboards.inline import get_lead_status_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_lead_status_keyboard(lead_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("lead:set_status:"))
@require_permission(Permissions.SEND_POSTBACK)
async def set_lead_status(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    lead_id = int(parts[2])
    new_status = parts[3]
    
    api = get_tracker_api()
    
    try:
        to_date = get_relative_date(0)
        from_date = get_relative_date(30)
        
        leads_response = await api.get_leads(from_date=from_date, to_date=to_date)
        leads = api.parse_leads_list(leads_response)
        
        lead = next((l for l in leads if l.get('id') == lead_id), None)
        
        if not lead:
            await callback.answer("Лид не найден!", show_alert=True)
            await api.close()
            return
        
        click_id = lead.get('click')
        if not click_id:
            await callback.answer("У лида нет click ID!", show_alert=True)
            await api.close()
            return
        
        response = await api.send_postback(click=click_id, status=new_status)
        
        if api.check_response(response):
            status_names = {
                'new': '🔵 New',
                'hold': '🟡 Hold',
                'approve': '🟢 Approve',
                'cancel': '🔴 Cancel',
                'trash': '⚫ Trash'
            }
            
            text = format_success_message(
                f"Статус лида #{lead_id} изменен на <b>{status_names.get(new_status, new_status)}</b>\n\n"
                f"Click: <code>{click_id}</code>"
            )
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"lead:view:{lead_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} changed lead {lead_id} (click={click_id}) status to {new_status}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg if error_msg else "Ошибка API"),
                reply_markup=get_back_button(f"lead:view:{lead_id}"),
                parse_mode="HTML"
            )
            
    except Exception as e:
        logger.error(f"Error changing lead status: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button(f"lead:view:{lead_id}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "tracker:leads_filter")
@require_permission(Permissions.VIEW_LEADS)
async def leads_filter(callback: CallbackQuery, user: User):
    text = f"<blockquote>{Emoji.FILTER} <b>Фильтр лидов</b></blockquote>\n\nВыбери статус для фильтрации:"
    
    from ..keyboards.inline import get_leads_filter_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_leads_filter_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("tracker:leads_status:"))
@require_permission(Permissions.VIEW_LEADS)
async def leads_by_status(callback: CallbackQuery, user: User):
    status = callback.data.split(":")[-1]
    
    api = get_tracker_api()
    
    try:
        if status == "all":
            response = await api.get_leads()
        else:
            response = await api.get_leads(status=status)
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("tracker:leads_filter"),
                parse_mode="HTML"
            )
            await callback.answer()
            await api.close()
            return
        
        leads = api.parse_leads_list(response)
        
        status_names = {
            'new': '🔵 New',
            'hold': '🟡 Hold',
            'approve': '🟢 Approve',
            'cancel': '🔴 Cancel',
            'trash': '⚫ Trash',
            'all': '📋 Все'
        }
        
        if not leads:
            text = f"<blockquote>{Emoji.TRACKER} <b>Лиды: {status_names.get(status, status)}</b></blockquote>\n\nЛидов не найдено."
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("tracker:leads_filter"),
                parse_mode="HTML"
            )
        else:
            text = f"<blockquote>{Emoji.TRACKER} <b>Лиды: {status_names.get(status, status)}</b></blockquote>\n\nНайдено: {len(leads)}"
            
            from ..keyboards.inline import get_leads_list_keyboard
            
            await callback.message.edit_text(
                text,
                reply_markup=get_leads_list_keyboard(leads, page=1, per_page=10),
                parse_mode="HTML"
            )
        
        logger.info(f"User {user.telegram_id} filtered leads by status: {status}")
        
    except Exception as e:
        logger.error(f"Error filtering leads: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button("tracker:leads_filter"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()
