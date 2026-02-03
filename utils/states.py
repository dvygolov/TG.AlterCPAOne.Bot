# by ment0r_tg

from aiogram.fsm.state import State, StatesGroup

class CreateCampaignStates(StatesGroup):

    domain = State()
    mode = State()
    geo = State()
    black_url = State()
    white_url = State()
    filters = State()
    confirm = State()

class EditCampaignStates(StatesGroup):

    select_field = State()
    new_value = State()
    confirm = State()

class PostbackStates(StatesGroup):

    click_id = State()
    status = State()
    price = State()
    confirm = State()

class ImportSpendStates(StatesGroup):

    period_type = State()
    period_from = State()
    period_to = State()
    flow = State()
    cost_type = State()
    cost_value = State()
    currency = State()
    confirm = State()

class CustomStatsStates(StatesGroup):

    from_date = State()
    to_date = State()
    grouping = State()
    filters = State()
    confirm = State()

class BlockIPStates(StatesGroup):

    list_id = State()
    ip_or_header = State()
    ip_value = State()
    subnet_size = State()
    header_type = State()
    header_value = State()
    comment = State()
    confirm = State()

class AddUserStates(StatesGroup):

    user_id = State()
    role = State()
    custom_permissions = State()
    confirm = State()

class CheckVisitStates(StatesGroup):

    campaign_id = State()
    server_data = State()
    confirm = State()
