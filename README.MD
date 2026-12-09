# AutoFixes

[![Tests](https://github.com/Atom244/AutoFixies/actions/workflows/tests.yml/badge.svg)](https://github.com/Atom244/AutoFixies/actions/workflows/tests.yml)

Веб-приложение автосервиса: клиенты создают заявки на ремонт, сотрудники
обрабатывают их, а администратор управляет пользователями и сервисными
центрами. При изменении статуса клиенту отправляется уведомление.

**Стек:** Python 3.10+, Flask, SQLite (локально) / PostgreSQL (production),
Docker Compose.

## Структура базы данных

Локальная и production-базы имеют одинаковую схему: SQLite используется для
разработки, PostgreSQL — на сервере. Ниже показаны таблицы и связи из моделей
приложения:

```mermaid
erDiagram
    USER {
        int id PK
        string username UK
        string email UK
        string password_hash
        string role "client, worker, admin, superadmin"
        boolean is_active
    }

    CAR {
        int id PK
        string model_name
        string vin
        text problem_description
        string service_address
        string job_code UK
        string status "new, assigned, in_progress, completed, cancelled"
        text worker_comment "nullable"
        int assigned_worker_id FK "nullable -> USER.id"
        int client_id FK "nullable -> USER.id"
        datetime created_at
        datetime updated_at
    }

    SERVICECENTRES {
        int id PK
        string name
        string address
        string phone_number
    }

    USER ||--o{ CAR : "client_id (клиент)"
    USER ||--o{ CAR : "assigned_worker_id (исполнитель)"
```

## Быстрый запуск

Нужен установленный и запущенный Docker Desktop (Windows/macOS) или Docker
Engine с Docker Compose (Linux). Если установлен GNU Make, из корня проекта
запустите:

```console
make up
```

Без Make выполните ту же команду напрямую:

```console
docker compose up --build -d
```

Compose соберёт и запустит приложение с базой данных и Mailpit. Миграции и
создание администратора выполняются автоматически.

- Приложение: <http://localhost:5000>
- Просмотр тестовых писем: <http://localhost:8025>
- Вход администратора по умолчанию: `admin` / `admin123456`

Учётные данные по умолчанию предназначены только для локального запуска.
Перед публикацией приложения задайте собственные `SECRET_KEY`,
`ADMIN_USERNAME` и `ADMIN_PASSWORD` в `.env` (создайте его копированием
`.env.example`). Не публикуйте `.env`.

Полезные команды Make:

```console
make help
make ps
make logs
make down
```

`make down` останавливает сервисы, но сохраняет данные. Удалить контейнеры и
базу данных вручную можно командой `docker compose down -v` — она безвозвратно
удалит volume `autofixes_data`.

Письма в локальном режиме перехватываются Mailpit и не отправляются настоящим
получателям. Данные приложения сохраняются в Docker volume `autofixes_data`.

## Локальная разработка без Docker

Требуется Python 3.10 или новее. Создайте и активируйте виртуальное окружение,
установите зависимости, примените миграции и запустите приложение:

```console
python -m venv venv
```

Windows:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app autofixes.app db upgrade
python -m autofixes.run
```

Linux/macOS: вместо команды активации Windows используйте
`source venv/bin/activate`; остальные команды те же. Приложение будет доступно
на <http://localhost:5000>. Без настроек SMTP почтовые уведомления выключены.

## Тесты

После активации виртуального окружения и установки зависимостей тесты можно
запустить через Make или напрямую:

```console
make test
# или
python -m unittest discover -s tests -v
```

## Production

`compose.production.yaml` запускает приложение с PostgreSQL и рассчитан на VPS
с уже настроенным Traefik и внешней Docker-сетью `web`. Traefik должен принимать
трафик на entrypoints `web` (80) и `https` (443), иметь настроенный ACME
resolver `letsEncrypt` и доступ к портам 80/443 снаружи. Имена entrypoint и
resolver должны точно совпадать с именами в конфигурации Traefik, включая
регистр. DNS-запись
`autofixes.atomdiv.me` должна указывать на VPS. HTTP автоматически
перенаправляется на HTTPS; сертификат Let's Encrypt выпускает Traefik.
Перед запуском создайте
`.env.production` на основе `.env.production.example` и задайте уникальные
`SECRET_KEY`, `POSTGRES_PASSWORD` и `ADMIN_PASSWORD`. Запустите через Make:

```console
make prod-up
```

Production-конфигурация не предназначена для запуска «из коробки»: необходимы
DNS-запись домена, настроенный Traefik и подготовленная сеть `web`.
`start_period`/`interval` в healthcheck задают только проверки готовности, а не
искусственную паузу перед запуском. Приложение ждёт, пока PostgreSQL станет
готов, чтобы не запускаться с недоступной базой. Не используйте
`docker compose down -v` на сервере — команда удалит базу данных.
Без Make ту же команду можно выполнить напрямую:

```console
docker compose --env-file .env.production --project-name autofixies -f compose.production.yaml up --build -d
```

Для статуса, логов и остановки используйте `make prod-ps`, `make prod-logs` и
`make prod-down`. Makefile передаёт production-файл Compose и имя проекта
`autofixies`; остановка не удаляет базу. GNU Make нужен отдельно от Docker.
