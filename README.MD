# Autofixes

Небольшое Flask-приложение для создания заявок на ремонт автомобиля. Пользователь
заполняет форму с данными автомобиля, описанием проблемы и адресом мастерской.
Заявка сохраняется в SQLite через Flask-SQLAlchemy.

## Стек

- **Python**
- **Flask** — веб-приложение и маршруты
- **Flask-SQLAlchemy** — работа с базой данных через модели
- **Flask-Migrate / Alembic** — миграции схемы базы данных
- **SQLite** — локальная база данных
- **Jinja2** — HTML-шаблоны

## Структура проекта

```text
autofix/
├── autofixes/
│   ├── __init__.py       # Экспорт экземпляра Flask-приложения
│   ├── app.py            # Создание app, подключение БД и миграций
│   ├── models.py         # Модели SQLAlchemy
│   ├── routes.py         # URL-маршруты и обработка формы
│   ├── run.py            # Точка запуска приложения
│   └── templates/
│       ├── base.html     # Общий HTML-шаблон
│       └── index.html    # Форма создания заявки
├── migrations/           # История миграций Alembic
├── instance/
│   └── autofixes.db      # Локальная SQLite-база
├── requirements.txt      # Зависимости проекта
└── README.MD
```

## Установка на Windows

Откройте PowerShell в корневой папке проекта:

```powershell
cd C:\Users\almas\PycharmProjects\autofix
```

Если виртуальное окружение ещё не создано:

```powershell
py -m venv venv
```

Активируйте его:

```powershell
.\venv\Scripts\Activate.ps1
```

Установите зависимости:

```powershell
python -m pip install -r requirements.txt
```

Если PowerShell запрещает запуск скриптов активации, используйте Python из
виртуального окружения напрямую:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Создание и обновление базы данных

После установки зависимостей примените имеющиеся миграции:

```powershell
python -m flask --app autofixes.app db upgrade
```

После этого база будет доступна по адресу:

```text
instance\autofixes.db
```

Миграции нужны для изменения структуры базы без ручного удаления данных.
Если вы изменили модель в `autofixes/models.py`, создайте и примените новую
миграцию:

```powershell
python -m flask --app autofixes.app db migrate -m "описание изменения"
python -m flask --app autofixes.app db upgrade
```

Полезные команды:

```powershell
# Текущая версия базы
python -m flask --app autofixes.app db current

# История миграций
python -m flask --app autofixes.app db history

# Откат последней миграции
python -m flask --app autofixes.app db downgrade
```

Не нужно вызывать `db.create_all()` вручную: структура базы управляется
миграциями.

## Запуск приложения

Запускайте приложение из корня проекта как Python-модуль:

```powershell
python -m autofixes.run
```

Если виртуальное окружение не активировано:

```powershell
.\venv\Scripts\python.exe -m autofixes.run
```

После запуска откройте в браузере:

```text
http://127.0.0.1:5000/
```

Для остановки сервера нажмите `Ctrl+C`.

Важно: не запускайте `autofixes\run.py` напрямую командой
`python autofixes\run.py`. Запуск через `-m` сохраняет корректную структуру
пакета и относительные импорты.

## Как работает приложение

1. `autofixes/app.py` создаёт Flask-приложение, подключает SQLAlchemy и
   Flask-Migrate.
2. `autofixes/models.py` описывает модель `Car`, которая соответствует таблице
   `car`.
3. `autofixes/routes.py` регистрирует маршрут `/`.
4. GET-запрос к `/` показывает форму из `templates/index.html`.
5. POST-запрос читает поля формы, создаёт объект `Car` и сохраняет его в SQLite.
6. `templates/base.html` задаёт общий HTML-каркас страницы.

Поля заявки:

- `model_name` — марка и модель автомобиля;
- `vin` — VIN-номер;
- `problem_description` — описание неисправности;
- `service_address` — выбранная мастерская.

## Просмотр базы в PyCharm Professional

1. Откройте окно **View → Tool Windows → Database**.
2. Нажмите **`+` → Data Source → SQLite**.
3. Выберите файл:

   ```text
   C:\Users\almas\PycharmProjects\autofix\instance\autofixes.db
   ```

4. Нажмите **Apply → OK**.
5. Раскройте **Schemas → main → Tables**.
6. Для просмотра данных таблицы `car` нажмите по ней правой кнопкой и выберите
   **Jump to Data**.

В SQL-консоли можно выполнить:

```sql
SELECT * FROM car;
```

## Разработка

При изменении Python-кода перезапустите сервер или оставьте включённым
`debug=True` — Flask автоматически перезапускает приложение при изменениях.
Изменения моделей сначала оформляйте миграцией, а затем применяйте через
`db upgrade`.

Если сервер уже запущен, сначала остановите его через `Ctrl+C`, затем
запустите снова.