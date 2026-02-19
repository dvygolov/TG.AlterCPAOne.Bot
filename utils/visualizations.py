# by ment0r_tg

from typing import Dict, Any, List, Optional
from .helpers import format_currency, format_percentage, format_number, create_progress_bar


def format_progress_bar_html(current: int, total: int, length: int = 20) -> str:
    filled = int(length * current / total) if total > 0 else 0
    empty = length - filled
    return "█" * filled + "░" * empty


def format_metric_with_indicator(value: float, threshold: float = 0, is_percentage: bool = False) -> str:
    if is_percentage:
        formatted = format_percentage(value)
    else:
        formatted = format_currency(value) if value < 1000 else format_number(value, 0)
    
    if value >= threshold:
        emoji = "🟢"
    elif value >= threshold * 0.5:
        emoji = "🟡"
    else:
        emoji = "🔴"
    
    return f"{emoji} {formatted}"


def format_table_row(label: str, value: Any, align: str = "left") -> str:
    if isinstance(value, (int, float)):
        if value < 1:
            formatted = format_percentage(value * 100) if value < 1 else format_number(value, 2)
        else:
            formatted = format_number(value, 2) if isinstance(value, float) else format_number(value, 0)
    else:
        formatted = str(value)
    
    padding = " " * (25 - len(label))
    return f"<code>{label}{padding}</code> {formatted}"


def format_stats_table(stats: Dict[str, Any], title: str = "Статистика") -> str:
    lines = []
    lines.append(f"<b>{title}</b>")
    lines.append("")
    lines.append("┌" + "─" * 38 + "┐")
    
    click = stats.get('click', 0)
    unique = stats.get('unique', 0)
    lines.append(f"│ {format_table_row('Клики:', click)} │")
    lines.append(f"│ {format_table_row('Уникальные:', unique)} │")
    
    lines.append("├" + "─" * 38 + "┤")
    
    cv = stats.get('cv', 0)
    ca = stats.get('ca', 0)
    cc = stats.get('cc', 0)
    lines.append(f"│ {format_table_row('Лиды (всего):', cv)} │")
    lines.append(f"│ {format_table_row('Одобрено:', ca)} │")
    lines.append(f"│ {format_table_row('Отклонено:', cc)} │")
    
    lines.append("├" + "─" * 38 + "┤")
    
    mt = stats.get('mt', 0)
    spend = stats.get('spend', 0)
    profit = stats.get('profit', 0)
    roi = stats.get('roi', 0)
    
    lines.append(f"│ {format_table_row('Доход:', mt)} │")
    lines.append(f"│ {format_table_row('Расход:', spend)} │")
    lines.append(f"│ {format_table_row('Профит:', profit)} │")
    lines.append(f"│ {format_table_row('ROI:', roi)} │")
    
    lines.append("└" + "─" * 38 + "┘")
    
    return "\n".join(lines)


def format_comparison_table(
    current: Dict[str, Any],
    previous: Dict[str, Any],
    metrics: List[str]
) -> str:
    lines = []
    lines.append("<b>📊 Сравнение периодов</b>")
    lines.append("")
    lines.append("┌──────────────┬──────────────┬──────────────┬──────────────┐")
    lines.append("│ Метрика      │ Текущий      │ Предыдущий   │ Изменение    │")
    lines.append("├──────────────┼──────────────┼──────────────┼──────────────┤")
    
    for metric in metrics:
        curr_val = current.get(metric, 0)
        prev_val = previous.get(metric, 0)
        
        if prev_val != 0:
            change = ((curr_val - prev_val) / prev_val) * 100
            change_str = f"{change:+.1f}%"
            change_emoji = "📈" if change > 0 else "📉" if change < 0 else "➡️"
        else:
            change_str = "N/A"
            change_emoji = "➡️"
        
        metric_name = metric[:12].ljust(12)
        curr_str = str(format_number(curr_val, 2))[:12].ljust(12)
        prev_str = str(format_number(prev_val, 2))[:12].ljust(12)
        change_display = f"{change_emoji} {change_str}"[:12].ljust(12)
        
        lines.append(f"│ {metric_name} │ {curr_str} │ {prev_str} │ {change_display} │")
    
    lines.append("└──────────────┴──────────────┴──────────────┴──────────────┘")
    
    return "\n".join(lines)


def format_metric_card(label: str, value: Any, icon: str = "📊", trend: Optional[float] = None) -> str:
    if isinstance(value, float):
        if value < 1:
            formatted = format_percentage(value * 100)
        else:
            formatted = format_currency(value) if value < 1000 else format_number(value, 2)
    else:
        formatted = format_number(value, 0)
    
    trend_str = ""
    if trend is not None:
        if trend > 0:
            trend_str = f" 📈 +{trend:.1f}%"
        elif trend < 0:
            trend_str = f" 📉 {trend:.1f}%"
        else:
            trend_str = " ➡️ 0%"
    
    return f"{icon} <b>{label}</b>\n<code>{formatted}</code>{trend_str}"


def format_dashboard_summary(stats: Dict[str, Any]) -> str:
    lines = []
    lines.append("<blockquote>📊 <b>Дашборд</b></blockquote>")
    lines.append("")
    
    click = stats.get('click', 0)
    unique = stats.get('unique', 0)
    cr = stats.get('cr', 0)
    roi = stats.get('roi', 0)
    profit = stats.get('profit', 0)
    
    lines.append(format_metric_card("Клики", click, "🖱"))
    lines.append("")
    lines.append(format_metric_card("Уникальные", unique, "👤"))
    lines.append("")
    lines.append(format_metric_card("CR", cr, "📈"))
    lines.append("")
    lines.append(format_metric_card("ROI", roi, "💰"))
    lines.append("")
    lines.append(format_metric_card("Профит", profit, "💵"))
    
    return "\n".join(lines)
