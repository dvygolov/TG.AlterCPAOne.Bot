# Автор бота: https://t.me/ment0r_tg

# AlterCPA One Telegram Bot

Telegram-бот на `aiogram` для работы с AlterCPA One из Telegram: фильтры, лиды, статистика/аналитика, команда, шаблоны, уведомления и автоматизация.

## Что есть в текущей версии

- Фильтры: кампании, создание, редактирование, удаление, скачивание PHP-фильтра.
- Блокировка: IP/подсети и headers (подстрока/regex).
- Проверка визита по данным запроса (`SERVER`-поля).
- Трекер: лиды, фильтр по статусам, postback, смена статуса, импорт spend/CPC.
- Статистика: периоды, 20+ группировок, фильтры, детализация, экспорт CSV.
- Аналитика: дашборд, сравнение периодов, ROI-график, график производительности кампаний.
- Шаблоны кампаний: сохранение из кампании, просмотр, применение, удаление.
- Команда: управление пользователями и ролями.
- Уведомления: настройки типов уведомлений и порогов.
- Автоматизация: список и создание правил автоматизации.

## Разделы бота

### 🔍 Фильтры
- Список кампаний и карточка кампании.
- Создание кампании (домен, GEO, target/dummy URL).
- Редактирование по категориям:
  - Основные: `domain`, `mode`, `geo`, `nogeo`.
  - Сайты: `black`, `white`, `mblack`, `mwhite`.
  - Трафик: `trash`, `proto`, `mobile`.
  - Устройства: `os`, `browser`.
  - Опции: `ignore`, `ipmain`, `lang`, `adid`.
  - Списки: `list`, `langs`, `uwl`, `ubl`, `wl`.
- Скачивание файла фильтра `filter_<id>.php`.
- Удаление кампании с подтверждением.
- Проверка визита для выбранной кампании.
- Просмотр комментариев и ответственных в карточке кампании.

### 📊 Трекер
- Список лидов (по умолчанию за 7 дней) с пагинацией.
- Фильтрация лидов по статусу: `new`, `hold`, `approve`, `cancel`, `trash`, `all`.
- Карточка лида.
- Отправка postback по `click`.
- Изменение статуса лида через postback.
- Импорт расходов:
  - `YYYY-MM-DD YYYY-MM-DD`
  - `1500 USD` (сумма) или `cpc 0.50 USD` (CPC).
- Просмотр комментариев по лиду.

### 📈 Статистика и аналитика
- Периоды: сегодня, вчера, 7 дней, 30 дней, этот месяц, прошлый месяц, свой период.
- Группировки: `date/hour/flow/way/site/filter/geo/mobile/os/browser/ip/utmd/utmu/subid/utm*/user`.
- Фильтры: `geo`, `flow`, `way`, `site`, `filter`, `mobile`, `os`, `browser`, `domain`, `utm`.
- Результаты: сводка, детализация, смена группировки.
- Экспорт: CSV.
- Аналитика: графики и дашборды (`plotly` + `kaleido`):
  - Дашборд метрик.
  - Сравнение периодов.
  - ROI-тренд.
  - Производительность кампаний.

### 📋 Шаблоны
- Сохранение шаблона из существующей кампании.
- Список шаблонов пользователя.
- Просмотр деталей шаблона.
- Применение шаблона при создании кампании.
- Удаление шаблона.

### 🔔 Уведомления
- Переключатели:
  - высокий CR лидов;
  - падение метрик;
  - лимит расходов;
  - ежедневные сводки;
  - недельные сводки.
- Настройка порогов:
  - `high_cr_threshold`;
  - `campaign_drop_threshold`;
  - `spend_limit_threshold`.

### 🤖 Автоматизация
- Просмотр правил автоматизации.
- Создание правила через пошаговую FSM-форму:
  - имя;
  - метрика (`cr`, `roi`, `cv`, `click`);
  - оператор (`<`, `>`, `<=`, `>=`, `==`);
  - порог;
  - тип действия.

### 👥 Команда и роли
- Добавление участника по Telegram ID.
- Просмотр участников, карточка участника.
- Смена роли, удаление участника.
- Роли: `owner`, `admin`, `manager`, `viewer`, `custom`.
- Проверка доступа на уровне middleware + permission decorators.

## Требования

- Python 3.10+.
- Telegram Bot API токен.
- AlterCPA One API токен.

Зависимости (актуально по `requirements.txt`):
- `aiogram>=3.10`
- `loguru`
- `python-dotenv`
- `sqlalchemy[asyncio]`
- `aiosqlite`
- `aiohttp`
- `redis>=5.0`
- `plotly>=5.18`
- `kaleido>=0.2.1`
- `pandas>=2.1`
- `openpyxl>=3.1`
- `pydantic>=2.5`
- `python-dateutil>=2.8`

## Установка

### 1) Виртуальное окружение

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
pip install -r requirements.txt
```

### 2) `.env`

Создай `.env` рядом с `config.py`:

```env
TELEGRAM_BOT_TOKEN=123456:ABC...
OWNER_ID=123456789
ALTERCPA_API_TOKEN=your_altercpa_token
DATABASE_URL=sqlite+aiosqlite:///bot.db

# Optional (есть значения по умолчанию в config.py)
LOG_LEVEL=INFO
TIMEZONE=UTC
```

### 3) Папка логов

```powershell
New-Item -ItemType Directory -Force logs | Out-Null
```

## Запуск

`main.py` и `__main__.py` используют относительные импорты, поэтому запускать нужно как модуль пакета, а не `python main.py`.

Пример:

```powershell
python -m <package_name>
```

`<package_name>` - каталог пакета, где находятся `__main__.py` и `main.py`.

При старте:
- создаются таблицы БД;
- владелец из `OWNER_ID` добавляется автоматически, если его нет;
- запускается long-polling.

## Роли и права

Роли/права описаны в `config.py` (`Roles`, `Permissions`, `ROLE_PERMISSIONS`):

- `owner`: полный доступ.
- `admin`: широкий доступ, но без owner-операций.
- `manager`: работа с кампаниями/лидами/статистикой.
- `viewer`: просмотр кампаний/лидов/статистики.
- `custom`: кастомный набор прав.

## База данных

По умолчанию SQLite: `sqlite+aiosqlite:///bot.db`.

Таблицы из текущего кода:
- `users`
- `settings`
- `comments`
- `campaign_assignments`
- `user_notification_settings`
- `campaign_templates`
- `automation_rules`
- `scheduled_tasks`

## Структура проекта

- `main.py`, `__main__.py` - запуск и lifecycle.
- `config.py` - env-конфиг, роли, permissions, сообщения.
- `api/` - клиент AlterCPA API (`filter`, `tracker`, `stats`).
- `handlers/` - роутеры разделов:
  - `start`, `admin`, `filters`, `tracker`, `stats`,
  - `analytics`, `templates`, `comments`, `assignments`,
  - `alerts`, `automation`.
- `services/` - доменная логика:
  - `templates`, `notifications`, `automation`.
- `database/` - модели и async-репозиторий.
- `middlewares/` - авторизация, роли, device detection.
- `keyboards/` - inline-клавиатуры.
- `utils/` - форматирование, графики, состояния FSM, helpers.

## Безопасность

- Не хранить в git: `.env`, токены, `bot.db`, папку `logs/`.
- `TELEGRAM_BOT_TOKEN` и `ALTERCPA_API_TOKEN` - секреты.

## Troubleshooting

- `Bot token not found in environment variables` - проверь `TELEGRAM_BOT_TOKEN`.
- `AlterCPA API token not found in environment variables` - проверь `ALTERCPA_API_TOKEN`.
- Бот не отвечает пользователю - пользователь не зарегистрирован или деактивирован.
- Ошибка логирования - проверь наличие `logs/`.

