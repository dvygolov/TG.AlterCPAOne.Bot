# Автор бота: https://t.me/ment0r_tg

# AlterCPA One Telegram Bot

Telegram-бот (aiogram) для управления **AlterCPA One** прямо из Telegram: кампании фильтрации, блокировки, лиды/постбеки, импорт расходов, статистика и командный доступ по ролям.

## Кратко

- Управление кампанией фильтрации AlterCPA One: список, создание, редактирование полей, удаление, скачивание `index.php` (PHP-фильтр).
- Блокировка трафика: IP/подсеть или Header (подстрока/regex) через AlterCPA One API.
- Трекер: просмотр лидов, фильтр по статусу, отправка postback, смена статуса лида, импорт spend/CPC.
- Статистика: периоды (сегодня/вчера/7/30/месяц/свой), 20+ группировок, фильтры (geo/flow/os/browser/…), детализация, экспорт в CSV.
- Команда: список участников, добавление по Telegram ID, роли (Owner/Admin/Manager/Viewer), смена роли, удаление.
- Доступ только для зарегистрированных пользователей (владелец авто-регистрируется по `OWNER_ID`).

## Возможности

### 🔍 Фильтры трафика (AlterCPA One Filter)
- Просмотр списка кампаний и карточки кампании.
- Создание кампании (домен + GEO + target/dummy URL).
- Редактирование кампании по категориям:
  - Базовые поля: домен, GEO/NoGEO, режим, языки, мусорные визиты и т.д.
  - Сайты: target/dummy URL, режимы отображения target/dummy.
  - Трафик: IPv4/IPv6 (proto), тип трафика (desktop/mobile/…).
  - Устройства: мультиселект ОС и браузеров.
  - Опции: переключатели (например `ignore`, `ipmain`, `lang`, `adid`).
  - Списки: фильтры, URL whitelist/blacklist, IP whitelist.
- Скачивание PHP-фильтра (как файл `filter_<id>.php`).
- Удаление кампании (с подтверждением).
- Проверка визита (эмуляция запроса на API кампании по IP/User-Agent).

### 📊 Трекер лидов (AlterCPA One Tracker)
- Список лидов (по умолчанию за последние 7 дней) + пагинация.
- Фильтрация лидов по статусу (`new/hold/approve/cancel/trash/all`).
- Карточка лида: основные поля (status, click, flow, geo, price, контакты, UTM).
- Отправка postback по `click` (статус + опционально цена).
- Изменение статуса лида (через постбек по `click`).
- Импорт расходов:
  - Период `YYYY-MM-DD YYYY-MM-DD`
  - Сумма (`1500 USD`) или CPC (`cpc 0.50 USD`)

### 📈 Статистика (AlterCPA One Stats)
- Периоды: сегодня, вчера, 7 дней, 30 дней, этот месяц, прошлый месяц, свой период.
- Группировки (в коде есть 20+): `date/hour/flow/way/site/filter/geo/mobile/os/browser/ip/subid/utm*/user` и др.
- Фильтры статистики: geo/flow/way/site/filter/mobile/os/browser/domain/utm.
- Результаты: сводка + детализация, отдельный экран “Детальная таблица”.
- Экспорт результатов в CSV (файл отправляется в чат).

### 👥 Команда и доступ
- Пользователь должен быть в базе (иначе бот не пускает).
- Владелец (Owner) авто-регистрируется на старте по `OWNER_ID`.
- Роли: `owner`, `admin`, `manager`, `viewer` (+ `custom` зарезервирована).
- Управление командой в боте: список, добавление по Telegram ID, смена роли, удаление.
- Права доступа привязаны к роли (см. `config.py`).

## Требования

- Python 3.11+ (рекомендуется 3.12)
- Доступ к:
  - Telegram Bot API (токен от @BotFather)
  - AlterCPA One API (токен `id`)

## Установка

### 1) Подготовь окружение

PowerShell (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install aiogram aiohttp loguru sqlalchemy aiosqlite python-dotenv
```

Linux/macOS (bash/zsh):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
pip install aiogram aiohttp loguru sqlalchemy aiosqlite python-dotenv
```

### 2) Настрой переменные окружения

Проект читает `.env` (через `python-dotenv`) и/или переменные окружения ОС.

Создай файл `.env` рядом с `config.py` со следующим содержимым:

```env
# Telegram
TELEGRAM_BOT_TOKEN=123456:ABCDEF
OWNER_ID=123456789

# AlterCPA
ALTERCPA_API_TOKEN=YOUR_ALTERCPA_ID_TOKEN

# Database (по умолчанию sqlite рядом с процессом)
DATABASE_URL=sqlite+aiosqlite:///bot.db

# App
LOG_LEVEL=INFO
TIMEZONE=UTC
```

### 3) Подготовь папку логов

По умолчанию бот пишет файл логов в `logs/` (см. `main.py`). Создай папку вручную:

```powershell
New-Item -ItemType Directory -Force logs | Out-Null
```

## Запуск

Важно: `main.py` использует относительные импорты (`from .config import ...`), поэтому корректный запуск — **как модуль пакета**.

1) Перейди в **родительскую** папку, где лежит каталог `AlterCPABot/`.
2) Запусти:

```powershell
python -m AlterCPABot.main
```

После старта:
- создаются таблицы БД;
- владелец (`OWNER_ID`) добавляется в БД (если его ещё нет);
- бот начинает long-polling.

## Использование (UX)

- `/start` — приветствие и главное меню.
- Меню зависит от прав пользователя: разделы скрываются, если нет разрешения.

### Быстрые сценарии

- **Добавить участника:** `Команда → Добавить → Telegram ID → выбрать роль`.
- **Создать кампанию:** `Фильтры → Создать → домен → GEO → target/dummy → подтвердить`.
- **Скачать PHP-фильтр:** `Фильтры → Мои кампании → кампания → Скачать фильтр`.
- **Заблокировать IP или header:** `Фильтры → Блокировка → выбрать тип → параметры → подтвердить`.
- **Отправить postback:** `Трекер → Postback → click id → "status price"`.
- **Импорт расходов:** `Трекер → Расходы → период → сумма/валюта (или cpc)`.
- **Статистика:** `Статистика → период → группировка → (опц.) фильтры → экспорт/детали`.

## Роли и права

Роли и список прав заданы в `config.py` (см. `Roles`, `Permissions`, `ROLE_PERMISSIONS`).

Кратко:
- **Owner**: все права, включая управление командой.
- **Admin**: почти все функции, кроме “полного владельца” (owner-only логика в коде).
- **Manager**: работа с кампаниями/лидами/статистикой без управления командой.
- **Viewer**: только просмотр (кампании/лиды/статистика).

## Данные и хранение

- По умолчанию используется SQLite (`DATABASE_URL=sqlite+aiosqlite:///bot.db`).
- Таблицы: `users`, `settings`.
- Пользователи хранят роль и список прав (JSON-строка).

## Структура проекта

- `main.py` — запуск бота, регистрация роутеров, логирование, polling.
- `config.py` — конфиг (env), роли/права, тексты/эмодзи.
- `api/` — клиент AlterCPA One API (`FilterAPI`, `TrackerAPI`, `StatsAPI`).
- `handlers/` — обработчики разделов (start/admin/filters/tracker/stats).
- `keyboards/` — inline-клавиатуры для меню и действий.
- `middlewares/` — авторизация (проверка пользователя в БД) и RBAC-декораторы.
- `database/` — SQLAlchemy-модели и async-репозиторий.
- `utils/` — форматтеры, FSM-состояния, helpers.

## Безопасность

- Не коммить `.env`, токены и `bot.db` в репозиторий.
- `ALTERCPA_API_TOKEN` и `TELEGRAM_BOT_TOKEN` считаются секретами.

## Troubleshooting

- **“Bot token not found …”** — не задан `TELEGRAM_BOT_TOKEN`.
- **“AlterCPA One API token not found …”** — не задан `ALTERCPA_API_TOKEN`.
- **Бот не отвечает пользователю** — пользователь не добавлен в БД (добавь через Owner/Admin в разделе `Команда`).
- **Ошибка записи логов** — нет папки `logs/` (создай её).

