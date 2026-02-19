# by ment0r_tg

from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from loguru import logger

from ..database.models import User
from ..config import Emoji, Permissions
from ..api import StatsAPI
from ..keyboards.inline import (
    get_stats_period_buttons,
    get_stats_grouping_buttons,
    get_stats_result_keyboard,
    get_stats_filters_keyboard,
    get_stats_mobile_filter_keyboard,
    get_stats_os_filter_keyboard,
    get_stats_browser_filter_keyboard,
    get_back_button
)
from ..utils.formatters import (
    format_stats_summary,
    format_success_message,
    format_error_message
)
from ..utils.states import CustomStatsStates
from ..utils.helpers import parse_date, format_currency
from ..utils.visualizations import format_progress_bar_html, format_metric_with_indicator
from ..middlewares.role import require_permission

router = Router(name="stats")

def get_stats_api() -> StatsAPI:
    from ..config import load_config
    config = load_config()
    return StatsAPI(config.altercpa.api_token)


@router.callback_query(F.data == "stats:main")
@require_permission(Permissions.VIEW_STATS)
async def stats_main_menu(callback: CallbackQuery, state: FSMContext, user: User):
    await state.clear()
    
    from ..keyboards.inline import get_analytics_menu_keyboard
    
    text = (
        f"<blockquote>📊 <b>Статистика и аналитика</b></blockquote>\n\n"
        f"<b>📈 Расширенная аналитика:</b>\n"
        f"• Графики и дашборды\n"
        f"• Сравнение периодов\n"
        f"• Производительность кампаний\n\n"
        f"<b>📅 Базовая статистика:</b>\n"
        f"• По периодам\n"
        f"• С группировками\n"
        f"• Экспорт данных\n\n"
        f"<i>👇 Выбери раздел</i>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_analytics_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "stats:periods")
@require_permission(Permissions.VIEW_STATS)
async def show_stats_periods(callback: CallbackQuery, state: FSMContext, user: User):
    await state.clear()
    
    text = f"<blockquote>📊 <b>Статистика кликов</b></blockquote>\n\nВыбери период:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_period_buttons(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("stats:period:"))
@require_permission(Permissions.VIEW_STATS)
async def stats_select_period(callback: CallbackQuery, state: FSMContext, user: User):
    period = callback.data.split(":")[-1]
    
    today = datetime.now().date()
    
    if period == "today":
        from_date = today.strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        period_name = "Сегодня"
    elif period == "yesterday":
        yesterday = today - timedelta(days=1)
        from_date = yesterday.strftime("%Y-%m-%d")
        to_date = yesterday.strftime("%Y-%m-%d")
        period_name = "Вчера"
    elif period == "week":
        from_date = (today - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        period_name = "7 дней"
    elif period == "month":
        from_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        period_name = "30 дней"
    elif period == "this_month":
        from_date = today.replace(day=1).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        period_name = "Этот месяц"
    elif period == "last_month":
        first_this_month = today.replace(day=1)
        last_month_end = first_this_month - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        from_date = last_month_start.strftime("%Y-%m-%d")
        to_date = last_month_end.strftime("%Y-%m-%d")
        period_name = "Прошлый месяц"
    elif period == "custom":
        text = (
            f"<blockquote>📅 <b>Свой период</b></blockquote>\n\n"
            f"Введи даты в формате:\n"
            f"<code>YYYY-MM-DD YYYY-MM-DD</code>\n\n"
            f"<i>Пример: 2024-01-01 2024-01-31</i>"
        )
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button("stats:main"),
            parse_mode="HTML"
        )
        await state.set_state(CustomStatsStates.from_date)
        await callback.answer()
        return
    else:
        await callback.answer("Неизвестный период!", show_alert=True)
        return
    
    await state.update_data(
        from_date=from_date,
        to_date=to_date,
        period_name=period_name,
        filters={}
    )
    
    text = (
        f"<blockquote>📊 <b>Статистика: {period_name}</b></blockquote>\n\n"
        f"Период: {from_date} - {to_date}\n\n"
        f"Выбери группировку:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_grouping_buttons(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CustomStatsStates.from_date)
async def process_custom_period(message: Message, state: FSMContext):
    parts = message.text.strip().split()
    
    if len(parts) != 2:
        await message.answer(
            format_error_message("Нужно две даты через пробел!"),
            parse_mode="HTML"
        )
        return
    
    from_date = parse_date(parts[0])
    to_date = parse_date(parts[1])
    
    if not from_date or not to_date:
        await message.answer(
            format_error_message("Неверный формат дат! Используй YYYY-MM-DD"),
            parse_mode="HTML"
        )
        return
    
    await state.update_data(
        from_date=from_date,
        to_date=to_date,
        period_name=f"{from_date} - {to_date}",
        filters={}
    )
    
    await state.set_state(None)
    
    text = (
        f"<blockquote>📊 <b>Статистика</b></blockquote>\n\n"
        f"Период: {from_date} - {to_date}\n\n"
        f"Выбери группировку:"
    )
    
    await message.answer(
        text,
        reply_markup=get_stats_grouping_buttons(),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("stats:group:"))
@require_permission(Permissions.VIEW_STATS)
async def stats_select_grouping(callback: CallbackQuery, state: FSMContext, user: User):
    grouping = callback.data.split(":")[-1]
    
    data = await state.get_data()
    from_date = data.get('from_date')
    to_date = data.get('to_date')
    period_name = data.get('period_name', 'Свой период')
    filters = data.get('filters', {})
    
    if not from_date or not to_date:
        await callback.answer("Сначала выбери период!", show_alert=True)
        return
    
    await state.update_data(grouping=grouping)
    
    group_names = {
        'date': 'По дате', 'hour': 'По часам', 'flow': 'По потокам',
        'way': 'По путям', 'site': 'По сайтам', 'filter': 'По фильтрам',
        'geo': 'По странам', 'mobile': 'По устройствам', 'os': 'По ОС',
        'browser': 'По браузерам', 'ip': 'По IP', 'utmd': 'По доменам',
        'utmu': 'По customer', 'subid': 'По SubID', 'utms': 'UTM Source',
        'utmc': 'UTM Campaign', 'utmn': 'UTM Content', 'utmt': 'UTM Term',
        'utmm': 'UTM Medium', 'user': 'По команде'
    }
    
    api = get_stats_api()
    
    try:
        response = await api.get_stats(
            from_date=from_date,
            to_date=to_date,
            item=grouping,
            **filters
        )
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("stats:main"),
                parse_mode="HTML"
            )
            await callback.answer()
            return
        
        stats, total = api.parse_stats(response)
        
        text = f"<blockquote>📊 <b>Статистика: {period_name}</b></blockquote>\n"
        text += f"<b>Группировка:</b> {group_names.get(grouping, grouping)}\n\n"
        
        if total and isinstance(total, dict):
            text += "<b>📈 Итого:</b>\n"
            click = total.get('click', 0)
            unique = total.get('unique', 0)
            text += f"Кликов: {click:,} (уник: {unique:,})\n"
            
            cv = total.get('cv', 0)
            cn = total.get('cn', 0)
            ch = total.get('ch', 0)
            ca = total.get('ca', 0)
            cc = total.get('cc', 0)
            ct = total.get('ct', 0)
            text += f"Лидов: {cv} (valid)\n"
            text += f"├ 🔵 New: {cn} | 🟡 Hold: {ch}\n"
            text += f"├ 🟢 Approve: {ca} | 🔴 Cancel: {cc}\n"
            text += f"└ ⚫ Trash: {ct}\n\n"
            
            mt = total.get('mt', 0)
            spend = total.get('spend', 0)
            profit = total.get('profit', 0)
            roi = total.get('roi', 0)
            text += f"<b>💰 Финансы:</b>\n"
            text += f"Доход: ${mt:,.2f}\n"
            text += f"Расход: ${spend:,.2f}\n"
            text += f"Profit: ${profit:,.2f}\n"
            text += f"ROI: {roi:.1f}%\n\n"
            
            cr = total.get('cr', 0)
            epc = total.get('epc', 0)
            appr = total.get('appr', 0)
            cpa = total.get('cpa', 0)
            text += f"<b>📊 Метрики:</b>\n"
            text += f"CR: {cr:.2f}% | EPC: ${epc:.2f}\n"
            text += f"Approve: {appr:.1f}% | CPA: ${cpa:.2f}"
        
        if stats:
            items_count = len(stats) if isinstance(stats, list) else (len(stats) if isinstance(stats, dict) else 0)
            text += f"\n\n<i>Записей: {items_count}</i>"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_stats_result_keyboard(),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed stats: {from_date} to {to_date}, group={grouping}")
        
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        await callback.message.edit_text(
            format_error_message(f"Ошибка: {str(e)}"),
            reply_markup=get_back_button("stats:main"),
            parse_mode="HTML"
        )
    finally:
        await api.close()
    
    await callback.answer()


@router.callback_query(F.data == "stats:add_filters")
@require_permission(Permissions.VIEW_STATS)
async def stats_add_filters(callback: CallbackQuery, state: FSMContext, user: User):
    data = await state.get_data()
    filters = data.get('filters', {})
    
    text = f"<blockquote>🔍 <b>Фильтры статистики</b></blockquote>\n\nВыбери фильтр для добавления:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_filters_keyboard(filters),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("stats:filter:"))
@require_permission(Permissions.VIEW_STATS)
async def stats_filter_select(callback: CallbackQuery, state: FSMContext, user: User):
    filter_type = callback.data.split(":")[-1]
    
    if filter_type == "mobile":
        text = f"<blockquote>📱 <b>Фильтр по устройству</b></blockquote>\n\nВыбери тип:"
        await callback.message.edit_text(
            text,
            reply_markup=get_stats_mobile_filter_keyboard(),
            parse_mode="HTML"
        )
    elif filter_type == "os":
        text = f"<blockquote>🖥️ <b>Фильтр по ОС</b></blockquote>\n\nВыбери ОС:"
        await callback.message.edit_text(
            text,
            reply_markup=get_stats_os_filter_keyboard(),
            parse_mode="HTML"
        )
    elif filter_type == "browser":
        text = f"<blockquote>🌐 <b>Фильтр по браузеру</b></blockquote>\n\nВыбери браузер:"
        await callback.message.edit_text(
            text,
            reply_markup=get_stats_browser_filter_keyboard(),
            parse_mode="HTML"
        )
    else:
        await state.update_data(current_filter=filter_type)
        
        filter_names = {
            'geo': ('🌍 Страна', 'Введи код страны (ru, us, de):'),
            'flow': ('🔗 Flow', 'Введи ID потока:'),
            'way': ('🛤️ Way', 'Введи ID пути:'),
            'site': ('🌐 Site', 'Введи ID сайта:'),
            'filter': ('🔍 Filter', 'Введи результат фильтра (0-5):'),
            'domain': ('🏠 Domain', 'Введи домен:'),
            'utm': ('🏷️ UTM', 'Введи значение UTM тега:'),
        }
        
        name, hint = filter_names.get(filter_type, (filter_type, 'Введи значение:'))
        
        text = f"<blockquote>{name}</blockquote>\n\n{hint}"
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button("stats:add_filters"),
            parse_mode="HTML"
        )
        await state.set_state(CustomStatsStates.filters)
    
    await callback.answer()

@router.callback_query(F.data.startswith("stats:set_filter:"))
@require_permission(Permissions.VIEW_STATS)
async def stats_set_filter(callback: CallbackQuery, state: FSMContext, user: User):
    parts = callback.data.split(":")
    filter_type = parts[2]
    value = parts[3]
    
    data = await state.get_data()
    filters = data.get('filters', {})
    
    if value == "all":
        if filter_type in filters:
            del filters[filter_type]
    else:
        filters[filter_type] = int(value) if value.isdigit() else value
    
    await state.update_data(filters=filters)
    
    await callback.answer(f"Фильтр {filter_type} = {value}")
    
    text = f"<blockquote>🔍 <b>Фильтры статистики</b></blockquote>\n\nАктивные фильтры: {len(filters)}"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_filters_keyboard(filters),
        parse_mode="HTML"
    )

@router.message(CustomStatsStates.filters)
async def process_filter_value(message: Message, state: FSMContext):
    value = message.text.strip()
    
    data = await state.get_data()
    current_filter = data.get('current_filter')
    filters = data.get('filters', {})
    
    if current_filter:
        filters[current_filter] = value
        await state.update_data(filters=filters, current_filter=None)
    
    await state.set_state(None)
    
    text = f"<blockquote>🔍 <b>Фильтры статистики</b></blockquote>\n\nФильтр добавлен! Активных: {len(filters)}"
    
    await message.answer(
        text,
        reply_markup=get_stats_filters_keyboard(filters),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "stats:reset_filters")
@require_permission(Permissions.VIEW_STATS)
async def stats_reset_filters(callback: CallbackQuery, state: FSMContext, user: User):
    await state.update_data(filters={})
    
    text = f"<blockquote>🔍 <b>Фильтры статистики</b></blockquote>\n\nФильтры сброшены!"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_filters_keyboard({}),
        parse_mode="HTML"
    )
    await callback.answer("Фильтры сброшены!")

@router.callback_query(F.data == "stats:apply")
@require_permission(Permissions.VIEW_STATS)
async def stats_apply_filters(callback: CallbackQuery, state: FSMContext, user: User):
    data = await state.get_data()
    grouping = data.get('grouping', 'date')
    
    callback.data = f"stats:group:{grouping}"
    await stats_select_grouping(callback, state, user)

@router.callback_query(F.data == "stats:change_group")
@require_permission(Permissions.VIEW_STATS)
async def stats_change_grouping(callback: CallbackQuery, state: FSMContext, user: User):
    data = await state.get_data()
    period_name = data.get('period_name', 'Свой период')
    
    text = (
        f"<blockquote>📊 <b>Статистика: {period_name}</b></blockquote>\n\n"
        f"Выбери новую группировку:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stats_grouping_buttons(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("stats:export:"))
@require_permission(Permissions.EXPORT_DATA)
async def stats_export(callback: CallbackQuery, state: FSMContext, user: User):
    export_format = callback.data.split(":")[-1]
    
    data = await state.get_data()
    from_date = data.get('from_date')
    to_date = data.get('to_date')
    grouping = data.get('grouping', 'date')
    filters = data.get('filters', {})
    
    if not from_date or not to_date:
        await callback.answer("Сначала получи статистику!", show_alert=True)
        return
    
    api = get_stats_api()
    
    try:
        response = await api.get_stats(
            from_date=from_date,
            to_date=to_date,
            item=grouping,
            **filters
        )
        
        if not api.check_response(response):
            await callback.answer("Ошибка получения данных!", show_alert=True)
            return
        
        stats, total = api.parse_stats(response)
        
        if export_format == "csv":
            csv_content = "ID,Name,Clicks,Unique,Leads,Approve,Cancel,Earnings,CR,EPC\n"
            
            if stats and isinstance(stats, dict):
                for key, item in stats.items():
                    if isinstance(item, dict):
                        row = [
                            str(item.get('id', '')),
                            str(item.get('name', '')).replace(',', ';'),
                            str(item.get('click', 0)),
                            str(item.get('unique', 0)),
                            str(item.get('cv', 0)),
                            str(item.get('ca', 0)),
                            str(item.get('cc', 0)),
                            str(item.get('mt', 0)),
                            str(item.get('cr', 0)),
                            str(item.get('epc', 0)),
                        ]
                        csv_content += ",".join(row) + "\n"
            
            file = BufferedInputFile(
                csv_content.encode('utf-8'),
                filename=f"stats_{from_date}_{to_date}_{grouping}.csv"
            )
            
            await callback.message.answer_document(
                document=file,
                caption=f"📊 Статистика {from_date} - {to_date}\nГруппировка: {grouping}"
            )
            
            logger.info(f"User {user.telegram_id} exported stats CSV")
            await callback.answer("Экспорт готов!")
        else:
            await callback.answer("Формат не поддерживается!", show_alert=True)
        
    except Exception as e:
        logger.error(f"Error exporting stats: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()


@router.callback_query(F.data == "stats:details")
@require_permission(Permissions.VIEW_STATS)
async def stats_details(callback: CallbackQuery, state: FSMContext, user: User):
    data = await state.get_data()
    from_date = data.get('from_date')
    to_date = data.get('to_date')
    grouping = data.get('grouping', 'date')
    filters = data.get('filters', {})
    period_name = data.get('period_name', 'Свой период')
    
    if not from_date or not to_date:
        await callback.answer("Сначала получи статистику!", show_alert=True)
        return
    
    api = get_stats_api()
    
    try:
        response = await api.get_stats(
            from_date=from_date,
            to_date=to_date,
            item=grouping,
            **filters
        )
        
        if not api.check_response(response):
            error_msg = api.get_error_message(response)
            await callback.message.edit_text(
                format_error_message(error_msg),
                reply_markup=get_back_button("stats:main"),
                parse_mode="HTML"
            )
            await callback.answer()
            return
        
        stats, total = api.parse_stats(response)
        
        text = f"<blockquote>📋 <b>Детальная статистика</b></blockquote>\n"
        text += f"Период: {from_date} - {to_date}\n\n"
        
        if stats and isinstance(stats, dict):
            count = 0
            for key, item in stats.items():
                if count >= 15:
                    text += f"\n<i>... и ещё {len(stats) - 15} записей</i>"
                    break
                
                if isinstance(item, dict):
                    name = item.get('name', key)
                    click = item.get('click', 0)
                    unique = item.get('unique', 0)
                    ca = item.get('ca', 0)
                    ma = item.get('ma', 0)
                    cr = item.get('cr', 0)
                    
                    text += f"<b>{name}</b>\n"
                    text += f"├ Клики: {click:,} (уник: {unique:,})\n"
                    text += f"├ Approve: {ca} | ${ma:,.2f}\n"
                    text += f"└ CR: {cr:.2f}%\n\n"
                    count += 1
        else:
            text += "Нет данных для отображения"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_stats_result_keyboard(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error getting stats details: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()


@router.callback_query(F.data == "stats:today")
@require_permission(Permissions.VIEW_STATS)
async def stats_today_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    callback.data = "stats:period:today"
    await stats_select_period(callback, state, user)

@router.callback_query(F.data == "stats:yesterday")
@require_permission(Permissions.VIEW_STATS)
async def stats_yesterday_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    callback.data = "stats:period:yesterday"
    await stats_select_period(callback, state, user)

@router.callback_query(F.data == "stats:week")
@require_permission(Permissions.VIEW_STATS)
async def stats_week_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    callback.data = "stats:period:week"
    await stats_select_period(callback, state, user)

@router.callback_query(F.data == "stats:month")
@require_permission(Permissions.VIEW_STATS)
async def stats_month_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    callback.data = "stats:period:month"
    await stats_select_period(callback, state, user)

@router.callback_query(F.data == "stats:custom")
@require_permission(Permissions.VIEW_STATS)
async def stats_custom_legacy(callback: CallbackQuery, state: FSMContext, user: User):
    callback.data = "stats:period:custom"
    await stats_select_period(callback, state, user)
