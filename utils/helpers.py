# by ment0r_tg

from typing import Optional, Union, List
from datetime import datetime, timedelta
import re

def parse_date(date_str: str) -> Optional[str]:

    patterns = [
        (r'^\d{4}-\d{2}-\d{2}$', '%Y-%m-%d'),
        (r'^\d{2}\.\d{2}\.\d{4}$', '%d.%m.%Y'),
        (r'^\d{2}/\d{2}/\d{4}$', '%d/%m/%Y'),
    ]
    
    for pattern, date_format in patterns:
        if re.match(pattern, date_str):
            try:
                dt = datetime.strptime(date_str, date_format)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue
    
    return None

def format_currency(amount: Union[int, float], currency: str = "USD") -> str:

    symbols = {
        'USD': '$',
        'EUR': '€',
        'RUB': '₽',
        'GBP': '£'
    }
    
    symbol = symbols.get(currency.upper(), currency.upper())
    
    if isinstance(amount, float):
        return f"{symbol}{amount:.2f}"
    else:
        return f"{symbol}{amount}"

def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:

    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def format_number(number: Union[int, float], decimals: int = 2) -> str:

    if isinstance(number, float):
        return f"{number:,.{decimals}f}".replace(',', ' ')
    else:
        return f"{number:,}".replace(',', ' ')

def format_percentage(value: Union[int, float], decimals: int = 2) -> str:

    return f"{value:.{decimals}f}%"

def escape_html(text: str) -> str:

    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&#x27;'))

def get_relative_date(days_ago: int = 0) -> str:

    date = datetime.now() - timedelta(days=days_ago)
    return date.strftime('%Y-%m-%d')

def format_timestamp(timestamp: int, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:

    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime(format_str)

def validate_telegram_id(user_id: str) -> Optional[int]:

    try:
        uid = int(user_id)
        if uid > 0:
            return uid
    except ValueError:
        pass
    
    return None

def parse_countries(text: str) -> List[str]:

    countries = re.split(r'[,\s]+', text.strip())
    
    result = []
    for country in countries:
        country = country.strip().lower()
        if len(country) == 2 and country.isalpha():
            result.append(country)
    
    return result

def format_list_inline(items: List[str], separator: str = ", ") -> str:

    return separator.join(items)

def create_progress_bar(
    current: int,
    total: int,
    length: int = 10,
    filled: str = "█",
    empty: str = "░"
) -> str:

    if total == 0:
        return empty * length
    
    filled_length = int(length * current / total)
    empty_length = length - filled_length
    
    return filled * filled_length + empty * empty_length

def get_time_ago(timestamp: int) -> str:
    now = datetime.now()
    then = datetime.fromtimestamp(timestamp)
    diff = now - then
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return "только что"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} мин. назад"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} ч. назад"
    elif seconds < 2592000:
        days = int(seconds / 86400)
        return f"{days} д. назад"
    else:
        months = int(seconds / 2592000)
        return f"{months} мес. назад"
