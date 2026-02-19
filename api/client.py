# by ment0r_tg

import asyncio
from typing import Optional, Dict, Any, Union
import aiohttp
from loguru import logger

class AlterCPAClient:

    
    def __init__(self, api_token: str, base_url: str = "https://www.altercpa.one"):
    
        self.api_token = api_token
        self.base_url = base_url
        self._session: Optional[aiohttp.ClientSession] = None
        
    async def get_session(self) -> aiohttp.ClientSession:
    
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def close(self) -> None:
    
        if self._session and not self._session.closed:
            await self._session.close()
            logger.debug("HTTP session closed")
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        retry_count: int = 3,
        retry_delay: float = 1.0
    ) -> Dict[str, Any]:
    
        session = await self.get_session()
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        if 'id' not in params and 'id=' not in endpoint:
            params['id'] = self.api_token
        if 'key' not in params and 'key=' not in endpoint:
            params['key'] = self.api_token
        
        last_exception = None
        
        for attempt in range(retry_count):
            try:
                logger.debug(f"API request: {method} {url} (attempt {attempt + 1}/{retry_count})")
                
                async with session.request(
                    method=method,
                    url=url,
                    params=params,
                    data=data,
                    json=json_data,
                    headers={"Content-Type": "application/json"} if json_data else None
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"API error {response.status}: {error_text}")
                        raise Exception(f"HTTP {response.status}: {error_text}")
                    
                    try:
                        result = await response.json()
                        
                        if isinstance(result, dict):
                            logger.debug(f"API response (dict): {result.get('status', 'unknown')}")
                        elif isinstance(result, list):
                            logger.debug(f"API response (list): {len(result)} items")
                        else:
                            logger.debug(f"API response (other): {type(result)}")
                        
                        return result
                    except aiohttp.ContentTypeError:
                        text = await response.text()
                        return {"status": "ok", "data": text}
            
            except asyncio.TimeoutError as e:
                last_exception = e
                logger.warning(f"Request timeout (attempt {attempt + 1}/{retry_count})")
            except aiohttp.ClientError as e:
                last_exception = e
                logger.warning(f"Client error: {e} (attempt {attempt + 1}/{retry_count})")
            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error: {e}")
                raise
            
            if attempt < retry_count - 1:
                await asyncio.sleep(retry_delay * (attempt + 1))
        
        logger.error(f"All {retry_count} attempts failed for {method} {url}")
        raise last_exception
    
    async def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
    
        return await self._request("GET", endpoint, params=params)
    
    async def post(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
    
        return await self._request("POST", endpoint, params=params, data=data, json_data=json_data)
    
    def check_response(self, response: Any) -> bool:
        if isinstance(response, list):
            return True
        
        if not isinstance(response, dict):
            logger.error(f"API returned unexpected type: {type(response)}")
            return False
        
        if response.get("status") == "error":
            error = response.get("error", "unknown")
            logger.error(f"API error: {error}")
            return False
        
        return True
    
    def get_error_message(self, response: Any) -> str:
        if isinstance(response, list):
            return ""
        
        if not isinstance(response, dict):
            return f"Неверный формат: {type(response)}"
        
        if response.get("status") != "error":
            return ""
        
        error_code = response.get("error", "unknown")
        
        error_messages = {
            "access-denied": "Доступ запрещен",
            "access": "Нет доступа к ресурсу",
            "bad-request": "Некорректный запрос",
            "bad-site": "Сайт не найден",
            "no-site": "Кампания не найдена",
            "no-domain": "Домен не указан",
            "no-id": "ID не указан",
            "bad-id": "Некорректный ID",
            "bad-click": "Клик не найден",
            "bad-flow": "Флоу не найден",
            "bad-status": "Некорректный статус",
            "no-click": "ID клика не указан",
            "no-changes": "Изменения не требуются",
            "db": "Ошибка базы данных",
            "failed": "Операция не удалась",
            "empty": "Нет данных",
            "payment-required": "Требуется оплата",
            "bad-list": "Неверный ID списка",
            "bad-ip": "Неверный IP адрес",
            "bad-size": "Неверный размер подсети",
            "bad-value": "Неверное значение",
            "bad-type": "Неверный тип",
            "no-item": "Не указана группировка",
            "no-from": "Не указана дата начала",
            "no-to": "Не указана дата конца",
            "key": "Неверный или отсутствующий API-ключ. Проверь ALTERCPA_API_TOKEN в .env"
        }
        
        return error_messages.get(error_code, f"Ошибка: {error_code}")
