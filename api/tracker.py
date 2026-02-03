# by ment0r_tg

from typing import Optional, Dict, Any, List
from datetime import datetime
from loguru import logger

from .client import AlterCPAClient

class TrackerAPI(AlterCPAClient):

    
    def __init__(self, api_token: str, base_url: str = "https://www.altercpa.one", is_team: bool = False):
    
        super().__init__(api_token, base_url)
        self.is_team = is_team
        self.api_prefix = "/api/gangs" if is_team else "/api/tracker"
    
    async def send_postback(
        self,
        click: Optional[str] = None,
        flow: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        data = {}
        
        if click:
            data['click'] = click
        if flow:
            data['flow'] = flow
        
        data.update(kwargs)
        
        logger.info(f"Sending postback: click={click}, flow={flow}, status={kwargs.get('status')}")
        return await self.post(f"{self.api_prefix}/postback.json", data=data)
    
    async def import_spend(
        self,
        cost: Optional[float] = None,
        cpc: Optional[float] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
    
        data = {}
        
        if cost is not None:
            data['cost'] = cost
        if cpc is not None:
            data['cpc'] = cpc
        if from_date:
            data['from'] = from_date
        if to_date:
            data['to'] = to_date
        
        data.update(kwargs)
        
        logger.info(f"Importing spend: cost={cost}, cpc={cpc}, period={from_date} to {to_date}")
        return await self.post(f"{self.api_prefix}/spend.json", data=data)
    
    async def import_spend_batch(self, batch: List[Dict[str, Any]]) -> Dict[str, Any]:
    
        data = {'batch': batch}
        
        logger.info(f"Importing spend batch: {len(batch)} records")
        return await self.post(f"{self.api_prefix}/spend.json", json_data=data)
    
    async def get_leads(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        ufrom: Optional[int] = None,
        uto: Optional[int] = None,
        **filters
    ) -> Dict[str, Any]:
    
        params = {}
        
        if from_date:
            params['from'] = from_date
        if to_date:
            params['to'] = to_date
        if ufrom:
            params['ufrom'] = ufrom
        if uto:
            params['uto'] = uto
        
        params.update(filters)
        
        logger.info(f"Fetching leads: period={from_date} to {to_date}, filters={filters}")
        return await self.get(f"{self.api_prefix}/leads.json", params=params)
    
    def parse_leads_list(self, response: Any) -> List[Dict[str, Any]]:
        if not self.check_response(response):
            return []
        
        if isinstance(response, list):
            return response
        
        if isinstance(response, dict):
            return response.get('leads', [])
        
        return []
    
    def get_lead_status_emoji(self, status: str) -> str:
    
        emojis = {
            'new': '🔵',
            'hold': '🟡',
            'approve': '🟢',
            'cancel': '🔴',
            'trash': '⚫'
        }
        return emojis.get(status, '⚪')
    
    def get_lead_status_text(self, status: str) -> str:
    
        texts = {
            'new': 'Новый',
            'hold': 'На удержании',
            'approve': 'Одобрен',
            'cancel': 'Отклонен',
            'trash': 'Мусор'
        }
        return texts.get(status, status.capitalize())
    
    def format_lead_info(self, lead: Dict[str, Any]) -> str:
    
        status = lead.get('status', 'unknown')
        emoji = self.get_lead_status_emoji(status)
        status_text = self.get_lead_status_text(status)
        
        lines = []
        lines.append(f"{emoji} <b>Лид #{lead.get('id')}</b>")
        lines.append(f"Статус: <b>{status_text}</b>")
        
        timestamp = lead.get('time')
        if timestamp:
            dt = datetime.fromtimestamp(timestamp)
            lines.append(f"Время: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        
        if lead.get('click'):
            lines.append(f"Клик: <code>{lead['click']}</code>")
        if lead.get('flow'):
            lines.append(f"Флоу: <code>{lead['flow']}</code>")
        
        if lead.get('goal'):
            lines.append(f"Цель: {lead['goal']}")
        
        price = lead.get('price')
        currency = lead.get('currency', 'USD')
        if price:
            lines.append(f"💰 Цена: {price} {currency.upper()}")
        
        if lead.get('geo'):
            lines.append(f"🌍 Страна: {lead['geo'].upper()}")
        
        lines.append("")
        if lead.get('name'):
            lines.append(f"👤 Имя: {lead['name']}")
        if lead.get('phone'):
            lines.append(f"📱 Телефон: {lead['phone']}")
        if lead.get('email'):
            lines.append(f"📧 Email: {lead['email']}")
        
        if lead.get('comment'):
            lines.append(f"\n💬 {lead['comment']}")
        
        utm_tags = []
        if lead.get('utm_source'):
            utm_tags.append(f"source={lead['utm_source']}")
        if lead.get('utm_campaign'):
            utm_tags.append(f"campaign={lead['utm_campaign']}")
        if lead.get('utm_content'):
            utm_tags.append(f"content={lead['utm_content']}")
        
        if utm_tags:
            lines.append(f"\n🏷 UTM: {', '.join(utm_tags)}")
        
        return "\n".join(lines)
    
    def format_leads_list(self, leads: List[Dict[str, Any]], page: int = 1, per_page: int = 10) -> str:
    
        if not leads:
            return "📭 <b>Лидов не найдено</b>"
        
        total = len(leads)
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        page_leads = leads[start_idx:end_idx]
        
        lines = [f"📊 <b>Список лидов</b> (всего: {total})"]
        lines.append("")
        
        for lead in page_leads:
            status = lead.get('status', 'unknown')
            emoji = self.get_lead_status_emoji(status)
            price = lead.get('price', 0)
            currency = lead.get('currency', 'USD')
            
            line = f"{emoji} <b>#{lead.get('id')}</b> | "
            line += f"{lead.get('flow', 'N/A')} | "
            line += f"💰 {price} {currency.upper()}"
            
            if lead.get('geo'):
                line += f" | 🌍 {lead['geo'].upper()}"
            
            lines.append(line)
        
        total_pages = (total + per_page - 1) // per_page
        if total_pages > 1:
            lines.append("")
            lines.append(f"Страница {page}/{total_pages}")
        
        return "\n".join(lines)
