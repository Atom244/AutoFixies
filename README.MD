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

Для production-развёртывания используйте отдельный файл
`compose.production.yaml`: он запускает PostgreSQL и подключает приложение к
существующей сети Traefik `web`. Локальный `compose.yaml` остаётся на SQLite и
Mailpit и не меняет локальный volume при настройке production.

## Production на VPS через Traefik

Production Compose публикует приложение по адресу
<https://autofixes.atomdiv.me> через Traefik; порт приложения напрямую наружу
не открывается. PostgreSQL хранит данные в отдельном Docker volume
`autofixies_postgres_data`. Команды обновления не удаляют этот volume.

Перед первым запуском подготовьте VPS:

- Docker Engine и Docker Compose Plugin должны быть установлены, а пользователь
  SSH — иметь право запускать Docker.
- Существующий Traefik должен быть подключён к внешней Docker-сети `web` и
  слушать entrypoint `https`; имя certresolver по умолчанию — `letsEncrypt`.
  Имена entrypoint и resolver в `.env.production` должны совпадать с именами
  на сервере Traefik точно, включая регистр: при других именах задайте
  `TRAEFIK_ENTRYPOINT` и `TRAEFIK_CERT_RESOLVER` соответственно.
- DNS-запись `A` для `autofixes.atomdiv.me` должна указывать на VPS; входящие
  порты `80` и `443` должны быть доступны Traefik.
- Создайте на VPS каталог для приложения и файл `.env.production` из
  `.env.production.example`. Задайте случайные значения `SECRET_KEY`,
  `POSTGRES_PASSWORD` и `ADMIN_PASSWORD`; для пароля PostgreSQL используйте
  URL-safe значение, например вывод `python -c "import secrets;
  print(secrets.token_urlsafe(32))"`. Не сохраняйте этот файл в Git.

GitHub Actions выполняет только CI-проверки при pull request и push в `main`:
устанавливает Python-зависимости, запускает unit-тесты и проверяет production
Compose-конфигурацию. Он не подключается к VPS и ничего не развёртывает;
SSH-ключи и Actions secrets для деплоя не нужны.

### Первый запуск вручную

Подключитесь к VPS пользователем, который может запускать Docker Compose, и
клонируйте репозиторий в отдельный каталог:

```console
sudo mkdir -p /opt/autofixies
sudo chown "$USER":"$USER" /opt/autofixies
git clone https://github.com/Atom244/AutoFixies.git /opt/autofixies
cd /opt/autofixies
cp .env.production.example .env.production
nano .env.production
```

Заполните в `.env.production` реальные случайные значения `SECRET_KEY`,
`POSTGRES_PASSWORD` и `ADMIN_PASSWORD`. Проверьте имена Traefik entrypoint и
certresolver. Файл `.env.production` исключён из Git; не добавляйте его в
репозиторий и не отправляйте кому-либо.

Проверьте конфигурацию и запустите приложение:

```console
docker compose --env-file .env.production --project-name autofixies -f compose.production.yaml config --quiet
docker compose --env-file .env.production --project-name autofixies -f compose.production.yaml up --build --detach
docker compose --project-name autofixies -f compose.production.yaml ps
docker compose --project-name autofixies -f compose.production.yaml logs -f app
```

После запуска откройте <https://autofixes.atomdiv.me>. При первом старте
Compose дождётся готовности PostgreSQL; команда контейнера приложения применит
миграции Alembic и создаст администратора из переменных окружения.

### Ручное обновление после изменений в `main`

Когда нужные изменения уже попали в `main`, выполните на VPS:

```console
cd /opt/autofixies
git pull --ff-only origin main
docker compose --env-file .env.production --project-name autofixies -f compose.production.yaml up --build --detach
```

`git pull --ff-only` не создаёт merge-коммитов и остановится, если локальная
ветка расходится с `origin/main`. Compose пересоберёт/обновит приложение,
сохранит настройки `.env.production` и данные PostgreSQL в отдельном volume.
Не используйте `docker compose down -v`: флаг `-v` удаляет volumes вместе с
данными БД.

Production Compose начинает с PostgreSQL и автоматически применяет
существующие Alembic-миграции. Он не импортирует данные из SQLite:
локальная база и volume `autofixes_data` остаются нетронутыми, а PostgreSQL
использует новый отдельный volume. Если на VPS уже есть нужные данные в
SQLite, сначала создайте и проверьте резервную копию и отдельно спланируйте
перенос данных; не переключайте конфигурацию БД, пока перенос не проверен.
Настройте регулярные резервные копии PostgreSQL до использования сайта с
ценными данными.

Письма в production по умолчанию выключены. Для отправки уведомлений задайте
параметры реального SMTP-провайдера в `.env.production` (`MAIL_ENABLED=true`,
`MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM` и
TLS-настройки), затем перезапустите Compose. Mailpit остаётся только в
локальном Compose.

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
