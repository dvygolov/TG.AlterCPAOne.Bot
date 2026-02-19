# by ment0r_tg

from typing import List, Optional, Dict, Any
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..config import Emoji, Roles, Permissions
from ..database.models import User


def get_main_menu(user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    if user.has_permission(Permissions.VIEW_CAMPAIGNS):
        builder.button(text="🔍 Фильтры", callback_data="menu:filters")
    
    if user.has_permission(Permissions.VIEW_LEADS):
        builder.button(text="📊 Трекер", callback_data="menu:tracker")
    
    if user.has_permission(Permissions.VIEW_STATS):
        builder.button(text="📈 Статистика", callback_data="menu:stats")
    
    if user.has_permission(Permissions.VIEW_TEAM) or user.role == Roles.OWNER:
        builder.button(text="👥 Команда", callback_data="menu:team")
    
    builder.button(text="🔔 Уведомления", callback_data="alerts:settings")
    builder.button(text="🤖 Автоматизация", callback_data="automation:list")
    builder.button(text="👤 Профиль", callback_data="menu:profile")
    builder.button(text="❓ Помощь", callback_data="menu:help")
    
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_filter_menu(user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📋 Мои кампании", callback_data="filters:list")
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        builder.button(text="➕ Создать", callback_data="filters:create")
    
    if user.has_permission(Permissions.BLOCK_IP):
        builder.button(text="🚫 Блокировка", callback_data="filters:block")
    
    if user.has_permission(Permissions.CHECK_VISIT):
        builder.button(text="🔎 Проверка", callback_data="filters:check_visit")
    
    builder.button(text="🏠 Меню", callback_data="menu:main")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_tracker_menu(user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📋 Все лиды", callback_data="tracker:leads")
    builder.button(text="🔍 По статусу", callback_data="tracker:leads_filter")
    
    if user.has_permission(Permissions.SEND_POSTBACK):
        builder.button(text="📤 Postback", callback_data="tracker:postback")
    
    if user.has_permission(Permissions.IMPORT_SPEND):
        builder.button(text="💰 Расходы", callback_data="tracker:import_spend")
    
    builder.button(text="🏠 Меню", callback_data="menu:main")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_stats_menu(user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📅 Сегодня", callback_data="stats:period:today")
    builder.button(text="📅 Вчера", callback_data="stats:period:yesterday")
    builder.button(text="📅 7 дней", callback_data="stats:period:week")
    builder.button(text="📅 30 дней", callback_data="stats:period:month")
    builder.button(text="📅 Этот месяц", callback_data="stats:period:this_month")
    builder.button(text="⚙️ Свой период", callback_data="stats:period:custom")
    builder.button(text="🏠 Меню", callback_data="menu:main")
    
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_team_menu(user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="👥 Участники", callback_data="team:list")
    
    if user.has_permission(Permissions.MANAGE_TEAM) or user.role == Roles.OWNER:
        builder.button(text="➕ Добавить", callback_data="team:add")
        builder.button(text="⚙️ Роли", callback_data="team:roles")
    
    builder.button(text="🏠 Меню", callback_data="menu:main")
    
    builder.adjust(2, 1, 1)
    return builder.as_markup()


def get_campaign_actions(campaign_id: int, user: User) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    if user.has_permission(Permissions.EDIT_CAMPAIGN):
        builder.button(
            text=f"{Emoji.EDIT} Редактировать",
            callback_data=f"campaign:edit:{campaign_id}"
        )
    
    if user.has_permission(Permissions.DOWNLOAD_FILTER):
        builder.button(
            text=f"{Emoji.DOWNLOAD} Скачать фильтр",
            callback_data=f"campaign:download:{campaign_id}"
        )
    
    builder.button(
        text=f"{Emoji.CHART} Статистика",
        callback_data=f"campaign:stats:{campaign_id}"
    )
    
    builder.button(
        text=f"💬 Комментарии",
        callback_data=f"comment:list:campaign:{campaign_id}"
    )
    
    builder.button(
        text=f"👤 Ответственные",
        callback_data=f"assign:view:{campaign_id}"
    )
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        builder.button(
            text=f"📋 Сохранить как шаблон",
            callback_data=f"template:save_from_campaign:{campaign_id}"
        )
    
    if user.has_permission(Permissions.DELETE_CAMPAIGN):
        builder.button(
            text=f"{Emoji.DELETE} Удалить",
            callback_data=f"campaign:delete:{campaign_id}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} К списку",
        callback_data="filters:list"
    )
    
    builder.adjust(2, 2, 2, 1, 1)
    
    return builder.as_markup()

def get_campaign_edit_keyboard(campaign_id: int) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    options = [
        ("🌐 Домен", "domain"),
        ("⚙️ Режим", "mode"),
        ("🌍 GEO", "geo"),
        ("🎯 Target URL", "black"),
        ("🛡️ Dummy URL", "white"),
        ("📱 Трафик", "mobile"),
    ]
    
    for text, field in options:
        builder.button(
            text=text,
            callback_data=f"campaign:edit_field:{campaign_id}:{field}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data=f"campaign:view:{campaign_id}"
    )
    
    builder.adjust(2, 2, 2, 1)
    
    return builder.as_markup()

def get_campaign_mode_keyboard(campaign_id: int) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    modes = [
        ("🟢 Auto", 0),
        ("⏸️ Пауза", 1),
        ("🔓 Выкл", 2),
        ("🎓 Train (dummy)", 3),
        ("🎓 Train (target)", 4),
    ]
    
    for text, mode in modes:
        builder.button(
            text=text,
            callback_data=f"campaign:set_mode:{campaign_id}:{mode}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data=f"campaign:edit:{campaign_id}"
    )
    
    builder.adjust(2, 2, 1, 1)
    
    return builder.as_markup()

def get_campaign_mobile_keyboard(campaign_id: int) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    types = [
        ("📱 Любой", 0),
        ("📱 Mobile", 1),
        ("🖥️ Desktop", 2),
        ("🍎 iOS only", 3),
        ("🤖 No iOS", 4),
    ]
    
    for text, mobile in types:
        builder.button(
            text=text,
            callback_data=f"campaign:set_mobile:{campaign_id}:{mobile}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data=f"campaign:edit:{campaign_id}"
    )
    
    builder.adjust(2, 2, 1, 1)
    
    return builder.as_markup()


def get_campaign_full_edit_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    categories = [
        ("🌐 Основные", "basic"),
        ("🎯 Сайты", "sites"),
        ("📱 Трафик", "traffic"),
        ("💻 Устройства", "devices"),
        ("☑️ Опции", "options"),
        ("📝 Списки", "lists"),
    ]
    
    for text, cat in categories:
        builder.button(text=text, callback_data=f"campaign:category:{campaign_id}:{cat}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:view:{campaign_id}")
    
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()

def get_campaign_basic_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📝 Домен", callback_data=f"campaign:edit_field:{campaign_id}:domain")
    builder.button(text="⚙️ Режим", callback_data=f"campaign:edit_field:{campaign_id}:mode")
    builder.button(text="🌍 GEO (разрешить)", callback_data=f"campaign:edit_field:{campaign_id}:geo")
    builder.button(text="🚫 GEO (запретить)", callback_data=f"campaign:edit_field:{campaign_id}:nogeo")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def get_campaign_sites_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🎯 Target URL", callback_data=f"campaign:edit_field:{campaign_id}:black")
    builder.button(text="⚙️ Target режим", callback_data=f"campaign:site_mode:{campaign_id}:mblack")
    builder.button(text="🛡️ Dummy URL", callback_data=f"campaign:edit_field:{campaign_id}:white")
    builder.button(text="⚙️ Dummy режим", callback_data=f"campaign:site_mode:{campaign_id}:mwhite")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def get_site_mode_select_keyboard(campaign_id: int, field: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    modes = [
        ("↪️ Redirect 302", 0),
        ("📄 Open file", 1),
        ("🖼️ iframe", 2),
        ("📋 Content raw", 3),
        ("📰 WordPress", 4),
        ("↪️ Redirect 301", 5),
        ("🔀 Meta redirect", 6),
        ("🌐 curl content", 7),
        ("⬜ Blank page", 8),
        ("📜 JS redirect", 9),
    ]
    
    for text, mode in modes:
        builder.button(text=text, callback_data=f"campaign:set_{field}:{campaign_id}:{mode}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:category:{campaign_id}:sites")
    
    builder.adjust(2, 2, 2, 2, 2, 1)
    return builder.as_markup()

def get_campaign_traffic_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🗑️ Мусорные визиты", callback_data=f"campaign:edit_field:{campaign_id}:trash")
    builder.button(text="🌐 IP версия", callback_data=f"campaign:proto_menu:{campaign_id}")
    builder.button(text="📱 Тип трафика", callback_data=f"campaign:mobile_menu:{campaign_id}")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(1, 2, 1)
    return builder.as_markup()

def get_proto_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    protos = [
        ("🌐 Любой", 0),
        ("4️⃣ IPv4 only", 1),
        ("6️⃣ IPv6 only", 2),
    ]
    
    for text, proto in protos:
        builder.button(text=text, callback_data=f"campaign:set_proto:{campaign_id}:{proto}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:category:{campaign_id}:traffic")
    
    builder.adjust(3, 1)
    return builder.as_markup()

def get_campaign_devices_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🖥️ Операционные системы", callback_data=f"campaign:os_menu:{campaign_id}")
    builder.button(text="🌐 Браузеры", callback_data=f"campaign:browser_menu:{campaign_id}")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(1, 1, 1)
    return builder.as_markup()

def get_os_multiselect_keyboard(campaign_id: int, selected: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    os_list = [
        (1, "Windows"), (2, "MacOS"), (3, "Linux"), (4, "iOS"),
        (5, "Android"), (6, "Win Mobile"), (7, "Symbian"), (8, "BlackBerry"),
    ]
    
    for os_id, name in os_list:
        check = "✅" if os_id in selected else "☐"
        builder.button(text=f"{check} {name}", callback_data=f"campaign:toggle_os:{campaign_id}:{os_id}")
    
    builder.button(text="💾 Сохранить", callback_data=f"campaign:save_os:{campaign_id}")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:category:{campaign_id}:devices")
    
    builder.adjust(2, 2, 2, 2, 2)
    return builder.as_markup()

def get_browser_multiselect_keyboard(campaign_id: int, selected: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    browser_list = [
        (1, "Chrome"), (2, "Firefox"), (3, "MSIE"), (4, "Safari"),
        (5, "Opera"), (6, "Edge"), (7, "Facebook"), (8, "Instagram"),
        (9, "TikTok"), (10, "WebView"),
    ]
    
    for br_id, name in browser_list:
        check = "✅" if br_id in selected else "☐"
        builder.button(text=f"{check} {name}", callback_data=f"campaign:toggle_browser:{campaign_id}:{br_id}")
    
    builder.button(text="💾 Сохранить", callback_data=f"campaign:save_browser:{campaign_id}")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:category:{campaign_id}:devices")
    
    builder.adjust(2, 2, 2, 2, 2, 2)
    return builder.as_markup()

def get_campaign_options_keyboard(campaign_id: int, options: dict) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    opts = [
        ("ignore", "Игнор домена"),
        ("ipmain", "Только главный IP"),
        ("lang", "Проверять язык"),
        ("adid", "Проверять ad click ID"),
    ]
    
    for key, name in opts:
        check = "✅" if options.get(key, False) else "☐"
        builder.button(text=f"{check} {name}", callback_data=f"campaign:toggle_opt:{campaign_id}:{key}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def get_campaign_lists_keyboard(campaign_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🔧 Фильтры трафика", callback_data=f"campaign:edit_field:{campaign_id}:list")
    builder.button(text="🌍 Разрешенные языки", callback_data=f"campaign:edit_field:{campaign_id}:langs")
    builder.button(text="✅ URL whitelist", callback_data=f"campaign:edit_field:{campaign_id}:uwl")
    builder.button(text="❌ URL blacklist", callback_data=f"campaign:edit_field:{campaign_id}:ubl")
    builder.button(text="🔒 IP whitelist", callback_data=f"campaign:edit_field:{campaign_id}:wl")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data=f"campaign:edit:{campaign_id}")
    
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


def get_block_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🔢 IP адрес", callback_data="block:type:ip")
    builder.button(text="📝 Header", callback_data="block:type:header")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:filters")
    
    builder.adjust(2, 1)
    return builder.as_markup()

def get_block_subnet_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    subnets = [
        ("/8", 8), ("/16", 16), ("/24", 24),
        ("/32", 32), ("/48", 48), ("/64", 64),
    ]
    
    for text, size in subnets:
        builder.button(text=text, callback_data=f"block:subnet:{size}")
    
    builder.button(text="🎯 Один IP", callback_data="block:subnet:0")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="filters:block")
    
    builder.adjust(3, 3, 2)
    return builder.as_markup()

def get_check_visit_campaigns_keyboard(campaigns: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for campaign in campaigns[:15]:
        campaign_id = campaign.get('id')
        domain = campaign.get('domain', f'#{campaign_id}')
        if len(domain) > 25:
            domain = domain[:22] + "..."
        
        builder.button(
            text=f"🔍 {domain}",
            callback_data=f"check_visit:select:{campaign_id}"
        )
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:filters")
    
    builder.adjust(1)
    return builder.as_markup()

def get_block_header_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    headers = [
        ("User-Agent", "ua"),
        ("Referer", "ref"),
        ("Accept-Language", "lang"),
        ("X-Forwarded-For", "xff"),
        ("Cookie", "cookie"),
        ("Другой...", "other"),
    ]
    
    for text, htype in headers:
        builder.button(text=text, callback_data=f"block:header_type:{htype}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="filters:block")
    
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()

def get_block_regex_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="☐ Подстрока (обычный поиск)", callback_data="block:regex:0")
    builder.button(text="✅ Regex (регулярное выражение)", callback_data="block:regex:1")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="filters:block")
    
    builder.adjust(1, 1, 1)
    return builder.as_markup()

def get_block_confirm_keyboard(back_callback: str = "filters:block") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="✅ Заблокировать", callback_data="block:confirm")
    builder.button(text="⏭️ Пропустить комментарий", callback_data="block:skip_comment")
    builder.button(text="❌ Отмена", callback_data=back_callback)
    
    builder.adjust(2, 1)
    return builder.as_markup()


def get_lead_actions(lead_id: int, user: User) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    if user.has_permission(Permissions.SEND_POSTBACK):
        builder.button(
            text=f"{Emoji.EDIT} Изменить статус",
            callback_data=f"lead:change_status:{lead_id}"
        )
    
    builder.button(
        text=f"💬 Комментарии",
        callback_data=f"comment:list:lead:{lead_id}"
    )
    
    builder.button(
        text=f"{Emoji.BACK} К списку",
        callback_data="tracker:leads"
    )
    
    builder.adjust(1, 1)
    
    return builder.as_markup()

def get_lead_status_keyboard(lead_id: int) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    statuses = [
        ("🔵 New", "new"),
        ("🟡 Hold", "hold"),
        ("🟢 Approve", "approve"),
        ("🔴 Cancel", "cancel"),
        ("⚫ Trash", "trash"),
    ]
    
    for text, status in statuses:
        builder.button(
            text=text,
            callback_data=f"lead:set_status:{lead_id}:{status}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data=f"lead:view:{lead_id}"
    )
    
    builder.adjust(2, 2, 1, 1)
    
    return builder.as_markup()

def get_leads_filter_keyboard() -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    filters = [
        ("🔵 New", "new"),
        ("🟡 Hold", "hold"),
        ("🟢 Approve", "approve"),
        ("🔴 Cancel", "cancel"),
        ("⚫ Trash", "trash"),
        ("📋 Все", "all"),
    ]
    
    for text, status in filters:
        builder.button(
            text=text,
            callback_data=f"tracker:leads_status:{status}"
        )
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data="menu:tracker"
    )
    
    builder.adjust(3, 3, 1)
    
    return builder.as_markup()


def get_stats_period_buttons() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    periods = [
        ("📅 Сегодня", "today"),
        ("📅 Вчера", "yesterday"),
        ("📅 7 дней", "week"),
        ("📅 30 дней", "month"),
        ("📅 Этот месяц", "this_month"),
        ("📅 Прошлый месяц", "last_month"),
        ("⚙️ Свой период", "custom"),
    ]
    
    for text, period in periods:
        builder.button(text=text, callback_data=f"stats:period:{period}")
    
    builder.button(text=f"{Emoji.BACK} Отмена", callback_data="menu:stats")
    
    builder.adjust(2, 2, 2, 1, 1)
    return builder.as_markup()

def get_stats_grouping_buttons() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    groups = [
        ("📅 По дате", "date"),
        ("🕐 По часам", "hour"),
        ("🔗 По потокам", "flow"),
        ("🛤️ По путям", "way"),
        ("🌐 По сайтам", "site"),
        ("🔍 По фильтрам", "filter"),
        ("🌍 По странам", "geo"),
        ("📱 По устройствам", "mobile"),
        ("🖥️ По ОС", "os"),
        ("🌐 По браузерам", "browser"),
        ("🔢 По IP", "ip"),
        ("🏠 По доменам", "utmd"),
        ("👤 По customer", "utmu"),
        ("🏷️ По SubID", "subid"),
        ("📊 UTM Source", "utms"),
        ("📊 UTM Campaign", "utmc"),
        ("📊 UTM Content", "utmn"),
        ("📊 UTM Term", "utmt"),
        ("📊 UTM Medium", "utmm"),
        ("👥 По команде", "user"),
    ]
    
    for text, group in groups:
        builder.button(text=text, callback_data=f"stats:group:{group}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:main")
    
    builder.adjust(2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1)
    return builder.as_markup()

def get_stats_filters_keyboard(current_filters: dict) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    filters = [
        ("🌍 GEO", "geo"),
        ("🔗 Flow", "flow"),
        ("🛤️ Way", "way"),
        ("🌐 Site", "site"),
        ("🔍 Filter", "filter"),
        ("📱 Mobile", "mobile"),
        ("🖥️ OS", "os"),
        ("🌐 Browser", "browser"),
        ("🏠 Domain", "domain"),
        ("🏷️ UTM теги", "utm"),
    ]
    
    for text, flt in filters:
        has_value = flt in current_filters and current_filters[flt]
        mark = "✅ " if has_value else ""
        builder.button(text=f"{mark}{text}", callback_data=f"stats:filter:{flt}")
    
    builder.button(text="🔍 Применить", callback_data="stats:apply")
    builder.button(text="🗑️ Сбросить", callback_data="stats:reset_filters")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:main")
    
    builder.adjust(2, 2, 2, 2, 2, 2, 1)
    return builder.as_markup()

def get_stats_result_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📋 Детальная таблица", callback_data="stats:details")
    builder.button(text="🔍 Добавить фильтры", callback_data="stats:add_filters")
    builder.button(text="📤 Экспорт CSV", callback_data="stats:export:csv")
    builder.button(text="📊 Другая группировка", callback_data="stats:change_group")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:main")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def get_stats_mobile_filter_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🖥️ Desktop", callback_data="stats:set_filter:mobile:0")
    builder.button(text="📱 Mobile", callback_data="stats:set_filter:mobile:1")
    builder.button(text="📱 Все", callback_data="stats:set_filter:mobile:all")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:add_filters")
    
    builder.adjust(2, 1, 1)
    return builder.as_markup()

def get_stats_os_filter_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    os_list = [
        ("Other", 0), ("Windows", 1), ("MacOS", 2), ("Linux", 3),
        ("iOS", 4), ("Android", 5), ("Win Mobile", 6), ("Symbian", 7), ("BlackBerry", 8),
    ]
    
    for name, os_id in os_list:
        builder.button(text=name, callback_data=f"stats:set_filter:os:{os_id}")
    
    builder.button(text="📱 Все", callback_data="stats:set_filter:os:all")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:add_filters")
    
    builder.adjust(3, 3, 3, 2)
    return builder.as_markup()

def get_stats_browser_filter_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    browsers = [
        ("Other", 0), ("Chrome", 1), ("Firefox", 2), ("MSIE", 3),
        ("Safari", 4), ("Opera", 5), ("Edge", 6), ("Facebook", 7),
        ("Instagram", 8), ("TikTok", 9), ("WebView", 10), ("Bot", 11),
    ]
    
    for name, br_id in browsers:
        builder.button(text=name, callback_data=f"stats:set_filter:browser:{br_id}")
    
    builder.button(text="🌐 Все", callback_data="stats:set_filter:browser:all")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="stats:add_filters")
    
    builder.adjust(3, 3, 3, 3, 2)
    return builder.as_markup()

def get_pagination_buttons(
    page: int,
    total_pages: int,
    callback_prefix: str,
    extra_data: Optional[str] = None
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    if page > 1:
        callback = f"{callback_prefix}:page:{page - 1}"
        if extra_data:
            callback += f":{extra_data}"
        builder.button(
            text=f"{Emoji.BACK} Назад",
            callback_data=callback
        )
    
    builder.button(
        text=f"Страница {page}/{total_pages}",
        callback_data="noop"
    )
    
    if page < total_pages:
        callback = f"{callback_prefix}:page:{page + 1}"
        if extra_data:
            callback += f":{extra_data}"
        builder.button(
            text=f"Вперёд {Emoji.FORWARD}",
            callback_data=callback
        )
    
    builder.adjust(3 if page > 1 and page < total_pages else 2)
    
    return builder.as_markup()

def get_confirm_buttons(
    action: str,
    item_id: Optional[str] = None,
    back_callback: str = "menu:main"
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    callback = f"confirm:{action}"
    if item_id:
        callback += f":{item_id}"
    
    builder.button(
        text=f"{Emoji.SUCCESS} Да, уверен",
        callback_data=callback
    )
    
    builder.button(
        text=f"{Emoji.CANCEL_ACTION} Отмена",
        callback_data=back_callback
    )
    
    builder.adjust(1)
    
    return builder.as_markup()

def get_back_button(callback_data: str = "menu:main") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(
        text=f"{Emoji.BACK} Назад",
        callback_data=callback_data
    )
    
    return builder.as_markup()

def get_campaigns_list_keyboard(
    campaigns: List[Dict[str, Any]],
    page: int,
    per_page: int,
    user: User
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    if page < 1:
        page = 1
    
    total = len(campaigns)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1
    
    if page > total_pages:
        page = total_pages
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_campaigns = campaigns[start_idx:end_idx]
    
    for campaign in page_campaigns:
        if not isinstance(campaign, dict):
            continue
        
        domain = campaign.get('domain', 'N/A')
        campaign_id = campaign.get('id', 0)
        
        if not campaign_id:
            continue
        
        builder.button(
            text=f"{Emoji.FILTER} {domain}",
            callback_data=f"campaign:view:{campaign_id}"
        )
    
    builder.adjust(1)
    
    total_pages = (total + per_page - 1) // per_page
    if total_pages > 1:
        if page > 1:
            builder.button(
                text=f"{Emoji.BACK} Назад",
                callback_data=f"filters:list_page:{page - 1}"
            )
        
        builder.button(
            text=f"{page}/{total_pages}",
            callback_data="noop"
        )
        
        if page < total_pages:
            builder.button(
                text=f"Вперёд {Emoji.FORWARD}",
                callback_data=f"filters:list_page:{page + 1}"
            )
        
        builder.adjust(1, 3 if page > 1 and page < total_pages else 2)
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        builder.row(
            InlineKeyboardButton(
                text=f"{Emoji.CREATE} Создать кампанию",
                callback_data="filters:create"
            )
        )
    
    builder.row(
        InlineKeyboardButton(
            text=f"{Emoji.BACK} В меню фильтров",
            callback_data="menu:filters"
        )
    )
    
    return builder.as_markup()


def get_leads_list_keyboard(
    leads: List[Dict[str, Any]],
    page: int,
    per_page: int
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    if page < 1:
        page = 1
    
    total = len(leads)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1
    
    if page > total_pages:
        page = total_pages
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_leads = leads[start_idx:end_idx]
    
    for lead in page_leads:
        if not isinstance(lead, dict):
            continue
        
        lead_id = lead.get('id', 0)
        if not lead_id:
            continue
        
        status = lead.get('status', 'unknown')
        price = lead.get('price', 0)
        currency = lead.get('currency', 'USD')
        
        status_emoji = {
            'new': '🔵',
            'hold': '🟡',
            'approve': '🟢',
            'cancel': '🔴',
            'trash': '⚫'
        }.get(status, '⚪')
        
        builder.button(
            text=f"{status_emoji} Лид #{lead_id} | ${price} {currency.upper()}",
            callback_data=f"lead:view:{lead_id}"
        )
    
    builder.adjust(1)
    
    total_pages = (total + per_page - 1) // per_page
    if total_pages > 1:
        if page > 1:
            builder.button(
                text=f"{Emoji.BACK} Назад",
                callback_data=f"tracker:leads_page:{page - 1}"
            )
        
        builder.button(
            text=f"{page}/{total_pages}",
            callback_data="noop"
        )
        
        if page < total_pages:
            builder.button(
                text=f"Вперёд {Emoji.FORWARD}",
                callback_data=f"tracker:leads_page:{page + 1}"
            )
        
        builder.adjust(1, 3 if page > 1 and page < total_pages else 2)
    
    builder.row(
        InlineKeyboardButton(
            text=f"{Emoji.SETTINGS} Фильтры",
            callback_data="tracker:leads_filter"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text=f"{Emoji.BACK} В меню трекера",
            callback_data="menu:tracker"
        )
    )
    
    return builder.as_markup()


def get_team_list_keyboard(
    users: List[User],
    page: int,
    per_page: int,
    current_user: User
) -> InlineKeyboardMarkup:

    from ..middlewares.role import get_role_emoji, get_role_name
    
    builder = InlineKeyboardBuilder()
    
    if page < 1:
        page = 1
    
    total = len(users)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1
    
    if page > total_pages:
        page = total_pages
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_users = users[start_idx:end_idx]
    
    for user in page_users:
        role_emoji = get_role_emoji(user.role)
        username = user.username or f"User{user.telegram_id}"
        
        builder.button(
            text=f"{role_emoji} @{username}",
            callback_data=f"team:view:{user.telegram_id}"
        )
    
    builder.adjust(1)
    
    total_pages = (total + per_page - 1) // per_page
    if total_pages > 1:
        if page > 1:
            builder.button(
                text=f"{Emoji.BACK} Назад",
                callback_data=f"team:list_page:{page - 1}"
            )
        
        builder.button(
            text=f"{page}/{total_pages}",
            callback_data="noop"
        )
        
        if page < total_pages:
            builder.button(
                text=f"Вперёд {Emoji.FORWARD}",
                callback_data=f"team:list_page:{page + 1}"
            )
        
        builder.adjust(1, 3 if page > 1 and page < total_pages else 2)
    
    if current_user.has_permission(Permissions.MANAGE_TEAM) or current_user.role == Roles.OWNER:
        builder.row(
            InlineKeyboardButton(
                text=f"{Emoji.CREATE} Добавить пользователя",
                callback_data="team:add"
            )
        )
    
    builder.row(
        InlineKeyboardButton(
            text=f"{Emoji.BACK} В меню команды",
            callback_data="menu:team"
        )
    )
    
    return builder.as_markup()


def get_user_actions_keyboard(user_id: int, current_user: User) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()
    
    can_manage = current_user.has_permission(Permissions.MANAGE_TEAM) or current_user.role == Roles.OWNER
    
    if can_manage:
        builder.button(
            text=f"{Emoji.EDIT} Изменить роль",
            callback_data=f"team:change_role:{user_id}"
        )
        
        if user_id != current_user.telegram_id:
            builder.button(
                text=f"{Emoji.DELETE} Удалить",
                callback_data=f"team:remove:{user_id}"
            )
    
    builder.button(
        text=f"{Emoji.BACK} К списку",
        callback_data="team:list"
    )
    
    builder.adjust(2 if can_manage else 1, 1)
    
    return builder.as_markup()


def get_role_selection_keyboard(user_id: int) -> InlineKeyboardMarkup:

    from ..middlewares.role import get_role_emoji, get_role_name
    
    builder = InlineKeyboardBuilder()
    
    for role in [Roles.ADMIN, Roles.MANAGER, Roles.VIEWER]:
        emoji = get_role_emoji(role)
        name = get_role_name(role)
        
        builder.button(
            text=f"{emoji} {name}",
            callback_data=f"team:set_role:{user_id}:{role}"
        )
    
    builder.button(
        text=f"{Emoji.CANCEL_ACTION} Отмена",
        callback_data=f"team:view:{user_id}"
    )
    
    builder.adjust(1)
    
    return builder.as_markup()


def get_comparison_period_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    periods = [
        ("📅 Сегодня vs Вчера", "today_yesterday"),
        ("📅 Эта неделя vs Прошлая", "week"),
        ("📅 Этот месяц vs Прошлый", "month"),
    ]
    
    for text, period in periods:
        builder.button(text=text, callback_data=f"analytics:compare:{period}")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:stats")
    
    builder.adjust(1, 1, 1, 1)
    return builder.as_markup()


def get_templates_list_keyboard(templates: List, user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for template in templates[:15]:
        builder.button(
            text=f"📋 {template.name[:30]}",
            callback_data=f"template:view:{template.id}"
        )
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        builder.button(text=f"{Emoji.CREATE} Создать шаблон", callback_data="template:create")
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:filters")
    
    builder.adjust(1)
    return builder.as_markup()


def get_template_actions_keyboard(template_id: int, user: User) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text=f"{Emoji.CREATE} Применить", callback_data=f"template:apply:{template_id}")
    
    if user.has_permission(Permissions.CREATE_CAMPAIGN):
        builder.button(text=f"{Emoji.DELETE} Удалить", callback_data=f"template:delete:{template_id}")
    
    builder.button(text=f"{Emoji.BACK} К списку", callback_data="templates:list")
    
    builder.adjust(1, 1, 1)
    return builder.as_markup()


def get_users_selection_keyboard(users: List[User], callback_prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for user in users[:20]:
        username = user.username or f"User{user.telegram_id}"
        builder.button(
            text=f"👤 @{username}",
            callback_data=f"{callback_prefix}:{user.telegram_id}"
        )
    
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:team")
    
    builder.adjust(1)
    return builder.as_markup()


def get_notification_settings_keyboard(settings) -> InlineKeyboardMarkup:
    from ..database.models import UserNotificationSettings
    
    builder = InlineKeyboardBuilder()
    
    high_cr_icon = "✅" if settings.high_cr_enabled else "❌"
    builder.button(
        text=f"{high_cr_icon} Высокий CR лидов ({settings.high_cr_threshold}%)",
        callback_data="notify:toggle:high_cr_enabled"
    )
    
    drop_icon = "✅" if settings.campaign_drop_enabled else "❌"
    builder.button(
        text=f"{drop_icon} Падение метрик ({settings.campaign_drop_threshold}%)",
        callback_data="notify:toggle:campaign_drop_enabled"
    )
    
    limit_icon = "✅" if settings.spend_limit_enabled else "❌"
    builder.button(
        text=f"{limit_icon} Лимиты расходов ({settings.spend_limit_threshold}%)",
        callback_data="notify:toggle:spend_limit_enabled"
    )
    
    daily_icon = "✅" if settings.daily_summary_enabled else "❌"
    builder.button(
        text=f"{daily_icon} Ежедневные сводки ({settings.daily_summary_time or '20:00'})",
        callback_data="notify:toggle:daily_summary_enabled"
    )
    
    weekly_icon = "✅" if settings.weekly_summary_enabled else "❌"
    builder.button(
        text=f"{weekly_icon} Недельные сводки",
        callback_data="notify:toggle:weekly_summary_enabled"
    )
    
    builder.button(text="⚙️ Настроить пороги", callback_data="notify:thresholds")
    builder.button(text="◀️ Назад", callback_data="menu:main")
    
    builder.adjust(1)
    return builder.as_markup()


def get_analytics_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📊 Дашборд", callback_data="analytics:dashboard")
    builder.button(text="📈 Сравнение", callback_data="analytics:compare")
    builder.button(text="📉 ROI график", callback_data="analytics:roi_chart")
    builder.button(text="🎯 Производительность", callback_data="analytics:campaigns_performance")
    builder.button(text="📅 Базовая статистика", callback_data="stats:periods")
    builder.button(text=f"{Emoji.BACK} Назад", callback_data="menu:main")
    
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()
