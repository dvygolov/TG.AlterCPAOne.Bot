# by ment0r_tg

from aiogram.fsm.state import State, StatesGroup


class CreateCampaignStates(StatesGroup):
    domain = State()
    geo = State()
    black_url = State()
    confirm = State()


class BlockIPStates(StatesGroup):
    ip_value = State()
    header_value = State()
    comment = State()


class EditCampaignStates(StatesGroup):
    new_value = State()


class CheckVisitStates(StatesGroup):
    server_data = State()


class PostbackStates(StatesGroup):
    click_id = State()
    status = State()


class ImportSpendStates(StatesGroup):
    period_from = State()
    cost_value = State()


class CustomStatsStates(StatesGroup):
    from_date = State()
    filters = State()


class AddUserStates(StatesGroup):
    user_id = State()
    role = State()


class CreateTemplateStates(StatesGroup):
    name = State()
    description = State()


class CommentStates(StatesGroup):
    text = State()


class AutomationStates(StatesGroup):
    rule_name = State()
    condition_metric = State()
    condition_operator = State()
    condition_value = State()
    action_type = State()

class NotificationThresholdStates(StatesGroup):
    threshold_value = State()
