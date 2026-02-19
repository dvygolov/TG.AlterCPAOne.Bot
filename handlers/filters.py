# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from loguru import logger

from ..database.models import User
from ..config import Emoji, Permissions
from ..api import FilterAPI
from ..keyboards.inline import (
    get_campaigns_list_keyboard,
    get_campaign_actions,
    get_confirm_buttons,
    get_back_button
)
from ..utils.formatters import (
    format_campaign_detailed,
    format_success_message,
    format_error_message,
    format_warning_message
)
from ..utils.visualizations import format_progress_bar_html, format_metric_with_indicator
from ..utils.states import CreateCampaignStates, BlockIPStates, EditCampaignStates, CheckVisitStates
from ..utils.helpers import parse_countries
from ..middlewares.role import require_permission

router = Router(name="filters")

def get_filter_api() -> FilterAPI:

    from ..config import load_config
    config = load_config()
    return FilterAPI(config.altercpa.api_token)

@router.callback_query(F.data == "filters:list")
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def show_campaigns_list(callback: CallbackQuery, user: User):
    api = get_filter_api()
    
    try:
        response = await api.list_campaigns()
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
            await callback.answer()
            await api.close()
            return
        
        campaigns = api.parse_campaigns_list(response)
        
        if not campaigns:
            text = f"<blockquote>{Emoji.FILTER} <b>Кампании фильтрации</b></blockquote>\n\nКампаний пока нет."
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
        else:
            text = f"<blockquote>{Emoji.FILTER} <b>Кампании фильтрации</b></blockquote>\n\nВсего: {len(campaigns)}\n\nВыбери кампанию:"
            await callback.message.edit_text(
                text,
                reply_markup=get_campaigns_list_keyboard(campaigns, page=1, per_page=10, user=user),
                parse_mode="HTML"
            )
        
        logger.info(f"User {user.telegram_id} viewed campaigns list")
        
    except Exception as e:
        logger.error(f"Error fetching campaigns: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка загрузки кампаний: {str(e)}"),
            reply_markup=get_back_button("menu:filters"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("filters:list_page:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def show_campaigns_page(callback: CallbackQuery, user: User):

    page = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.list_campaigns()
        campaigns = api.parse_campaigns_list(response)
        
        text = f"{Emoji.FILTER} <b>Кампании фильтрации</b>\n\nВсего: {len(campaigns)}\n\nВыбери кампанию:"
        await callback.message.edit_text(
            text,
            reply_markup=get_campaigns_list_keyboard(campaigns, page=page, per_page=10, user=user),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error fetching campaigns: {e}")
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:view:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def show_campaign_details(callback: CallbackQuery, user: User):

    campaign_id = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.answer(error_msg, show_alert=True)
            await api.close()
            return
        
        text = format_campaign_detailed(response)
        
        from ..database import get_db
        db = get_db()
        
        async with db.get_session() as session:
            from sqlalchemy import select
            assignments_query = select(CampaignAssignment).where(
                CampaignAssignment.campaign_id == campaign_id
            )
            assignments_result = await session.execute(assignments_query)
            assignments = list(assignments_result.scalars().all())
            
            if assignments:
                assignees = []
                for assignment in assignments:
                    assignee = await db.get_user(assignment.user_id)
                    if assignee:
                        assignees.append(f"@{assignee.username or f'User{assignee.telegram_id}'}")
                if assignees:
                    text += f"\n\n👤 <b>Ответственные:</b> {', '.join(assignees)}"
            
            comments_query = select(Comment).where(
                Comment.entity_type == "campaign",
                Comment.entity_id == campaign_id
            )
            comments_result = await session.execute(comments_query)
            comments_count = len(list(comments_result.scalars().all()))
            
            if comments_count > 0:
                text += f"\n💬 <b>Комментариев:</b> {comments_count}"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_campaign_actions(campaign_id, user),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed campaign {campaign_id}")
        
    except Exception as e:
        logger.error(f"Error fetching campaign: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:download:"))
@require_permission(Permissions.DOWNLOAD_FILTER)
async def download_campaign_filter(callback: CallbackQuery, user: User):

    campaign_id = int(callback.data.split(":")[-1])
    
    await callback.answer("Загружаю фильтр...")
    
    api = get_filter_api()
    
    try:
        response = await api.download_filter(uid=campaign_id)
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.answer(
                format_error_message(error_msg),
                parse_mode="HTML"
            )
            await api.close()
            return
        
        filter_content = response.get('data', '')
        
        if filter_content:
            file = BufferedInputFile(
                filter_content.encode('utf-8'),
                filename=f"filter_{campaign_id}.php"
            )
            
            await callback.message.answer_document(
                document=file,
                caption=f"{Emoji.SUCCESS} Фильтр для кампании #{campaign_id}"
            )
            
            logger.info(f"User {user.telegram_id} downloaded filter for campaign {campaign_id}")
        else:
            await callback.message.answer(
                format_error_message("Не удалось получить содержимое фильтра"),
                parse_mode="HTML"
            )
        
    except Exception as e:
        logger.error(f"Error downloading filter: {e}")
        await callback.message.answer(
            format_error_message(f"Ошибка загрузки: {str(e)}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()

@router.callback_query(F.data.startswith("campaign:delete:"))
@require_permission(Permissions.DELETE_CAMPAIGN)
async def confirm_delete_campaign(callback: CallbackQuery, user: User):

    campaign_id = int(callback.data.split(":")[-1])
    
    text = (
        f"{Emoji.WARNING} <b>Удаление кампании</b>\n\n"
        f"Ты уверен, что хочешь удалить кампанию <code>#{campaign_id}</code>?\n\n"
        f"Это действие нельзя отменить!"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_confirm_buttons(f"delete_campaign", campaign_id, "filters:list"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm:delete_campaign:"))
@require_permission(Permissions.DELETE_CAMPAIGN)
async def process_delete_campaign(callback: CallbackQuery, user: User):

    campaign_id = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.delete_campaign(uid=campaign_id)
        
        if api.check_response(response):
            success_text = format_success_message(
                f"Кампания <code>#{campaign_id}</code> успешно удалена"
            )
            
            await callback.message.edit_text(
                success_text,
                reply_markup=get_back_button("filters:list"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} deleted campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("filters:list"),
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Error deleting campaign: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка удаления: {str(e)}"),
            reply_markup=get_back_button("filters:list"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "filters:create")
@require_permission(Permissions.CREATE_CAMPAIGN)
async def start_create_campaign(callback: CallbackQuery, state: FSMContext, user: User):

    text = (
        f"{Emoji.CREATE} <b>Создание кампании</b>\n\n"
        f"<b>Шаг 1/3:</b> Домен\n\n"
        f"Отправь домен для новой кампании (без http://).\n\n"
        f"<i>Например: mydomain.com</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("filters:list"),
        parse_mode="HTML"
    )
    
    await state.set_state(CreateCampaignStates.domain)
    await callback.answer()

@router.message(CreateCampaignStates.domain)
async def process_campaign_domain(message: Message, state: FSMContext):

    domain = message.text.strip().lower()
    
    domain = domain.replace('http://', '').replace('https://', '').replace('www.', '')
    
    await state.update_data(domain=domain)
    
    text = (
        f"{Emoji.CREATE} <b>Создание кампании</b>\n\n"
        f"<b>Шаг 2/3:</b> Страны\n\n"
        f"Отправь список стран через запятую или пробел (двухбуквенные коды).\n\n"
        f"<i>Например: ru, ua, kz или us gb de</i>\n\n"
        f"Или отправь <code>all</code> для всех стран."
    )
    
    await message.answer(
        text,
        parse_mode="HTML"
    )
    
    await state.set_state(CreateCampaignStates.geo)

@router.message(CreateCampaignStates.geo)
async def process_campaign_geo(message: Message, state: FSMContext):

    text = message.text.strip().lower()
    
    if text == "all":
        geo = []
    else:
        geo = parse_countries(text)
        
        if not geo:
            await message.answer(
                format_error_message("Не удалось распознать коды стран. Попробуй еще раз."),
                parse_mode="HTML"
            )
            return
    
    await state.update_data(geo=geo)
    
    text = (
        f"{Emoji.CREATE} <b>Создание кампании</b>\n\n"
        f"<b>Шаг 3/3:</b> URL сайтов\n\n"
        f"Отправь два URL через новую строку:\n"
        f"1. Целевой сайт (target)\n"
        f"2. Фейковый сайт (dummy)\n\n"
        f"<i>Например:\n"
        f"https://myoffer.com\n"
        f"https://mydummy.com</i>"
    )
    
    await message.answer(
        text,
        parse_mode="HTML"
    )
    
    await state.set_state(CreateCampaignStates.black_url)

@router.message(CreateCampaignStates.black_url)
async def process_campaign_urls(message: Message, state: FSMContext, user: User):

    lines = message.text.strip().split('\n')
    
    if len(lines) < 2:
        await message.answer(
            format_error_message("Нужно два URL через новую строку. Попробуй еще раз."),
            parse_mode="HTML"
        )
        return
    
    black_url = lines[0].strip()
    white_url = lines[1].strip()
    
    data = await state.get_data()
    domain = data.get('domain')
    geo = data.get('geo', [])
    
    geo_text = ', '.join(geo).upper() if geo else "Все страны"
    
    text = (
        f"{Emoji.CHECK} <b>Подтверждение создания</b>\n\n"
        f"<b>Домен:</b> <code>{domain}</code>\n"
        f"<b>Страны:</b> {geo_text}\n"
        f"<b>Целевой сайт:</b> <code>{black_url}</code>\n"
        f"<b>Фейковый сайт:</b> <code>{white_url}</code>\n\n"
        f"Создать кампанию?"
    )
    
    await state.update_data(black_url=black_url, white_url=white_url)
    
    await message.answer(
        text,
        reply_markup=get_confirm_buttons("create_campaign", None, "filters:list"),
        parse_mode="HTML"
    )
    
    await state.set_state(CreateCampaignStates.confirm)

@router.callback_query(F.data == "confirm:create_campaign", CreateCampaignStates.confirm)
async def process_create_campaign(callback: CallbackQuery, state: FSMContext, user: User):

    data = await state.get_data()
    
    api = get_filter_api()
    
    try:
        logger.info(f"Creating campaign with: domain={data['domain']}, geo={data.get('geo', [])}, black={data['black_url']}, white={data['white_url']}")
        
        response = await api.set_campaign(
            domain=data['domain'],
            geo=data.get('geo', []),
            black=data['black_url'],
            white=data['white_url'],
            mode=0,
            mblack=0,
            mwhite=0
        )
        
        logger.info(f"API response for create: {response}")
        
        if api.check_response(response):
            campaign_id = response.get('id') or response.get('uid')
            api_url = response.get('api', '')
            
            success_text = (
                f"<blockquote>✅ <b>Кампания создана!</b></blockquote>\n\n"
                f"🆔 <b>ID:</b> <code>{campaign_id}</code>\n"
                f"🌐 <b>Домен:</b> <code>{data['domain']}</code>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"📋 <b>API для PHP:</b>\n<code>{api_url}</code>\n\n"
                f"⚠️ Эта ссылка для интеграции в код, не для браузера!\n\n"
                f"🔗 Открой кампанию в ЛК:\nhttps://www.altercpa.one/filter"
            )
            
            await callback.message.edit_text(
                success_text,
                reply_markup=get_back_button("filters:list"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} created campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("filters:list"),
                parse_mode="HTML"
            )
    
    except Exception as e:
        logger.error(f"Error creating campaign: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка создания: {str(e)}"),
            reply_markup=get_back_button("filters:list"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()
    
    await callback.answer()


@router.callback_query(F.data == "filters:block")
@require_permission(Permissions.BLOCK_IP)
async def start_block(callback: CallbackQuery, state: FSMContext, user: User):
    from ..keyboards.inline import get_block_type_keyboard
    
    text = f"<blockquote>🚫 <b>Блокировка IP/Header</b></blockquote>\n\nВыбери что заблокировать:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_block_type_keyboard(),
        parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "filters:block_ip")
@require_permission(Permissions.BLOCK_IP)
async def start_block_ip_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    from ..keyboards.inline import get_block_type_keyboard
    
    text = f"<blockquote>🚫 <b>Блокировка IP/Header</b></blockquote>\n\nВыбери что заблокировать:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_block_type_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "block:type:ip")
@require_permission(Permissions.BLOCK_IP)
async def block_type_ip(callback: CallbackQuery, state: FSMContext, user: User):
    text = (
        f"<blockquote>🔢 <b>Блокировка IP</b></blockquote>\n\n"
        f"Введи IP адрес для блокировки:\n\n"
        f"<i>Примеры:\n"
        f"• 192.168.1.1\n"
        f"• 2001:db8::1</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("filters:block"),
        parse_mode="HTML"
    )
    
    await state.update_data(block_type='ip')
    await state.set_state(BlockIPStates.ip_value)
    await callback.answer()

@router.callback_query(F.data == "block:type:header")
@require_permission(Permissions.BLOCK_IP)
async def block_type_header(callback: CallbackQuery, state: FSMContext, user: User):
    from ..keyboards.inline import get_block_header_type_keyboard
    
    text = f"<blockquote>📝 <b>Блокировка Header</b></blockquote>\n\nВыбери тип header:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_block_header_type_keyboard(),
        parse_mode="HTML"
    )
    
    await state.update_data(block_type='header')
    await callback.answer()

@router.callback_query(F.data.startswith("block:header_type:"))
@require_permission(Permissions.BLOCK_IP)
async def block_header_type(callback: CallbackQuery, state: FSMContext, user: User):
    header_type = callback.data.split(":")[-1]
    
    await state.update_data(header_type=header_type)
    
    type_names = {
        'ua': 'User-Agent',
        'ref': 'Referer',
        'lang': 'Accept-Language',
        'xff': 'X-Forwarded-For',
        'cookie': 'Cookie',
        'other': 'Другой header'
    }
    
    text = (
        f"<blockquote>📝 <b>Блокировка: {type_names.get(header_type, header_type)}</b></blockquote>\n\n"
        f"Введи значение для блокировки:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("block:type:header"),
        parse_mode="HTML"
    )
    
    await state.set_state(BlockIPStates.header_value)
    await callback.answer()

@router.message(BlockIPStates.ip_value)
async def process_block_ip_value(message: Message, state: FSMContext, user: User):
    ip_text = message.text.strip()
    
    await state.update_data(ip_value=ip_text)
    
    from ..keyboards.inline import get_block_subnet_keyboard
    
    text = (
        f"<blockquote>📏 <b>Размер подсети</b></blockquote>\n\n"
        f"IP: <code>{ip_text}</code>\n\n"
        f"Выбери размер подсети для блокировки:"
    )
    
    await message.answer(
        text,
        reply_markup=get_block_subnet_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("block:subnet:"))
@require_permission(Permissions.BLOCK_IP)
async def block_subnet_select(callback: CallbackQuery, state: FSMContext, user: User):
    size = int(callback.data.split(":")[-1])
    
    await state.update_data(subnet_size=size if size > 0 else None)
    
    text = (
        f"<blockquote>💬 <b>Комментарий</b></blockquote>\n\n"
        f"Введи комментарий (опционально):"
    )
    
    from ..keyboards.inline import get_block_confirm_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_block_confirm_keyboard(),
        parse_mode="HTML"
    )
    
    await state.set_state(BlockIPStates.comment)
    await callback.answer()

@router.message(BlockIPStates.header_value)
async def process_block_header_value(message: Message, state: FSMContext, user: User):
    value = message.text.strip()
    
    await state.update_data(header_value=value)
    
    from ..keyboards.inline import get_block_regex_keyboard
    
    text = (
        f"<blockquote>🔍 <b>Тип поиска</b></blockquote>\n\n"
        f"Значение: <code>{value[:50]}...</code>\n\n"
        f"Как искать это значение?"
    )
    
    await message.answer(
        text,
        reply_markup=get_block_regex_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("block:regex:"))
@require_permission(Permissions.BLOCK_IP)
async def block_regex_select(callback: CallbackQuery, state: FSMContext, user: User):
    regex = int(callback.data.split(":")[-1])
    
    await state.update_data(use_regex=regex)
    
    text = (
        f"<blockquote>💬 <b>Комментарий</b></blockquote>\n\n"
        f"Введи комментарий (опционально):"
    )
    
    from ..keyboards.inline import get_block_confirm_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_block_confirm_keyboard(),
        parse_mode="HTML"
    )
    
    await state.set_state(BlockIPStates.comment)
    await callback.answer()

@router.message(BlockIPStates.comment)
async def process_block_comment(message: Message, state: FSMContext, user: User):
    comment = message.text.strip()
    await state.update_data(comment=comment)
    await do_block(message, state, user)

@router.callback_query(F.data == "block:skip_comment")
@require_permission(Permissions.BLOCK_IP)
async def block_skip_comment(callback: CallbackQuery, state: FSMContext, user: User):
    await state.update_data(comment=f"Blocked by @{user.username or user.telegram_id}")
    await do_block(callback.message, state, user, is_callback=True)
    await callback.answer()

@router.callback_query(F.data == "block:confirm")
@require_permission(Permissions.BLOCK_IP)
async def block_confirm(callback: CallbackQuery, state: FSMContext, user: User):
    await do_block(callback.message, state, user, is_callback=True)
    await callback.answer()

async def do_block(message: Message, state: FSMContext, user: User, is_callback: bool = False):
    data = await state.get_data()
    block_type = data.get('block_type', 'ip')
    
    api = get_filter_api()
    
    try:
        if block_type == 'ip':
            ip_value = data.get('ip_value', '')
            subnet_size = data.get('subnet_size')
            comment = data.get('comment', '')
            
            response = await api.block_ip(
                list_id="1",
                ip=ip_value,
                size=subnet_size,
                comment=comment
            )
            
            blocked_text = f"IP <code>{ip_value}</code>"
            if subnet_size:
                blocked_text += f"/{subnet_size}"
        else:
            header_type = data.get('header_type', 'ua')
            header_value = data.get('header_value', '')
            use_regex = data.get('use_regex', 0)
            comment = data.get('comment', '')
            
            response = await api.block_ip(
                list_id="1",
                value=header_value,
                type=header_type,
                regex=use_regex,
                comment=comment
            )
            
            blocked_text = f"Header <code>{header_value[:30]}...</code>"
        
        if api.check_response(response):
            block_id = response.get('id', 'N/A') if isinstance(response, dict) else 'N/A'
            
            text = format_success_message(
                f"{blocked_text} заблокирован!\n\n"
                f"ID записи: <code>{block_id}</code>"
            )
            
            if is_callback:
                await message.edit_text(text, reply_markup=get_back_button("menu:filters"), parse_mode="HTML")
            else:
                await message.answer(text, reply_markup=get_back_button("menu:filters"), parse_mode="HTML")
            
            logger.info(f"User {user.telegram_id} blocked {block_type}: {data}")
        else:
            error_msg = api.get_error_message(response)
            text = format_error_message(error_msg)
            
            if is_callback:
                await message.edit_text(text, reply_markup=get_back_button("filters:block"), parse_mode="HTML")
            else:
                await message.answer(text, reply_markup=get_back_button("filters:block"), parse_mode="HTML")
    
    except Exception as e:
        logger.error(f"Error blocking: {e}")
        text = format_error_message(f"Ошибка блокировки: {str(e)}")
        
        if is_callback:
            await message.edit_text(text, reply_markup=get_back_button("filters:block"), parse_mode="HTML")
        else:
            await message.answer(text, reply_markup=get_back_button("filters:block"), parse_mode="HTML")
    finally:
        await api.close()
        await state.clear()

@router.callback_query(F.data.startswith("campaign:edit:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def edit_campaign_menu(callback: CallbackQuery, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    text = (
        f"<blockquote>{Emoji.SETTINGS} <b>Редактирование кампании #{campaign_id}</b></blockquote>\n\n"
        f"Выбери категорию настроек:\n\n"
        f"💡 <i>Совет: Используй шаблоны для быстрого создания похожих кампаний</i>"
    )
    
    from ..keyboards.inline import get_campaign_full_edit_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_campaign_full_edit_keyboard(campaign_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:category:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def edit_campaign_category(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    category = parts[3]
    
    from ..keyboards.inline import (
        get_campaign_basic_keyboard, get_campaign_sites_keyboard,
        get_campaign_traffic_keyboard, get_campaign_devices_keyboard,
        get_campaign_lists_keyboard
    )
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if category == "basic":
            text = f"<blockquote>🌐 <b>Основные настройки</b></blockquote>\n\nКампания #{campaign_id}"
            kb = get_campaign_basic_keyboard(campaign_id)
        
        elif category == "sites":
            text = f"<blockquote>🎯 <b>Настройки сайтов</b></blockquote>\n\nКампания #{campaign_id}"
            kb = get_campaign_sites_keyboard(campaign_id)
        
        elif category == "traffic":
            text = f"<blockquote>📱 <b>Настройки трафика</b></blockquote>\n\nКампания #{campaign_id}"
            kb = get_campaign_traffic_keyboard(campaign_id)
        
        elif category == "devices":
            text = f"<blockquote>💻 <b>Устройства</b></blockquote>\n\nКампания #{campaign_id}"
            kb = get_campaign_devices_keyboard(campaign_id)
        
        elif category == "options":
            from ..keyboards.inline import get_campaign_options_keyboard
            options = {}
            if isinstance(response, dict):
                options = {
                    'ignore': response.get('ignore', False),
                    'ipmain': response.get('ipmain', False),
                    'lang': response.get('lang', False),
                    'adid': response.get('adid', False),
                }
            text = f"<blockquote>☑️ <b>Опции</b></blockquote>\n\nКампания #{campaign_id}\nНажми чтобы переключить:"
            kb = get_campaign_options_keyboard(campaign_id, options)
        
        elif category == "lists":
            text = f"<blockquote>📝 <b>Списки и фильтры</b></blockquote>\n\nКампания #{campaign_id}"
            kb = get_campaign_lists_keyboard(campaign_id)
        
        else:
            await callback.answer("Неизвестная категория!", show_alert=True)
            return
        
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error loading category: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:edit_field:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def edit_campaign_field(callback: CallbackQuery, user: User, state: FSMContext):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    field = parts[3]
    
    field_names = {
        'domain': ('📝 Домен', 'Введи новый домен (без http://):'),
        'mode': ('⚙️ Режим работы', ''),
        'geo': ('🌍 Разрешенные страны', 'Введи коды стран через запятую (ru,ua,kz):'),
        'nogeo': ('🚫 Запрещенные страны', 'Введи коды стран через запятую:'),
        'black': ('🎯 Target URL', 'Введи URL целевого сайта:'),
        'white': ('🛡️ Dummy URL', 'Введи URL dummy сайта:'),
        'trash': ('🗑️ Мусорные визиты', 'Введи число мусорных визитов:'),
        'mobile': ('📱 Тип трафика', ''),
        'langs': ('🌍 Разрешенные языки', 'Введи коды языков через запятую (ru,en,de):'),
        'list': ('🔧 Фильтры', 'Введи ID фильтров через запятую:'),
        'uwl': ('✅ URL whitelist', 'Введи слова для белого списка URL (каждое с новой строки):'),
        'ubl': ('❌ URL blacklist', 'Введи слова для черного списка URL (каждое с новой строки):'),
        'wl': ('🔒 IP whitelist', 'Введи IP адреса для белого списка (каждый с новой строки):'),
    }
    
    if field == 'mode':
        from ..keyboards.inline import get_campaign_mode_keyboard
        text = f"<blockquote>{Emoji.SETTINGS} <b>Режим работы</b></blockquote>\n\nВыбери режим:"
        await callback.message.edit_text(
            text,
            reply_markup=get_campaign_mode_keyboard(campaign_id),
            parse_mode="HTML"
        )
    elif field == 'mobile':
        from ..keyboards.inline import get_campaign_mobile_keyboard
        text = f"<blockquote>{Emoji.SETTINGS} <b>Тип трафика</b></blockquote>\n\nВыбери тип:"
        await callback.message.edit_text(
            text,
            reply_markup=get_campaign_mobile_keyboard(campaign_id),
            parse_mode="HTML"
        )
    else:
        await state.update_data(campaign_id=campaign_id, field=field)
        await state.set_state(EditCampaignStates.new_value)
        
        name, hint = field_names.get(field, (field, 'Введи новое значение:'))
        text = f"<blockquote>{Emoji.SETTINGS} <b>{name}</b></blockquote>\n\n{hint}"
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
            parse_mode="HTML"
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:site_mode:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def site_mode_menu(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    field = parts[3]
    
    from ..keyboards.inline import get_site_mode_select_keyboard
    
    name = "Target" if field == "mblack" else "Dummy"
    text = f"<blockquote>⚙️ <b>Режим {name} сайта</b></blockquote>\n\nВыбери способ отображения:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_site_mode_select_keyboard(campaign_id, field),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:set_mblack:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def set_mblack(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    mode = int(parts[3])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, mblack=mode)
        
        if api.check_response(response):
            text = format_success_message(f"Режим target сайта изменен на <b>{mode}</b>")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} set mblack={mode} for campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error setting mblack: {e}")
        await callback.message.edit_text(
            format_error_message(str(e)),
            reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:set_mwhite:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def set_mwhite(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    mode = int(parts[3])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, mwhite=mode)
        
        if api.check_response(response):
            text = format_success_message(f"Режим dummy сайта изменен на <b>{mode}</b>")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} set mwhite={mode} for campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error setting mwhite: {e}")
        await callback.message.edit_text(
            format_error_message(str(e)),
            reply_markup=get_back_button(f"campaign:category:{campaign_id}:sites"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:proto_menu:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def proto_menu(callback: CallbackQuery, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    from ..keyboards.inline import get_proto_keyboard
    
    text = f"<blockquote>🌐 <b>IP версия</b></blockquote>\n\nВыбери какой трафик принимать:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_proto_keyboard(campaign_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:set_proto:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def set_proto(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    proto = int(parts[3])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, proto=proto)
        
        if api.check_response(response):
            proto_names = {0: "Любой", 1: "IPv4 only", 2: "IPv6 only"}
            text = format_success_message(f"IP версия изменена на <b>{proto_names.get(proto, str(proto))}</b>")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:traffic"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} set proto={proto} for campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:traffic"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error setting proto: {e}")
        await callback.message.edit_text(
            format_error_message(str(e)),
            reply_markup=get_back_button(f"campaign:category:{campaign_id}:traffic"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:mobile_menu:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def mobile_menu(callback: CallbackQuery, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    from ..keyboards.inline import get_campaign_mobile_keyboard
    
    text = f"<blockquote>📱 <b>Тип трафика</b></blockquote>\n\nВыбери тип устройств:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_campaign_mobile_keyboard(campaign_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:os_menu:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def os_menu(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        selected = []
        if isinstance(response, dict):
            selected = [int(x) for x in response.get('os', [])]
        
        await state.update_data(campaign_id=campaign_id, selected_os=selected)
        
        from ..keyboards.inline import get_os_multiselect_keyboard
        
        text = f"<blockquote>🖥️ <b>Операционные системы</b></blockquote>\n\nВыбери разрешенные ОС (пусто = все):"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_os_multiselect_keyboard(campaign_id, selected),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error loading OS: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:toggle_os:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def toggle_os(callback: CallbackQuery, user: User, state: FSMContext):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    os_id = int(parts[3])
    
    data = await state.get_data()
    selected = data.get('selected_os', [])
    
    if os_id in selected:
        selected.remove(os_id)
    else:
        selected.append(os_id)
    
    await state.update_data(selected_os=selected)
    
    from ..keyboards.inline import get_os_multiselect_keyboard
    
    text = f"<blockquote>🖥️ <b>Операционные системы</b></blockquote>\n\nВыбрано: {len(selected)}"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_os_multiselect_keyboard(campaign_id, selected),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:save_os:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def save_os(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    data = await state.get_data()
    selected = data.get('selected_os', [])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, os=selected)
        
        if api.check_response(response):
            text = format_success_message(f"ОС обновлены! Выбрано: {len(selected)}")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} updated OS for campaign {campaign_id}: {selected}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error saving OS: {e}")
        await callback.message.edit_text(
            format_error_message(str(e)),
            reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:browser_menu:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def browser_menu(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        selected = []
        if isinstance(response, dict):
            selected = [int(x) for x in response.get('browser', [])]
        
        await state.update_data(campaign_id=campaign_id, selected_browser=selected)
        
        from ..keyboards.inline import get_browser_multiselect_keyboard
        
        text = f"<blockquote>🌐 <b>Браузеры</b></blockquote>\n\nВыбери разрешенные браузеры (пусто = все):"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_browser_multiselect_keyboard(campaign_id, selected),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error loading browsers: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:toggle_browser:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def toggle_browser(callback: CallbackQuery, user: User, state: FSMContext):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    br_id = int(parts[3])
    
    data = await state.get_data()
    selected = data.get('selected_browser', [])
    
    if br_id in selected:
        selected.remove(br_id)
    else:
        selected.append(br_id)
    
    await state.update_data(selected_browser=selected)
    
    from ..keyboards.inline import get_browser_multiselect_keyboard
    
    text = f"<blockquote>🌐 <b>Браузеры</b></blockquote>\n\nВыбрано: {len(selected)}"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_browser_multiselect_keyboard(campaign_id, selected),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:save_browser:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def save_browser(callback: CallbackQuery, user: User, state: FSMContext):
    campaign_id = int(callback.data.split(":")[-1])
    
    data = await state.get_data()
    selected = data.get('selected_browser', [])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, browser=selected)
        
        if api.check_response(response):
            text = format_success_message(f"Браузеры обновлены! Выбрано: {len(selected)}")
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
                parse_mode="HTML"
            )
            logger.info(f"User {user.telegram_id} updated browsers for campaign {campaign_id}: {selected}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error saving browsers: {e}")
        await callback.message.edit_text(
            format_error_message(str(e)),
            reply_markup=get_back_button(f"campaign:category:{campaign_id}:devices"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:toggle_opt:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def toggle_option(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    option = parts[3]
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if not isinstance(response, dict):
            await callback.answer("Ошибка загрузки!", show_alert=True)
            return
        
        current_value = response.get(option, False)
        new_value = 0 if current_value else 1
        
        update_response = await api.set_campaign(uid=campaign_id, **{option: new_value})
        
        if api.check_response(update_response):
            options = {
                'ignore': response.get('ignore', False),
                'ipmain': response.get('ipmain', False),
                'lang': response.get('lang', False),
                'adid': response.get('adid', False),
            }
            options[option] = bool(new_value)
            
            from ..keyboards.inline import get_campaign_options_keyboard
            
            text = f"<blockquote>☑️ <b>Опции</b></blockquote>\n\nКампания #{campaign_id}\nНажми чтобы переключить:"
            
            await callback.message.edit_text(
                text,
                reply_markup=get_campaign_options_keyboard(campaign_id, options),
                parse_mode="HTML"
            )
            
            status = "включен" if new_value else "выключен"
            await callback.answer(f"{option} {status}!")
            logger.info(f"User {user.telegram_id} toggled {option}={new_value} for campaign {campaign_id}")
        else:
            error_msg = api.get_error_message(update_response)
            await callback.answer(f"Ошибка: {error_msg}", show_alert=True)
            
    except Exception as e:
        logger.error(f"Error toggling option: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()

@router.callback_query(F.data.startswith("campaign:set_mode:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def set_campaign_mode(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    mode = int(parts[3])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, mode=mode)
        
        if api.check_response(response):
            mode_names = {
                0: '🟢 Auto',
                1: '⏸️ Пауза',
                2: '🔓 Выкл',
                3: '🎓 Train (dummy)',
                4: '🎓 Train (target)'
            }
            
            text = format_success_message(f"Режим кампании #{campaign_id} изменен на <b>{mode_names.get(mode, str(mode))}</b>")
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} changed campaign {campaign_id} mode to {mode}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error changing campaign mode: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("campaign:set_mobile:"))
@require_permission(Permissions.EDIT_CAMPAIGN)
async def set_campaign_mobile(callback: CallbackQuery, user: User):
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("Некорректные данные!", show_alert=True)
        return
    
    campaign_id = int(parts[2])
    mobile = int(parts[3])
    
    api = get_filter_api()
    
    try:
        response = await api.set_campaign(uid=campaign_id, mobile=mobile)
        
        if api.check_response(response):
            mobile_names = {
                0: '📱 Любой',
                1: '📱 Mobile',
                2: '🖥️ Desktop',
                3: '🍎 iOS only',
                4: '🤖 No iOS'
            }
            
            text = format_success_message(f"Тип трафика #{campaign_id} изменен на <b>{mobile_names.get(mobile, str(mobile))}</b>")
            
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {user.telegram_id} changed campaign {campaign_id} mobile to {mobile}")
        else:
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error changing campaign mobile: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.message(EditCampaignStates.new_value)
async def process_campaign_edit_value(message: Message, state: FSMContext):
    data = await state.get_data()
    campaign_id = data.get('campaign_id')
    field = data.get('field')
    new_value = message.text.strip()
    
    api = get_filter_api()
    
    try:
        kwargs = {field: new_value}
        if campaign_id:
            kwargs['uid'] = campaign_id
        
        response = await api.set_campaign(**kwargs)
        
        if api.check_response(response):
            text = format_success_message(f"Параметр <b>{field}</b> успешно обновлен!")
            
            await message.answer(
                text,
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
            
            logger.info(f"User {message.from_user.id} updated campaign {campaign_id} field {field}")
        else:
            error_msg = api.get_error_message(response)
            await message.answer(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error updating campaign field: {e}")
        await message.answer(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button(f"campaign:edit:{campaign_id}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()

@router.callback_query(F.data.startswith("campaign:stats:"))
@require_permission(Permissions.VIEW_STATS)
async def campaign_stats(callback: CallbackQuery, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    api = get_filter_api()
    
    try:
        response = await api.get_campaign(uid=campaign_id)
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
                parse_mode="HTML"
            )
            await callback.answer()
            await api.close()
            return
        
        if isinstance(response, dict):
            stats = response.get('stats', {})
            click = stats.get('click', 0)
            leads = stats.get('leads', 0)
            cash = stats.get('cash', 0)
            
            text = (
                f"<blockquote>{Emoji.STATS} <b>Статистика кампании #{campaign_id}</b></blockquote>\n\n"
                f"<b>Кликов:</b> {click}\n"
                f"<b>Лидов:</b> {leads}\n"
                f"<b>Доход:</b> ${cash:.2f}\n"
            )
        else:
            text = f"<blockquote>{Emoji.STATS} <b>Статистика</b></blockquote>\n\nДанные недоступны"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
            parse_mode="HTML"
        )
        
        logger.info(f"User viewed stats for campaign {campaign_id}")
        
    except Exception as e:
        logger.error(f"Error fetching campaign stats: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button(f"campaign:view:{campaign_id}"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "filters:check_visit")
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def check_visit_start(callback: CallbackQuery, user: User):
    api = get_filter_api()
    
    try:
        response = await api.list_campaigns()
        campaigns = api.parse_campaigns_list(response)
        
        if not campaigns:
            text = f"<blockquote>{Emoji.CHECK} <b>Проверка визита</b></blockquote>\n\nСначала создай кампанию!"
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
        else:
            from ..keyboards.inline import get_check_visit_campaigns_keyboard
            text = (
                f"<blockquote>{Emoji.CHECK} <b>Проверка визита</b></blockquote>\n\n"
                f"Выбери кампанию для проверки:"
            )
            await callback.message.edit_text(
                text,
                reply_markup=get_check_visit_campaigns_keyboard(campaigns),
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error loading campaigns for check: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button("menu:filters"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data.startswith("check_visit:select:"))
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def check_visit_select_campaign(callback: CallbackQuery, state: FSMContext, user: User):
    campaign_id = int(callback.data.split(":")[-1])
    
    await state.update_data(campaign_id=campaign_id)
    
    from ..utils.states import CheckVisitStates
    await state.set_state(CheckVisitStates.server_data)
    
    text = (
        f"<blockquote>{Emoji.CHECK} <b>Проверка визита</b></blockquote>\n\n"
        f"Кампания: <code>#{campaign_id}</code>\n\n"
        f"Введи данные для проверки в формате:\n"
        f"<code>IP</code> или <code>IP|User-Agent</code>\n\n"
        f"<i>Примеры:</i>\n"
        f"<code>8.8.8.8</code>\n"
        f"<code>8.8.8.8|Mozilla/5.0 (Windows NT 10.0; Win64; x64)</code>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("filters:check_visit"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CheckVisitStates.server_data)
async def process_check_visit_data(message: Message, state: FSMContext):
    from ..utils.states import CheckVisitStates
    
    data = await state.get_data()
    campaign_id = data.get('campaign_id')
    
    input_text = message.text.strip()
    
    if '|' in input_text:
        parts = input_text.split('|', 1)
        ip = parts[0].strip()
        user_agent = parts[1].strip()
    else:
        ip = input_text
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    
    api = get_filter_api()
    
    try:
        campaign_response = await api.get_campaign(uid=campaign_id)
        
        if not api.check_response(campaign_response) or not isinstance(campaign_response, dict):
            await message.answer(
                format_error_message("Кампания не найдена"),
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
            await state.clear()
            return
        
        api_url = campaign_response.get('api', '')
        
        if not api_url:
            await message.answer(
                format_error_message("API URL кампании не найден"),
                reply_markup=get_back_button("menu:filters"),
                parse_mode="HTML"
            )
            await state.clear()
            return
        
        server_data = {
            'REMOTE_ADDR': ip,
            'HTTP_USER_AGENT': user_agent,
            'HTTP_ACCEPT': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'HTTP_ACCEPT_LANGUAGE': 'en-US,en;q=0.5',
            'HTTP_ACCEPT_ENCODING': 'gzip, deflate',
            'HTTP_CONNECTION': 'keep-alive',
            'REQUEST_METHOD': 'GET',
            'REQUEST_URI': '/',
        }
        
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.post(api_url, data=server_data) as response:
                result = await response.json()
        
        status = result.get('status', 'unknown')
        action = result.get('action', 'unknown')
        url = result.get('url', '-')
        target = result.get('target', '-')
        dummy = result.get('dummy', '-')
        
        if status == 'ok':
            if action == 'allow':
                action_text = "✅ <b>ALLOW</b> — пропустить на target"
                action_emoji = "🟢"
            else:
                action_text = "🚫 <b>DENY</b> — показать dummy"
                action_emoji = "🔴"
            
            text = (
                f"<blockquote>{Emoji.CHECK} <b>Результат проверки</b></blockquote>\n\n"
                f"📍 <b>IP:</b> <code>{ip}</code>\n"
                f"🌐 <b>User-Agent:</b>\n<code>{user_agent[:50]}...</code>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"{action_emoji} <b>Результат:</b> {action_text}\n\n"
                f"🔗 <b>URL:</b> {url}\n"
                f"🎯 <b>Target:</b> {target}\n"
                f"🛡️ <b>Dummy:</b> {dummy}"
            )
        else:
            error = result.get('error', 'unknown')
            text = (
                f"<blockquote>{Emoji.ERROR} <b>Ошибка проверки</b></blockquote>\n\n"
                f"<b>Код:</b> {error}"
            )
        
        await message.answer(
            text,
            reply_markup=get_back_button("filters:check_visit"),
            parse_mode="HTML"
        )
        
        logger.info(f"User {message.from_user.id} checked visit: IP={ip}, result={action}")
        
    except Exception as e:
        logger.error(f"Error checking visit: {e}")
        await message.answer(
            format_error_message(f"Ошибка проверки: {str(e)}"),
            reply_markup=get_back_button("menu:filters"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
        await state.clear()
