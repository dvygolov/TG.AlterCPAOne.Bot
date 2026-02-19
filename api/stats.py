# by ment0r_tg

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from loguru import logger

from .client import AlterCPAClient

class StatsAPI(AlterCPAClient):

    
    def __init__(self, api_token: str, base_url: str = "https://www.altercpa.one", is_team: bool = False):
    
        super().__init__(api_token, base_url)
        self.is_team = is_team
        self.api_prefix = "/api/gangs" if is_team else "/api/tracker"
    
    async def get_stats(
        self,
        from_date: str,
        to_date: str,
        item: str,
        **filters
    ) -> Dict[str, Any]:
    
        params = {
            'from': from_date,
            'to': to_date,
            'item': item
        }
        
        params.update(filters)
        
        logger.info(f"Fetching stats: {from_date} to {to_date}, grouped by {item}")
        return await self.get(f"{self.api_prefix}/stats.json", params=params)
    
    async def get_today_stats(self, item: str = "flow", **filters) -> Dict[str, Any]:
    
        today = datetime.now().strftime("%Y-%m-%d")
        return await self.get_stats(today, today, item, **filters)
    
    async def get_yesterday_stats(self, item: str = "flow", **filters) -> Dict[str, Any]:
    
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        return await self.get_stats(yesterday, yesterday, item, **filters)
    
    async def get_week_stats(self, item: str = "date", **filters) -> Dict[str, Any]:
    
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        return await self.get_stats(
            week_ago.strftime("%Y-%m-%d"),
            today.strftime("%Y-%m-%d"),
            item,
            **filters
        )
    
    async def get_month_stats(self, item: str = "date", **filters) -> Dict[str, Any]:
    
        today = datetime.now()
        month_ago = today - timedelta(days=30)
        
        return await self.get_stats(
            month_ago.strftime("%Y-%m-%d"),
            today.strftime("%Y-%m-%d"),
            item,
            **filters
        )
    
    def parse_stats(self, response: Any) -> tuple[Any, Dict[str, Any]]:
    
        if isinstance(response, list):
            return response, {}
        if not isinstance(response, dict):
            return [], {}
        if not self.check_response(response):
            return [], {}
        
        stats = response.get('stats', [])
        total = response.get('total', {})
        if not isinstance(total, dict):
            total = {}
        
        return stats, total
    
    def format_stats_row(self, item_data: Dict[str, Any]) -> str:
    
        name = item_data.get('name', 'N/A')
        
        click = item_data.get('click', 0)
        unique = item_data.get('unique', 0)
        
        cv = item_data.get('cv', 0)
        ca = item_data.get('ca', 0)
        
        ma = item_data.get('ma', 0.0)
        
        cr = item_data.get('cr', 0.0)
        epc = item_data.get('epc', 0.0)
        appr = item_data.get('appr', 0.0)
        
        line = f"<b>{name}</b>\n"
        line += f"🖱 Кликов: {click} (уник: {unique})\n"
        line += f"📊 Лидов: {cv} (одобрено: {ca})\n"
        line += f"💰 Заработок: ${ma:.2f}\n"
        line += f"📈 CR: {cr:.2f}% | EPC: ${epc:.2f} | Апрув: {appr:.2f}%"
        
        return line
    
    def format_total_stats(self, total: Dict[str, Any]) -> str:
    
        if not total:
            return "Нет данных"
        
        lines = ["<b>📊 Общая статистика</b>", ""]
        
        click = total.get('click', 0)
        unique = total.get('unique', 0)
        lines.append(f"🖱 <b>Кликов:</b> {click}")
        lines.append(f"   Уникальных: {unique}")
        
        lines.append("")
        lines.append(f"📊 <b>Лиды:</b>")
        lines.append(f"   Всего: {total.get('total', 0)}")
        lines.append(f"   Валидных: {total.get('cv', 0)}")
        lines.append(f"   🔵 Новых: {total.get('cn', 0)}")
        lines.append(f"   🟡 На холде: {total.get('ch', 0)}")
        lines.append(f"   🟢 Одобрено: {total.get('ca', 0)}")
        lines.append(f"   🔴 Отклонено: {total.get('cc', 0)}")
        lines.append(f"   ⚫ Мусор: {total.get('ct', 0)}")
        
        lines.append("")
        lines.append(f"💰 <b>Заработок:</b>")
        lines.append(f"   Всего: ${total.get('mt', 0):.2f}")
        lines.append(f"   С холда: ${total.get('mh', 0):.2f}")
        lines.append(f"   С одобренных: ${total.get('ma', 0):.2f}")
        
        spend = total.get('spend', 0)
        if spend > 0:
            lines.append("")
            lines.append(f"💸 <b>Расходы:</b>")
            lines.append(f"   Всего: ${spend:.2f}")
            lines.append(f"   CPC: ${total.get('cpc', 0):.2f}")
            lines.append(f"   CPA: ${total.get('cpa', 0):.2f}")
            
            profit = total.get('profit', 0)
            roi = total.get('roi', 0)
            lines.append(f"   Профит: ${profit:.2f}")
            lines.append(f"   ROI: {roi:.2f}%")
        
        lines.append("")
        lines.append(f"📈 <b>Метрики:</b>")
        lines.append(f"   CR: {total.get('cr', 0):.2f}%")
        lines.append(f"   EPC: ${total.get('epc', 0):.2f}")
        lines.append(f"   Апрув: {total.get('appr', 0):.2f}%")
        
        return "\n".join(lines)
    
    def format_stats_list(
        self,
        stats: Dict[str, Any],
        total: Dict[str, Any],
        page: int = 1,
        per_page: int = 5
    ) -> str:
    
        if not stats:
            return self.format_total_stats(total)
        
        items = list(stats.values())
        total_items = len(items)
        
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        page_items = items[start_idx:end_idx]
        
        lines = []
        
        lines.append(self.format_total_stats(total))
        lines.append("")
        lines.append("─" * 30)
        lines.append("")
        
        for i, item_data in enumerate(page_items, start=start_idx + 1):
            lines.append(f"<b>#{i}</b>")
            lines.append(self.format_stats_row(item_data))
            if i < end_idx and i < total_items:
                lines.append("")
        
        total_pages = (total_items + per_page - 1) // per_page
        if total_pages > 1:
            lines.append("")
            lines.append(f"Страница {page}/{total_pages} (всего элементов: {total_items})")
        
        return "\n".join(lines)
    
    def get_grouping_name(self, item: str) -> str:
    
        names = {
            'date': 'По дате',
            'hour': 'По часу',
            'flow': 'По флоу',
            'way': 'По пути',
            'site': 'По сайту',
            'filter': 'По фильтру',
            'geo': 'По стране',
            'mobile': 'По устройству',
            'os': 'По ОС',
            'browser': 'По браузеру',
            'ip': 'По IP',
            'utmd': 'По домену',
            'utmu': 'По customer',
            'subid': 'По SubID',
            'utms': 'По UTM Source',
            'utmc': 'По UTM Campaign',
            'utmn': 'По UTM Content',
            'utmt': 'По UTM Term',
            'utmm': 'По UTM Medium',
            'user': 'По пользователю'
        }
        return names.get(item, item)
