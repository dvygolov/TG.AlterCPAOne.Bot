# by ment0r_tg

from typing import Optional, Dict, Any, List, Union
from loguru import logger

from .client import AlterCPAClient

class FilterAPI(AlterCPAClient):

    
    async def list_campaigns(self) -> Dict[str, Any]:
    
        logger.info("Fetching campaigns list")
        return await self.get("/api/filter/list.json")
    
    async def get_campaign(
        self,
        uid: Optional[int] = None,
        domain: Optional[str] = None
    ) -> Dict[str, Any]:
    
        params = {}
        if uid:
            params['uid'] = uid
        if domain:
            params['domain'] = domain
        
        logger.info(f"Fetching campaign: uid={uid}, domain={domain}")
        return await self.get("/api/filter/get.json", params=params)
    
    async def set_campaign(self, **kwargs) -> Dict[str, Any]:
        data = {}
        array_fields = ['geo', 'nogeo', 'os', 'browser', 'list', 'langs']
        
        for key, value in kwargs.items():
            if key in array_fields and isinstance(value, (list, tuple)):
                data[key] = ','.join(str(v) for v in value) if value else ''
            elif key in ['uwl', 'ubl', 'wl'] and isinstance(value, (list, tuple)):
                data[key] = '\n'.join(str(v) for v in value) if value else ''
            else:
                data[key] = value
        
        logger.info(f"Setting campaign data: {data}")
        response = await self.post("/api/filter/set.json", data=data)
        logger.info(f"set_campaign response: {response}")
        return response
    
    async def delete_campaign(
        self,
        uid: Optional[int] = None,
        domain: Optional[str] = None
    ) -> Dict[str, Any]:
        params = {}
        if uid:
            params['uid'] = uid
        if domain:
            params['domain'] = domain
        
        logger.info(f"Deleting campaign: uid={uid}, domain={domain}")
        return await self.get("/api/filter/del.json", params=params)
    
    async def download_filter(
        self,
        uid: Optional[int] = None,
        domain: Optional[str] = None
    ) -> Dict[str, Any]:
    
        params = {}
        if uid:
            params['uid'] = uid
        if domain:
            params['domain'] = domain
        
        logger.info(f"Downloading filter: uid={uid}, domain={domain}")
        return await self.get("/api/filter/make.json", params=params)
    
    async def block_ip(
        self,
        list_id: str,
        ip: Optional[str] = None,
        size: Optional[int] = None,
        value: Optional[str] = None,
        regex: Optional[int] = None,
        type: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
    
        data = {'list': list_id}
        
        if ip:
            data['ip'] = ip
        if size:
            data['size'] = size
        if value:
            data['value'] = value
        if regex is not None:
            data['regex'] = regex
        if type:
            data['type'] = type
        if comment:
            data['comment'] = comment
        
        logger.info(f"Blocking IP/header: {data}")
        return await self.post("/api/filter/block.json", data=data)
    
    async def send_mini_postback(
        self,
        uid: int,
        status: str,
        payout: Optional[float] = None
    ) -> Dict[str, Any]:
        data = {
            'uid': uid,
            'status': status
        }
        
        if payout is not None:
            data['payout'] = payout
        
        logger.info(f"Sending mini-tracker postback: campaign={uid}, status={status}")
        return await self.post("/api/filter/postback.json", data=data)
    
    async def check_visit(
        self,
        user_id: str,
        key: str,
        site_id: int,
        server_data: Dict[str, Any]
    ) -> Dict[str, Any]:
    
        endpoint = f"/fltr/{user_id}-{key}-{site_id}"
        
        logger.info(f"Checking visit for site {site_id}")
        return await self.post(endpoint, data=server_data)
    
    def parse_campaigns_list(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not self.check_response(response):
            return []
        
        if isinstance(response, list):
            return response
        
        return []
    
    def get_campaign_status_text(self, mode: int) -> str:
    
        modes = {
            0: "🟢 Автоматический (фильтр включен)",
            1: "⏸️ Пауза (всегда показывать dummy)",
            2: "🔴 Отключен (всегда показывать target)",
            3: "🔧 Обучение (dummy, сохранять данные)",
            4: "🔧 Обучение (target, сохранять данные)"
        }
        return modes.get(mode, f"Режим {mode}")
    
    def format_campaign_info(self, campaign: Dict[str, Any]) -> str:
    
        lines = []
        lines.append(f"<b>🔍 Кампания: {campaign.get('domain', 'N/A')}</b>")
        lines.append(f"ID: <code>{campaign.get('id', 'N/A')}</code>")
        lines.append(f"Режим: {self.get_campaign_status_text(campaign.get('mode', 0))}")
        lines.append("")
        
        geo = campaign.get('geo', [])
        if geo:
            lines.append(f"🌍 Страны: {', '.join(geo).upper()}")
        
        stats = campaign.get('stats', {})
        if stats:
            lines.append("")
            lines.append("<b>📊 Статистика:</b>")
            lines.append(f"Кликов: {stats.get('click', 0)}")
            lines.append(f"Целевых: {stats.get('black', 0)} | Заблокированных: {stats.get('white', 0)}")
            lines.append(f"Лидов: {stats.get('leads', 0)}")
            lines.append(f"Одобрено: {stats.get('approve', 0)} | Отклонено: {stats.get('cancel', 0)}")
            lines.append(f"💰 Заработок: ${stats.get('cash', 0):.2f}")
            lines.append(f"CR: {stats.get('cr', 0):.2f}% | EPC: ${stats.get('epc', 0):.2f}")
        
        return "\n".join(lines)
