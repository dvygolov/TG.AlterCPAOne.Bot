# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..config import Emoji, Permissions
from ..services.templates import TemplateService, CampaignTemplate
from ..database import get_db
from ..keyboards.inline import get_back_button
from ..utils.formatters import format_success_message, format_error_message
from ..utils.states import CreateTemplateStates
from ..middlewares.role import require_permission

router = Router(name="templates")

def get_template_service() -> TemplateService:
    return TemplateService(get_db())

@router.callback_query(F.data == "templates:list")
@require_permission(Permissions.CREATE_CAMPAIGN)
async def list_templates(callback: CallbackQuery, user: User):
    service = get_template_service()
    
    try:
        templates = await service.list_templates(user_id=user.telegram_id)
        
        if not templates:
            text = (
                f"<blockquote>{Emoji.SETTINGS} <b>Шаблоны кампаний</b></blockquote>\n\n"
                f"У тебя пока нет сохраненных шаблонов.\n\n"
                f"Создай шаблон из существующей кампании или создай новый."
            )
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
        else:
            from ..keyboards.inline import get_templates_list_keyboard
            text = (
                f"<blockquote>{Emoji.SETTINGS} <b>Шаблоны кампаний</b></blockquote>\n\n"
                f"Найдено шаблонов: {len(templates)}\n\n"
                f"Выбери шаблон:"
            )
            await callback.message.edit_text(
                text,
                reply_markup=get_templates_list_keyboard(templates, user),
                parse_mode="HTML"
            )
        
        logger.info(f"User {user.telegram_id} viewed templates list")
        
    except Exception as e:
        logger.error(f"Error listing templates: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button("menu:filters"),
            parse_mode="HTML"
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("template:view:"))
@require_permission(Permissions.CREATE_CAMPAIGN)
async def view_template(callback: CallbackQuery, user: User):
    template_id = int(callback.data.split(":")[-1])
    service = get_template_service()
    
    try:
        template = await service.get_template(template_id)
        
        if not template:
            await callback.answer("Шаблон не найден", show_alert=True)
            return
        
        text = (
            f"<blockquote>{Emoji.SETTINGS} <b>Шаблон: {template.name}</b></blockquote>\n\n"
        )
        
        if template.description:
            text += f"<i>{template.description}</i>\n\n"
        
        if template.domain:
            text += f"🌐 <b>Домен:</b> <code>{template.domain}</code>\n"
        if template.geo:
            text += f"🌍 <b>GEO:</b> {template.geo.replace(',', ', ').upper()}\n"
        if template.black:
            text += f"🎯 <b>Target:</b> <code>{template.black[:40]}...</code>\n"
        if template.white:
            text += f"🛡️ <b>Dummy:</b> <code>{template.white[:40]}...</code>\n"
        
        from ..keyboards.inline import get_template_actions_keyboard
        await callback.message.edit_text(
            text,
            reply_markup=get_template_actions_keyboard(template_id, user),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error viewing template: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("template:apply:"))
@require_permission(Permissions.CREATE_CAMPAIGN)
async def apply_template(callback: CallbackQuery, user: User, state: FSMContext):
    template_id = int(callback.data.split(":")[-1])
    service = get_template_service()
    
    try:
        template_data = await service.apply_template(template_id)
        
        if not template_data:
            await callback.answer("Ошибка применения шаблона", show_alert=True)
            return
        
        await state.update_data(template_data=template_data)
        
        text = (
            f"<blockquote>{Emoji.CREATE} <b>Создание кампании из шаблона</b></blockquote>\n\n"
            f"Шаблон применен!\n\n"
            f"Теперь введи домен для новой кампании:"
        )
        
        from ..utils.states import CreateCampaignStates
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button("templates:list"),
            parse_mode="HTML"
        )
        
        await state.set_state(CreateCampaignStates.domain)
        
        logger.info(f"User {user.telegram_id} applied template {template_id}")
        
    except Exception as e:
        logger.error(f"Error applying template: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("template:save_from_campaign:"))
@require_permission(Permissions.CREATE_CAMPAIGN)
async def save_template_from_campaign(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    from ..api import FilterAPI
    from ..config import load_config
    config = load_config()
    api = FilterAPI(config.altercpa.api_token)
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if not api.check_response(response):
            await callback.answer("Ошибка загрузки кампании", show_alert=True)
            return
        
        await state.update_data(campaign_data=response, campaign_id=campaign_id)
        
        text = (
            f"<blockquote>{Emoji.SETTINGS} <b>Создание шаблона</b></blockquote>\n\n"
            f"Кампания #{campaign_id} загружена.\n\n"
            f"Введи название для шаблона:"
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
            parse_mode="HTML"
        )
        
        await state.set_state(CreateTemplateStates.name)
        
    except Exception as e:
        logger.error(f"Error saving template from campaign: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()


@router.message(CreateTemplateStates.name)
async def process_template_name(message: Message, state: FSMContext, user: User):
    template_name = message.text.strip()
    
    if len(template_name) < 3:
        await message.answer(
            format_error_message("Название должно быть минимум 3 символа"),
            parse_mode="HTML"
        )
        return
    
    await state.update_data(template_name=template_name)
    
    text = (
        f"<blockquote>{Emoji.SETTINGS} <b>Описание шаблона</b></blockquote>\n\n"
        f"Название: <b>{template_name}</b>\n\n"
        f"Введи описание (опционально) или отправь <code>skip</code> для пропуска:"
    )
    
    await message.answer(
        text,
        parse_mode="HTML"
    )
    
    await state.set_state(CreateTemplateStates.description)


@router.message(CreateTemplateStates.description)
async def process_template_description(message: Message, state: FSMContext, user: User):
    description = message.text.strip() if message.text.strip().lower() != "skip" else None
    
    data = await state.get_data()
    campaign_data = data.get('campaign_data')
    template_name = data.get('template_name')
    
    if not campaign_data or not template_name:
        await message.answer(
            format_error_message("Ошибка данных"),
            parse_mode="HTML"
        )
        await state.clear()
        return
    
    service = get_template_service()
    
    try:
        template_data = {
            'domain': campaign_data.get('domain'),
            'geo': campaign_data.get('geo', []),
            'black': campaign_data.get('black'),
            'white': campaign_data.get('white'),
            'mode': campaign_data.get('mode', 0),
            'mblack': campaign_data.get('mblack', 0),
            'mwhite': campaign_data.get('mwhite', 0),
            'mobile': campaign_data.get('mobile', 0),
            'proto': campaign_data.get('proto', 0),
            'os': campaign_data.get('os', []),
            'browser': campaign_data.get('browser', [])
        }
        
        template = await service.create_template(
            name=template_name,
            created_by=user.telegram_id,
            template_data=template_data,
            description=description
        )
        
        text = format_success_message(
            f"Шаблон <b>{template_name}</b> создан!\n\n"
            f"ID: <code>{template.id}</code>"
        )
        
        await message.answer(
            text,
            reply_markup=get_back_button("templates:list"),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} created template {template.id}")
        
    except Exception as e:
        logger.error(f"Error creating template: {e}")
        await message.answer(
            format_error_message(f"Ошибка создания: {str(e)}"),
            parse_mode="HTML"
        )
    finally:
        await state.clear()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if not api.check_response(response):
            await callback.answer("Ошибка загрузки кампании", show_alert=True)
            return
        
        await state.update_data(campaign_data=response, campaign_id=campaign_id)
        
        text = (
            f"<blockquote>{Emoji.SETTINGS} <b>Создание шаблона</b></blockquote>\n\n"
            f"Кампания #{campaign_id} загружена.\n\n"
            f"Введи название для шаблона:"
        )
        
        from ..utils.states import CreateTemplateStates
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
            parse_mode="HTML"
        )
        
        await state.set_state(CreateTemplateStates.name)
        
    except Exception as e:
        logger.error(f"Error saving template from campaign: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("template:delete:"))
@require_permission(Permissions.CREATE_CAMPAIGN)
async def delete_template(callback: CallbackQuery, user: User):
    template_id = int(callback.data.split(":")[-1])
    service = get_template_service()
    
    try:
        success = await service.delete_template(template_id, user.telegram_id)
        
        if success:
            text = format_success_message(f"Шаблон #{template_id} удален")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("templates:list"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} deleted template {template_id}")
        else:
            await callback.answer("Не удалось удалить шаблон", show_alert=True)
        
    except Exception as e:
        logger.error(f"Error deleting template: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    
    await callback.answer()
