# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from loguru import logger
from datetime import datetime, timedelta

from ..database.models import User
from ..config import Emoji, Permissions
from ..api import StatsAPI
from ..utils.charts import (
    generate_roi_chart,
    generate_stats_comparison_chart,
    generate_metrics_dashboard,
    generate_campaign_performance_chart
)
from ..utils.visualizations import format_comparison_table, format_dashboard_summary
from ..utils.helpers import format_currency
from ..middlewares.role import require_permission

router = Router(name="analytics")

def get_stats_api() -> StatsAPI:
    from ..config import load_config
    config = load_config()
    return StatsAPI(config.altercpa.api_token)

@router.callback_query(F.data == "analytics:dashboard")
@require_permission(Permissions.VIEW_STATS)
async def show_dashboard(callback: CallbackQuery, user: User):
    api = get_stats_api()
    
    try:
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        response = await api.get_stats(
            from_date=week_ago.strftime("%Y-%m-%d"),
            to_date=today.strftime("%Y-%m-%d"),
            item="date"
        )
        
        if not api.check_response(response):
            await callback.answer("Ошибка загрузки данных", show_alert=True)
            return
        
        stats, total = api.parse_stats(response)
        
        chart_bytes = await generate_metrics_dashboard(total, "Последние 7 дней")
        
        await callback.message.answer_photo(
            photo=BufferedInputFile(chart_bytes.read(), filename="dashboard.png"),
            caption=format_dashboard_summary(total),
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed dashboard")
        
    except Exception as e:
        logger.error(f"Error generating dashboard: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "analytics:compare")
@require_permission(Permissions.VIEW_STATS)
async def show_comparison(callback: CallbackQuery, user: User, state: FSMContext):
    text = (
        f"<blockquote>📊 <b>Сравнение периодов</b></blockquote>\n\n"
        f"Выбери период для сравнения:"
    )
    
    from ..keyboards.inline import get_comparison_period_keyboard
    
    await callback.message.edit_text(
        text,
        reply_markup=get_comparison_period_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("analytics:compare:"))
@require_permission(Permissions.VIEW_STATS)
async def process_comparison(callback: CallbackQuery, user: User):
    period = callback.data.split(":")[-1]
    api = get_stats_api()
    
    try:
        today = datetime.now().date()
        
        if period == "today_yesterday":
            current_from = today.strftime("%Y-%m-%d")
            current_to = today.strftime("%Y-%m-%d")
            previous_from = (today - timedelta(days=1)).strftime("%Y-%m-%d")
            previous_to = (today - timedelta(days=1)).strftime("%Y-%m-%d")
            period_name = "Сегодня vs Вчера"
        elif period == "week":
            current_from = (today - timedelta(days=7)).strftime("%Y-%m-%d")
            current_to = today.strftime("%Y-%m-%d")
            previous_from = (today - timedelta(days=14)).strftime("%Y-%m-%d")
            previous_to = (today - timedelta(days=7)).strftime("%Y-%m-%d")
            period_name = "Эта неделя vs Прошлая неделя"
        elif period == "month":
            current_from = (today - timedelta(days=30)).strftime("%Y-%m-%d")
            current_to = today.strftime("%Y-%m-%d")
            previous_from = (today - timedelta(days=60)).strftime("%Y-%m-%d")
            previous_to = (today - timedelta(days=30)).strftime("%Y-%m-%d")
            period_name = "Этот месяц vs Прошлый месяц"
        else:
            await callback.answer("Неизвестный период", show_alert=True)
            return
        
        current_response = await api.get_stats(
            from_date=current_from,
            to_date=current_to,
            item="date"
        )
        
        previous_response = await api.get_stats(
            from_date=previous_from,
            to_date=previous_to,
            item="date"
        )
        
        if not api.check_response(current_response) or not api.check_response(previous_response):
            await callback.answer("Ошибка загрузки данных", show_alert=True)
            return
        
        _, current_total = api.parse_stats(current_response)
        _, previous_total = api.parse_stats(previous_response)
        
        metrics = ['click', 'cv', 'mt', 'roi']
        comparison_text = format_comparison_table(current_total, previous_total, metrics)
        
        dates = [current_from, current_to]
        roi_values = [current_total.get('roi', 0), previous_total.get('roi', 0)]
        
        chart_bytes = await generate_stats_comparison_chart(
            labels=["Текущий", "Предыдущий"],
            current_values=[current_total.get('click', 0), current_total.get('cv', 0), current_total.get('mt', 0)],
            previous_values=[previous_total.get('click', 0), previous_total.get('cv', 0), previous_total.get('mt', 0)],
            metric_name="Метрики"
        )
        
        await callback.message.answer_photo(
            photo=BufferedInputFile(chart_bytes.read(), filename="comparison.png"),
            caption=comparison_text,
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} compared periods: {period}")
        
    except Exception as e:
        logger.error(f"Error comparing periods: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "analytics:roi_chart")
@require_permission(Permissions.VIEW_STATS)
async def show_roi_chart(callback: CallbackQuery, user: User):
    api = get_stats_api()
    
    try:
        today = datetime.now().date()
        dates = []
        roi_values = []
        
        for i in range(7, 0, -1):
            date = today - timedelta(days=i)
            dates.append(date.strftime("%Y-%m-%d"))
            
            response = await api.get_stats(
                from_date=date.strftime("%Y-%m-%d"),
                to_date=date.strftime("%Y-%m-%d"),
                item="date"
            )
            
            if api.check_response(response):
                _, total = api.parse_stats(response)
                roi_values.append(total.get('roi', 0))
            else:
                roi_values.append(0)
        
        chart_bytes = await generate_roi_chart(dates, roi_values, "ROI Trend (7 дней)")
        
        await callback.message.answer_photo(
            photo=BufferedInputFile(chart_bytes.read(), filename="roi_chart.png"),
            caption="<b>📈 График ROI за последние 7 дней</b>",
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed ROI chart")
        
    except Exception as e:
        logger.error(f"Error generating ROI chart: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await api.close()
    
    await callback.answer()

@router.callback_query(F.data == "analytics:campaigns_performance")
@require_permission(Permissions.VIEW_STATS)
async def show_campaigns_performance(callback: CallbackQuery, user: User):
    from ..api import FilterAPI
    from ..config import load_config
    
    config = load_config()
    filter_api = FilterAPI(config.altercpa.api_token)
    stats_api = get_stats_api()
    
    try:
        campaigns_response = await filter_api.list_campaigns()
        campaigns = filter_api.parse_campaigns_list(campaigns_response)
        
        if not campaigns:
            await callback.answer("Нет кампаний для анализа", show_alert=True)
            return
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        for campaign in campaigns[:10]:
            campaign_id = campaign.get('id')
            stats = campaign.get('stats', {})
            campaign['stats'] = stats
        
        chart_bytes = await generate_campaign_performance_chart(campaigns[:10], "roi")
        
        await callback.message.answer_photo(
            photo=BufferedInputFile(chart_bytes.read(), filename="campaigns_performance.png"),
            caption="<b>📊 Производительность кампаний по ROI</b>",
            parse_mode="HTML"
        )
        
        logger.info(f"User {user.telegram_id} viewed campaigns performance")
        
    except Exception as e:
        logger.error(f"Error generating campaigns performance: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
    finally:
        await filter_api.close()
        await stats_api.close()
    
    await callback.answer()
