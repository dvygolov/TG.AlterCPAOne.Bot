# by ment0r_tg

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from loguru import logger

from ..database.models import User
from ..database import get_db
from ..config import Emoji, Permissions
from ..api import FilterAPI
from ..services.automation import AutomationService
from ..keyboards.inline import get_back_button
from ..utils.formatters import format_success_message, format_error_message
from ..utils.states import AutomationStates
from ..middlewares.role import require_permission
from ..config import load_config

router = Router(name="automation")

def get_automation_service() -> AutomationService:
    db = get_db()
    config = load_config()
    filter_api = FilterAPI(config.altercpa.api_token)
    return AutomationService(db, filter_api)

@router.callback_query(F.data == "automation:list")
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def list_automation_rules(callback: CallbackQuery, user: User):
    service = get_automation_service()
    
    try:
        rules = await service.list_rules(user_id=user.telegram_id)
        
        if not rules:
            text = (
                f"<blockquote>🤖 <b>Правила автоматизации</b></blockquote>\n\n"
                f"У тебя пока нет правил автоматизации.\n\n"
                f"Создай правило для автоматической блокировки или изменения режимов кампаний."
            )
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(text="➕ Создать правило", callback_data="automation:create_rule")
            builder.button(text="◀️ Назад", callback_data="menu:main")
            builder.adjust(1)
            
            await callback.message.edit_text(
                text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
        else:
            lines = [f"<blockquote>🤖 <b>Правила автоматизации ({len(rules)})</b></blockquote>\n"]
            
            for rule in rules[:10]:
                status = "✅" if rule.enabled else "❌"
                operator_escaped = (rule.condition_operator or "").replace("<", "&lt;").replace(">", "&gt;")
                lines.append(
                    f"{status} <b>{rule.name}</b>\n"
                    f"   Условие: {rule.condition_metric} {operator_escaped} {rule.condition_value}\n"
                    f"   Действие: {rule.action_type}\n"
                )
            
            text = "\n".join(lines)
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(text="➕ Создать правило", callback_data="automation:create_rule")
            builder.button(text="◀️ Назад", callback_data="menu:main")
            builder.adjust(1)
            
            await callback.message.edit_text(
                text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
        
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error listing automation rules: {e}")
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)

@router.callback_query(F.data == "automation:create_rule")
@require_permission(Permissions.VIEW_CAMPAIGNS)
async def start_create_rule(callback: CallbackQuery, user: User, state: FSMContext):
    await state.set_state(AutomationStates.rule_name)
    
    text = (
        f"<blockquote>🤖 <b>Создание правила</b></blockquote>\n\n"
        f"Введи название правила:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button("automation:list"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AutomationStates.rule_name)
async def process_rule_name(message: Message, state: FSMContext, user: User):
    rule_name = message.text.strip()
    
    if len(rule_name) < 3:
        await message.answer("Название должно быть не менее 3 символов")
        return
    
    await state.update_data(rule_name=rule_name)
    await state.set_state(AutomationStates.condition_metric)
    
    text = (
        f"<blockquote>🤖 <b>Создание правила</b></blockquote>\n\n"
        f"Название: <b>{rule_name}</b>\n\n"
        f"Выбери метрику для условия:\n"
        f"• cr - Conversion Rate\n"
        f"• roi - ROI\n"
        f"• cv - Конверсии\n"
        f"• click - Клики\n\n"
        f"Введи название метрики:"
    )
    
    await message.answer(
        text,
        reply_markup=get_back_button("automation:list"),
        parse_mode="HTML"
    )

@router.message(AutomationStates.condition_metric)
async def process_condition_metric(message: Message, state: FSMContext, user: User):
    metric = message.text.strip().lower()
    
    valid_metrics = ["cr", "roi", "cv", "click"]
    if metric not in valid_metrics:
        metrics_display = ", ".join(valid_metrics)
        await message.answer(f"Неверная метрика. Доступны: {metrics_display}")
        return
    
    await state.update_data(condition_metric=metric)
    await state.set_state(AutomationStates.condition_value)
    
    text = (
        f"<blockquote>🤖 <b>Создание правила</b></blockquote>\n\n"
        f"Метрика: <b>{metric}</b>\n\n"
        f"Введи оператор сравнения:\n"
        f"• &lt; (меньше)\n"
        f"• &gt; (больше)\n"
        f"• &lt;= (меньше или равно)\n"
        f"• &gt;= (больше или равно)\n"
        f"• == (равно)"
    )
    
    await message.answer(
        text,
        reply_markup=get_back_button("automation:list"),
        parse_mode="HTML"
    )

@router.message(AutomationStates.condition_value)
async def process_condition_operator(message: Message, state: FSMContext, user: User):
    operator = message.text.strip()
    valid_operators = ["<", ">", "<=", ">=", "=="]
    
    if operator not in valid_operators:
        operators_display = ", ".join(valid_operators)
        await message.answer(f"Неверный оператор. Доступны: {operators_display}")
        return
    
    await state.update_data(condition_operator=operator)
    await state.set_state(AutomationStates.action_type)
    
    data = await state.get_data()
    metric = data.get("condition_metric")
    
    operator_escaped = operator.replace("<", "&lt;").replace(">", "&gt;")
    text = (
        f"<blockquote>🤖 <b>Создание правила</b></blockquote>\n\n"
        f"Условие: <b>{metric} {operator_escaped} ?</b>\n\n"
        f"Введи пороговое значение (число):"
    )
    
    await message.answer(
        text,
        reply_markup=get_back_button("automation:list"),
        parse_mode="HTML"
    )

@router.message(AutomationStates.action_type)
async def process_action_type(message: Message, state: FSMContext, user: User):
    action_text = message.text.strip()
    
    if action_text in ["block_ip", "change_mode"]:
        await finalize_rule(message, state, user)
        return
    
    try:
        threshold_value = float(action_text)
        
        await state.update_data(condition_value=threshold_value)
        
        data = await state.get_data()
        metric = data.get("condition_metric")
        operator = data.get("condition_operator")
        
        operator_escaped = operator.replace("<", "&lt;").replace(">", "&gt;")
        text = (
            f"<blockquote>🤖 <b>Создание правила</b></blockquote>\n\n"
            f"Условие: <b>{metric} {operator_escaped} {threshold_value}</b>\n\n"
            f"Выбери действие:\n"
            f"• block_ip - Автоматическая блокировка\n"
            f"• change_mode - Изменить режим кампании\n\n"
            f"Введи тип действия:"
        )
        
        await message.answer(
            text,
            reply_markup=get_back_button("automation:list"),
            parse_mode="HTML"
        )
        
    except ValueError:
        await message.answer("Введи корректное число для порога или тип действия (block_ip/change_mode)")

async def finalize_rule(message: Message, state: FSMContext, user: User):
    action_type = message.text.strip()
    data = await state.get_data()
    
    rule_name = data.get("rule_name")
    condition_metric = data.get("condition_metric")
    condition_operator = data.get("condition_operator")
    condition_value = data.get("condition_value")
    
    if not all([rule_name, condition_metric, condition_operator, condition_value is not None]):
        await message.answer("Не все данные заполнены. Начни заново.")
        await state.clear()
        return
    
    service = get_automation_service()
    
    try:
        rule = await service.create_auto_block_rule(
            name=rule_name,
            user_id=user.telegram_id,
            campaign_id=None,
            metric=condition_metric,
            operator=condition_operator,
            threshold=condition_value
        )
        
        operator_escaped = condition_operator.replace("<", "&lt;").replace(">", "&gt;")
        text = format_success_message(
            f"Правило создано!\n\n"
            f"Название: <b>{rule_name}</b>\n"
            f"Условие: {condition_metric} {operator_escaped} {condition_value}\n"
            f"Действие: {action_type}"
        )
        
        await message.answer(
            text,
            reply_markup=get_back_button("automation:list"),
            parse_mode="HTML"
        )
        
        await state.clear()
        
    except Exception as e:
        logger.error(f"Error creating rule: {e}")
        await message.answer(
            format_error_message(f"Ошибка создания правила: {str(e)}"),
            parse_mode="HTML"
        )
