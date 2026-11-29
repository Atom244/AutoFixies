# Autofixes

Flask-приложение для создания и отслеживания заявок на ремонт автомобилей.
Клиент создаёт заявку, работник меняет её статус, а клиент получает письмо
об изменении статуса. Для разработки используется SQLite и локальный SMTP
приёмник Mailpit: он показывает письма в браузере и не отправляет их настоящим
получателям.

## Возможности

- Регистрация и вход клиентов, работников и администраторов.
- Создание, редактирование и просмотр заявок на ремонт.
- Назначение заявок работникам и изменение статуса.
- Уведомления клиента при фактической смене статуса заявки.
- Локальная SMTP-почта Mailpit для проверки писем без внешнего почтового
  сервиса.
- Миграции БД Alembic через Flask-Migrate.

## Стек и структура

- Python 3.10+ и Flask.
- Flask-SQLAlchemy, Flask-Migrate, Flask-Login.
- SQLite — локальная база данных.
- Gunicorn — WSGI-сервер в Docker.
- Docker Compose — приложение и тестовый SMTP-приёмник Mailpit.

```text
autofix/
├── autofixes/
│   ├── app.py              # Flask-приложение, настройки и CLI
│   ├── mail.py             # SMTP-уведомления о смене статуса
│   ├── models.py           # Модели SQLAlchemy
│   ├── routes.py           # Маршруты и бизнес-логика
│   ├── templates/          # HTML-шаблоны
│   └── run.py              # Запуск для локальной разработки
├── migrations/             # Миграции Alembic
├── tests/                  # Автоматические тесты
├── compose.yaml            # Приложение + Mailpit
├── Dockerfile
└── requirements.txt
```

## Быстрый запуск через Docker Compose (рекомендуется)

### 1. Установите Docker

Установите и запустите Docker Desktop для Windows или Docker Engine и Docker
Compose Plugin для Linux/macOS. Убедитесь, что Docker запущен:

```console
docker --version
docker compose version
```

### 2. Подготовьте конфигурацию

В корне репозитория создайте `.env` из примера. В PowerShell:

```powershell
Copy-Item .env.example .env
```

В Linux/macOS:

```bash
cp .env.example .env
```

Для локальной разработки значение `SECRET_KEY` из примера допустимо. Для
публичного или производственного запуска замените его случайным секретом,
например сгенерированным командой:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Также задайте в `.env` безопасные значения `ADMIN_USERNAME`,
`ADMIN_PASSWORD` и (опционально) `ADMIN_EMAIL`. Эти переменные используются
для автоматического создания главного администратора при старте контейнера.

Не добавляйте `.env` в Git и не публикуйте секреты.

### 3. Запустите сервисы

Из корневой папки проекта:

```console
docker compose up --build -d
```

Compose соберёт образ, применит миграции и запустит приложение и Mailpit.
При успешном запуске:

- приложение: <http://localhost:5000>
- интерфейс входящих тестовых писем: <http://localhost:8025>
- SMTP для приложения: `mailpit:1025` внутри Compose-сети

Посмотреть состояние контейнеров и журнал приложения:

```console
docker compose ps
docker compose logs -f app
```

Остановить контейнеры, сохранив данные:

```console
docker compose down
```

Остановить контейнеры и удалить также базу данных:

```console
docker compose down -v
```

Последняя команда безвозвратно удаляет volume `autofixes_data` с заявками и
пользователями.

### 4. Войдите под главным администратором

Главный администратор создаётся автоматически при запуске контейнера после
миграций БД. Используются значения `ADMIN_USERNAME`, `ADMIN_PASSWORD` и
`ADMIN_EMAIL` из `.env` (если `ADMIN_EMAIL` не задан, используется
`<ADMIN_USERNAME>@autofixes.local`).

Если пользователь с тем же логином или email уже существует, повторного
создания не будет: аккаунт просто сохранится, а для существующего пользователя
при необходимости включится роль главного администратора.

## Проверка почтовых уведомлений

1. Откройте приложение и зарегистрируйте клиентский аккаунт. Укажите в email
   любой тестовый адрес — Mailpit принимает письма без доставки наружу.
2. Создайте заявку, затем назначьте её работнику или администратору и измените
   статус.
3. Откройте <http://localhost:8025>. Входящее письмо должно содержать код
   заявки, новый статус и комментарий работника, если он задан.

В Compose SMTP включён и направлен в Mailpit (`mailpit:1025`, без TLS и
аутентификации). Письма остаются локальными и доступны в UI Mailpit; никакие
настоящие адреса не получают их. Mailpit — тестовый перехватчик почты, не
почтовый провайдер и не сервер для production-доставки.

## Запуск без Docker (локальная разработка)

Требуется Python 3.10 или новее. Из корня репозитория:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

В Linux/macOS используйте `python3 -m venv venv` и `source venv/bin/activate`.
Если SMTP не настроен, уведомления выключены по умолчанию.

Чтобы локально запускать приложение и принимать почту в Mailpit через Docker,
запустите только Mailpit:

```console
docker compose up -d mailpit
```

Задайте параметры для приложения, запущенного на хосте. PowerShell:

```powershell
$env:MAIL_ENABLED = "true"
$env:MAIL_SERVER = "127.0.0.1"
$env:MAIL_PORT = "1025"
$env:MAIL_FROM = "noreply@autofixes.local"
$env:MAIL_USE_TLS = "false"
$env:MAIL_USE_SSL = "false"
python -m flask --app autofixes.app db upgrade
python -m autofixes.run
```

Linux/macOS:

```bash
export MAIL_ENABLED=true
export MAIL_SERVER=127.0.0.1
export MAIL_PORT=1025
export MAIL_FROM=noreply@autofixes.local
export MAIL_USE_TLS=false
export MAIL_USE_SSL=false
python -m flask --app autofixes.app db upgrade
python -m autofixes.run
```

Откройте <http://localhost:5000>, а для просмотра писем — <http://localhost:8025>.
Локальная SQLite-база по умолчанию хранится в `instance/autofixes.db`.

## SMTP-провайдер для реальной доставки

Mailpit предназначен только для разработки. Чтобы отправлять письма клиентам
вне локальной машины, задайте параметры настоящего SMTP-провайдера через
переменные окружения, например:

```text
MAIL_ENABLED=true
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USERNAME=учётная-запись-провайдера
MAIL_PASSWORD=секрет-провайдера
MAIL_FROM=адрес-отправителя@example.com
MAIL_USE_TLS=true
MAIL_USE_SSL=false
```

Для SMTP через implicit SSL обычно используются порт `465`, `MAIL_USE_SSL=true`
и `MAIL_USE_TLS=false`. Не используйте значения из `.env.example` в
production: задайте собственные секреты в `.env` или через переменные
окружения. При ошибке SMTP статус заявки сохраняется, а ошибка отправки
записывается в журнал приложения.

Если приложение обслуживается по HTTPS, установите
`SESSION_COOKIE_SECURE=true` в `.env`, чтобы браузер передавал сессионную cookie
только через защищённое соединение. Не включайте этот параметр при обычном
локальном HTTP-запуске: вход перестанет сохраняться в браузере.

## Миграции базы данных

При запуске контейнера миграции применяются автоматически. Для ручного
применения в Docker:

```console
docker compose exec app python -m flask --app autofixes.app db upgrade
```

При локальном запуске:

```console
python -m flask --app autofixes.app db upgrade
```

После изменения моделей создайте миграцию и проверьте её:

```console
python -m flask --app autofixes.app db migrate -m "краткое описание"
python -m flask --app autofixes.app db upgrade
```

Не удаляйте существующие миграции и не используйте `db.create_all()` для
обновления схемы.

## Тесты

Из корневой папки проекта запустите:

```console
python -m unittest discover -s tests -v
```

Тесты отправки почты используют mock SMTP и не подключаются к реальному серверу.

## Данные и резервное копирование

При запуске через Compose SQLite хранится в именованном Docker volume
`autofixes_data`, а не внутри образа. Поэтому пересборка и обновление контейнера
не удаляют пользователей и заявки. Команда `docker compose down` volume
сохраняет; `docker compose down -v` удаляет.

Для production-нагрузки следует перейти на управляемую СУБД, настроить
регулярные резервные копии, TLS/HTTPS за reverse proxy, безопасный `SECRET_KEY`
и SMTP-провайдера. Текущая конфигурация Compose предназначена для локального
запуска и демонстрации, а не для прямой публикации в интернет.

## Устранение неполадок

- **Не открывается приложение.** Проверьте `docker compose ps` и
  `docker compose logs -f app`; приложение доступно только на локальном порту
  `5000`.
- **Письмо не видно в Mailpit.** Убедитесь, что статус действительно изменился,
  Mailpit работает (`docker compose ps`), а журнал приложения не содержит
  ошибки SMTP.
- **Порт занят.** Освободите порт `5000`, `8025` или `1025` либо измените левую
  часть соответствующей записи `ports` в `compose.yaml`.
- **Нужно начать с чистой базы.** Выполните `docker compose down -v`, учитывая,
  что это удалит все сохранённые заявки и аккаунты.
