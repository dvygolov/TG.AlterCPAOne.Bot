# by ment0r_tg

from typing import Dict, Any, List, Optional
from datetime import datetime

from ..config import Emoji, Roles
from ..database.models import User
from ..middlewares.role import get_role_emoji, get_role_name
from .helpers import format_currency, escape_html, format_percentage, format_number, format_timestamp, truncate_text, create_progress_bar
from .visualizations import format_metric_with_indicator

def format_user_profile(user: User) -> str:

    role_emoji = get_role_emoji(user.role)
    role_name = get_role_name(user.role)
    
    lines = []
    lines.append(f"{role_emoji} <b>Твой профиль</b>")
    lines.append("")
    lines.append(f"<b>ID:</b> <code>{user.telegram_id}</code>")
    
    if escape_html(user.username or ""):
        lines.append(f"<b>Username:</b> @{escape_html(user.username or "")}")
    
    if escape_html(user.first_name or ""):
        name = escape_html(user.first_name or "")
        if escape_html(user.last_name or ""):
            name += f" {escape_html(user.last_name or "")}"
        lines.append(f"<b>Имя:</b> {name}")
    
    lines.append(f"<b>Роль:</b> {role_name}")
    lines.append(f"<b>Статус:</b> {'Активен' if user.is_active else 'Деактивирован'}")
    
    permissions = user.get_permissions()
    if permissions:
        lines.append("")
        lines.append("<b>Твои права:</b>")
        
        perm_groups = {
            "Команда": ["manage_team", "view_team"],
            "Фильтры": ["create_campaign", "edit_campaign", "delete_campaign", "view_campaigns", "download_filter", "block_ip", "check_visit"],
            "Трекер": ["send_postback", "import_spend", "view_leads"],
            "Статистика": ["view_stats", "export_data"]
        }
        
        for group_name, group_perms in perm_groups.items():
            has_perms = [p for p in group_perms if p in permissions]
            if has_perms:
                lines.append(f"  • {group_name}: {len(has_perms)}/{len(group_perms)}")
    
    if user.created_at:
        lines.append("")
        lines.append(f"<b>В команде с:</b> {user.created_at.strftime('%Y-%m-%d')}")
    
    return "\n".join(lines)

def format_campaign_short(campaign: Dict[str, Any]) -> str:

    domain = campaign.get('domain', 'N/A')
    mode = campaign.get('mode', 0)
    
    mode_emoji = {
        0: "🟢",
        1: "⏸️",
        2: "🔴",
        3: "🔧",
        4: "🔧"
    }.get(mode, "⚪")
    
    stats = campaign.get('stats', {})
    clicks = stats.get('click', 0)
    leads = stats.get('leads', 0)
    cash = stats.get('cash', 0)
    
    return f"{mode_emoji} <b>{domain}</b>\n" \
           f"Кликов: {clicks} | Лидов: {leads} | {format_currency(cash)}"

def format_lead_short(lead: Dict[str, Any]) -> str:

    status = lead.get('status', 'unknown')
    status_emoji = {
        'new': '🔵',
        'hold': '🟡',
        'approve': '🟢',
        'cancel': '🔴',
        'trash': '⚫'
    }.get(status, '⚪')
    
    lead_id = lead.get('id', 0)
    price = lead.get('price', 0)
    currency = lead.get('currency', 'USD')
    geo = lead.get('geo', 'N/A').upper()
    
    return f"{status_emoji} <b>#{lead_id}</b> | {format_currency(price, currency)} | {geo}"

def format_campaign_detailed(campaign: Dict[str, Any]) -> str:
    if not isinstance(campaign, dict):
        return format_error_message("Неверный формат данных кампании")
    
    if campaign.get('status') == 'error':
        return format_error_message(campaign.get('error', 'Неизвестная ошибка'))
    
    lines = []
    
    domain = escape_html(campaign.get('domain', 'N/A'))
    lines.append(f"<blockquote>{Emoji.FILTER} <b>Кампания: {domain}</b></blockquote>")
    lines.append("")
    
    lines.append(f"<b>ID:</b> <code>{campaign.get('id', 'N/A')}</code>")
    
    mode = campaign.get('mode', 0)
    mode_text = {
        0: "🟢 Auto (фильтр вкл)",
        1: "⏸️ Пауза (dummy)",
        2: "🔴 Выкл (target)",
        3: "🎓 Train (dummy)",
        4: "🎓 Train (target)"
    }.get(mode, f"Режим {mode}")
    lines.append(f"<b>Режим:</b> {mode_text}")
    
    geo = campaign.get('geo', [])
    nogeo = campaign.get('nogeo', [])
    if geo:
        lines.append(f"<b>🌍 GEO:</b> {', '.join(geo).upper()}")
    if nogeo:
        lines.append(f"<b>🚫 Запрещено:</b> {', '.join(nogeo).upper()}")
    
    lines.append("")
    
    lines.append("<b>🎯 Target сайт:</b>")
    black = campaign.get('black', '')
    mblack = campaign.get('mblack', 0)
    mblack_text = _get_site_mode_text(mblack)
    lines.append(f"   URL: <code>{escape_html(truncate_text(str(black), 40))}</code>")
    lines.append(f"   Режим: {mblack_text}")
    
    lines.append("<b>🛡️ Dummy сайт:</b>")
    white = campaign.get('white', '')
    mwhite = campaign.get('mwhite', 0)
    mwhite_text = _get_site_mode_text(mwhite)
    lines.append(f"   URL: <code>{escape_html(truncate_text(str(white), 40))}</code>")
    lines.append(f"   Режим: {mwhite_text}")
    
    lines.append("")
    
    lines.append("<b>📱 Настройки трафика:</b>")
    
    trash = campaign.get('trash', 0)
    lines.append(f"   Мусорные визиты: {trash}")
    
    proto = campaign.get('proto', 0)
    proto_text = {0: "Любой", 1: "IPv4", 2: "IPv6"}.get(proto, str(proto))
    lines.append(f"   IP версия: {proto_text}")
    
    mobile = campaign.get('mobile', 0)
    mobile_text = {
        0: "Любой", 1: "Mobile", 2: "Desktop", 
        3: "iOS only", 4: "No iOS"
    }.get(mobile, str(mobile))
    lines.append(f"   Тип: {mobile_text}")
    
    os_list = campaign.get('os', [])
    browser_list = campaign.get('browser', [])
    if os_list or browser_list:
        lines.append("")
        lines.append("<b>💻 Устройства:</b>")
        if os_list:
            os_names = _get_os_names(os_list)
            lines.append(f"   ОС: {', '.join(os_names)}")
        if browser_list:
            br_names = _get_browser_names(browser_list)
            lines.append(f"   Браузеры: {', '.join(br_names)}")
    
    lines.append("")
    lines.append("<b>☑️ Опции:</b>")
    ignore = campaign.get('ignore', False)
    ipmain = campaign.get('ipmain', False)
    lang = campaign.get('lang', False)
    adid = campaign.get('adid', False)
    lines.append(f"   {'✅' if ignore else '☐'} Игнор домена | {'✅' if ipmain else '☐'} Главный IP")
    lines.append(f"   {'✅' if lang else '☐'} Язык | {'✅' if adid else '☐'} Ad click ID")
    
    langs = campaign.get('langs', [])
    uwl = campaign.get('uwl', [])
    ubl = campaign.get('ubl', [])
    wl = campaign.get('wl', [])
    if langs or uwl or ubl or wl:
        lines.append("")
        lines.append("<b>📝 Списки:</b>")
        if langs:
            lines.append(f"   Языки: {', '.join(langs).upper()}")
        if uwl:
            lines.append(f"   URL whitelist: {len(uwl)} слов")
        if ubl:
            lines.append(f"   URL blacklist: {len(ubl)} слов")
        if wl:
            lines.append(f"   IP whitelist: {len(wl)} адресов")
    
    stats = campaign.get('stats', {})
    if stats and isinstance(stats, dict):
        lines.append("")
        lines.append("<b>📊 Статистика:</b>")
        
        click = stats.get('click', 0)
        black_visits = stats.get('black', 0)
        white_visits = stats.get('white', 0)
        
        if click > 0:
            target_percent = (black_visits / click) * 100
            blocked_percent = (white_visits / click) * 100
            target_bar = create_progress_bar(black_visits, click, 15)
            blocked_bar = create_progress_bar(white_visits, click, 15)
            lines.append(f"   Кликов: {format_number(click, 0)}")
            lines.append(f"   ├ Target: {target_bar} {target_percent:.1f}% ({black_visits})")
            lines.append(f"   └ Blocked: {blocked_bar} {blocked_percent:.1f}% ({white_visits})")
        else:
            lines.append(f"   Кликов: {format_number(click, 0)}")
        
        leads = stats.get('leads', 0)
        approve = stats.get('approve', 0)
        cancel = stats.get('cancel', 0)
        
        if leads > 0:
            approve_percent = (approve / leads) * 100
            cancel_percent = (cancel / leads) * 100
            approve_bar = create_progress_bar(approve, leads, 15)
            cancel_bar = create_progress_bar(cancel, leads, 15)
            lines.append(f"   Лидов: {format_number(leads, 0)}")
            lines.append(f"   ├ ✅ Approve: {approve_bar} {approve_percent:.1f}% ({approve})")
            lines.append(f"   └ ❌ Cancel: {cancel_bar} {cancel_percent:.1f}% ({cancel})")
        else:
            lines.append(f"   Лидов: {format_number(leads, 0)}")
        
        cash = stats.get('cash', 0)
        cr = stats.get('cr', 0)
        epc = stats.get('epc', 0)
        appr = stats.get('appr', 0)
        
        cr_indicator = format_metric_with_indicator(cr, 5.0, True)
        roi = (cash - stats.get('spend', 0)) / stats.get('spend', 1) * 100 if stats.get('spend', 0) > 0 else 0
        roi_indicator = format_metric_with_indicator(roi, 0, True)
        
        lines.append(f"   💰 Доход: {format_currency(cash)}")
        lines.append(f"   📈 CR: {cr_indicator}")
        lines.append(f"   💵 EPC: ${epc:.2f}")
        lines.append(f"   📊 ROI: {roi_indicator}")
        lines.append(f"   ✅ Appr: {appr:.1f}%")
    
    api = campaign.get('api')
    if api:
        lines.append("")
        lines.append(f"<b>🔗 API:</b>")
        lines.append(f"<code>{escape_html(truncate_text(str(api), 55))}</code>")
    
    return "\n".join(lines)

def _get_site_mode_text(mode: int) -> str:
    modes = {
        0: "Redirect 302",
        1: "Open file",
        2: "iframe",
        3: "Content (no changes)",
        4: "WordPress embed",
        5: "Redirect 301",
        6: "Meta redirect",
        7: "curl content",
        8: "Blank page",
        9: "JS redirect"
    }
    return modes.get(mode, f"Mode {mode}")

def _get_os_names(os_ids: List) -> List[str]:
    os_map = {
        1: "Windows", 2: "MacOS", 3: "Linux", 4: "iOS",
        5: "Android", 6: "Win Mobile", 7: "Symbian", 8: "BlackBerry"
    }
    return [os_map.get(int(oid), f"OS{oid}") for oid in os_ids]

def _get_browser_names(br_ids: List) -> List[str]:
    br_map = {
        1: "Chrome", 2: "Firefox", 3: "MSIE", 4: "Safari",
        5: "Opera", 6: "Edge", 7: "Facebook", 8: "Instagram",
        9: "TikTok", 10: "WebView"
    }
    return [br_map.get(int(bid), f"Br{bid}") for bid in br_ids]

def format_lead_detailed(lead: Dict[str, Any]) -> str:

    status = lead.get('status', 'unknown')
    status_emoji = {
        'new': '🔵',
        'hold': '🟡',
        'approve': '🟢',
        'cancel': '🔴',
        'trash': '⚫'
    }.get(status, '⚪')
    
    status_text = {
        'new': 'Новый',
        'hold': 'На удержании',
        'approve': 'Одобрен',
        'cancel': 'Отклонен',
        'trash': 'Мусор'
    }.get(status, status.capitalize())
    
    lines = []
    lines.append(f"{status_emoji} <b>Лид #{lead.get('id')}</b>")
    lines.append("")
    lines.append(f"<b>Статус:</b> {status_text}")
    
    timestamp = lead.get('time')
    if timestamp:
        lines.append(f"<b>Время:</b> {format_timestamp(timestamp)}")
    
    click = lead.get('click')
    if click:
        lines.append(f"<b>Клик:</b> <code>{click}</code>")
    
    flow = lead.get('flow')
    if flow:
        lines.append(f"<b>Флоу:</b> <code>{flow}</code>")
    
    way = lead.get('way')
    if way:
        lines.append(f"<b>Путь:</b> {way}")
    
    goal = lead.get('goal')
    if goal:
        lines.append(f"<b>Цель:</b> {goal}")
    
    price = lead.get('price')
    if price:
        currency = lead.get('currency', 'USD')
        lines.append(f"{Emoji.MONEY} <b>Цена:</b> {format_currency(price, currency)}")
    
    geo = lead.get('geo')
    if geo:
        lines.append(f"🌍 <b>Страна:</b> {geo.upper()}")
    
    ip = lead.get('ip')
    if ip:
        lines.append(f"<b>IP:</b> <code>{ip}</code>")
    
    has_contacts = False
    if lead.get('name') or lead.get('phone') or lead.get('email'):
        lines.append("")
        lines.append("<b>Контакты:</b>")
        has_contacts = True
    
    if lead.get('name'):
        lines.append(f"   👤 {lead.get('name', '')}")
    if lead.get('phone'):
        lines.append(f"   📱 {lead.get('phone', '')}")
    if lead.get('email'):
        lines.append(f"   📧 {lead.get('email', '')}")
    
    comment = lead.get('comment')
    if comment:
        lines.append("")
        lines.append(f"💬 <b>Комментарий:</b> {comment}")
    
    utm_list = []
    if lead.get('utm_source'):
        utm_list.append(f"source={lead.get('utm_source', '')}")
    if lead.get('utm_campaign'):
        utm_list.append(f"campaign={lead.get('utm_campaign', '')}")
    if lead.get('utm_content'):
        utm_list.append(f"content={lead.get('utm_content', '')}")
    if lead.get('utm_term'):
        utm_list.append(f"term={lead.get('utm_term', '')}")
    if lead.get('utm_medium'):
        utm_list.append(f"medium={lead.get('utm_medium', '')}")
    
    if utm_list:
        lines.append("")
        lines.append(f"🏷 <b>UTM:</b> {', '.join(utm_list)}")
    
    if lead.get('subid'):
        lines.append(f"<b>SubID:</b> <code>{lead.get('subid', '')}</code>")
    if lead.get('customer'):
        lines.append(f"<b>Customer:</b> {lead.get('customer', '')}")
    
    return "\n".join(lines)

def format_stats_summary(total: Dict[str, Any]) -> str:

    if not total:
        return "Нет данных для отображения"
    
    lines = []
    lines.append(f"{Emoji.CHART} <b>Общая статистика</b>")
    lines.append("")
    
    click = total.get('click', 0)
    unique = total.get('unique', 0)
    lines.append(f"🖱 <b>Клики:</b> {format_number(click, 0)}")
    lines.append(f"   Уникальных: {format_number(unique, 0)}")
    
    lines.append("")
    lines.append(f"📊 <b>Лиды:</b>")
    lines.append(f"   Всего: {format_number(total.get('total', 0), 0)}")
    lines.append(f"   Валидных: {format_number(total.get('cv', 0), 0)}")
    lines.append(f"   🔵 Новых: {format_number(total.get('cn', 0), 0)}")
    lines.append(f"   🟡 На холде: {format_number(total.get('ch', 0), 0)}")
    lines.append(f"   🟢 Одобрено: {format_number(total.get('ca', 0), 0)}")
    lines.append(f"   🔴 Отклонено: {format_number(total.get('cc', 0), 0)}")
    
    lines.append("")
    lines.append(f"{Emoji.MONEY} <b>Заработок:</b>")
    lines.append(f"   Всего: {format_currency(total.get('mt', 0))}")
    lines.append(f"   С холда: {format_currency(total.get('mh', 0))}")
    lines.append(f"   С одобренных: {format_currency(total.get('ma', 0))}")
    
    spend = total.get('spend', 0)
    if spend > 0:
        lines.append("")
        lines.append(f"💸 <b>Расходы:</b>")
        lines.append(f"   Всего: {format_currency(spend)}")
        lines.append(f"   CPC: {format_currency(total.get('cpc', 0))}")
        lines.append(f"   CPA: {format_currency(total.get('cpa', 0))}")
        
        profit = total.get('profit', 0)
        roi = total.get('roi', 0)
        profit_emoji = "🟢" if profit > 0 else "🔴"
        lines.append("")
        lines.append(f"{profit_emoji} <b>Профит:</b> {format_currency(profit)}")
        lines.append(f"<b>ROI:</b> {format_percentage(roi)}")
    
    lines.append("")
    lines.append(f"📈 <b>Метрики:</b>")
    lines.append(f"   CR: {format_percentage(total.get('cr', 0))}")
    lines.append(f"   EPC: {format_currency(total.get('epc', 0))}")
    lines.append(f"   Апрув: {format_percentage(total.get('appr', 0))}")
    
    return "\n".join(lines)

def format_user_info(user: User, added_by_username: Optional[str] = None) -> str:

    role_emoji = get_role_emoji(user.role)
    role_name = get_role_name(user.role)
    
    lines = []
    lines.append(f"{role_emoji} <b>Пользователь</b>")
    lines.append("")
    lines.append(f"<b>ID:</b> <code>{user.telegram_id}</code>")
    
    if escape_html(user.username or ""):
        lines.append(f"<b>Username:</b> @{escape_html(user.username or "")}")
    
    if escape_html(user.first_name or ""):
        name = escape_html(user.first_name or "")
        if escape_html(user.last_name or ""):
            name += f" {escape_html(user.last_name or "")}"
        lines.append(f"<b>Имя:</b> {name}")
    
    lines.append(f"<b>Роль:</b> {role_name}")
    lines.append(f"<b>Статус:</b> {'🟢 Активен' if user.is_active else '🔴 Деактивирован'}")
    
    if added_by_username:
        lines.append(f"<b>Добавил:</b> @{added_by_username}")
    
    if user.created_at:
        lines.append(f"<b>Дата добавления:</b> {user.created_at.strftime('%Y-%m-%d %H:%M')}")
    
    permissions = user.get_permissions()
    lines.append(f"<b>Прав доступа:</b> {len(permissions)}")
    
    return "\n".join(lines)

def format_error_message(error: str) -> str:

    return f"{Emoji.ERROR} <b>Ошибка!</b>\n\n{error}"

def format_success_message(message: str) -> str:

    return f"{Emoji.SUCCESS} <b>Успешно!</b>\n\n{message}"

def format_warning_message(message: str) -> str:

    return f"{Emoji.WARNING} <b>Внимание!</b>\n\n{message}"

def format_team_list(users: List[User], page: int = 1, per_page: int = 10) -> str:

    if not users:
        return f"{Emoji.TEAM} <b>Команда</b>\n\nПока никого нет в команде."
    
    total = len(users)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_users = users[start_idx:end_idx]
    
    lines = []
    lines.append(f"{Emoji.TEAM} <b>Команда</b> (всего: {total})")
    lines.append("")
    
    for user in page_users:
        role_emoji = get_role_emoji(user.role)
        role_name = get_role_name(user.role)
        username = escape_html(user.username or "") or f"User{user.telegram_id}"
        status = "🟢" if user.is_active else "🔴"
        
        lines.append(f"{role_emoji} <b>@{username}</b>")
        lines.append(f"   {status} {role_name}")
        lines.append("")
    
    total_pages = (total + per_page - 1) // per_page
    if total_pages > 1:
        lines.append(f"Страница {page}/{total_pages}")
    
    return "\n".join(lines)

def format_leads_list(leads: List[Dict[str, Any]], page: int = 1, per_page: int = 10) -> str:

    if not leads:
        return f"{Emoji.TRACKER} <b>Лиды</b>\n\nЛидов не найдено."
    
    total = len(leads)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_leads = leads[start_idx:end_idx]
    
    lines = []
    lines.append(f"{Emoji.TRACKER} <b>Лиды</b> (всего: {total})")
    lines.append("")
    
    for lead in page_leads:
        status = lead.get('status', 'unknown')
        status_emoji = {
            'new': '🔵',
            'hold': '🟡',
            'approve': '🟢',
            'cancel': '🔴',
            'trash': '⚫'
        }.get(status, '⚪')
        
        lead_id = lead.get('id', 0)
        price = lead.get('price', 0)
        currency = lead.get('currency', 'USD')
        geo = lead.get('geo', '').upper()
        flow = lead.get('flow', 'N/A')
        
        lines.append(f"{status_emoji} <b>#{lead_id}</b> | {flow}")
        lines.append(f"   {format_currency(price, currency)} | {geo}")
        lines.append("")
    
    total_pages = (total + per_page - 1) // per_page
    if total_pages > 1:
        lines.append(f"Страница {page}/{total_pages}")
    
    return "\n".join(lines)

def format_stats_list(
    stats: Dict[str, Any],
    total: Dict[str, Any],
    page: int = 1,
    per_page: int = 5
) -> str:

    if not stats:
        return format_stats_summary(total)
    
    items = list(stats.values())
    total_items = len(items)
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_items = items[start_idx:end_idx]
    
    lines = []
    
    lines.append(format_stats_summary(total))
    lines.append("")
    lines.append("─" * 30)
    lines.append("")
    lines.append("<b>Детализация:</b>")
    lines.append("")
    
    for i, item_data in enumerate(page_items, start=start_idx + 1):
        name = item_data.get('name', 'N/A')
        click = item_data.get('click', 0)
        unique = item_data.get('unique', 0)
        ca = item_data.get('ca', 0)
        ma = item_data.get('ma', 0.0)
        cr = item_data.get('cr', 0.0)
        epc = item_data.get('epc', 0.0)
        
        lines.append(f"<b>{i}. {name}</b>")
        lines.append(f"   Кликов: {format_number(click, 0)} (уник: {format_number(unique, 0)})")
        lines.append(f"   Одобрено: {ca} | {format_currency(ma)}")
        lines.append(f"   CR: {format_percentage(cr)} | EPC: {format_currency(epc)}")
        lines.append("")
    
    total_pages = (total_items + per_page - 1) // per_page
    if total_pages > 1:
        lines.append(f"Страница {page}/{total_pages} (всего элементов: {total_items})")
    
    return "\n".join(lines)
