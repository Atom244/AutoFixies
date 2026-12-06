import os

import click
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {
        '1', 'true', 'yes', 'on'
    }


app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL', 'sqlite:///autofixes.db'
)
app.config['SECRET_KEY'] = os.getenv(
    'SECRET_KEY', 'development-only-change-me'
)

# Настройки почты задаются переменными окружения и не хранятся в коде.
app.config['MAIL_ENABLED'] = env_bool('MAIL_ENABLED')
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', '')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', '587'))
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', '')
app.config['MAIL_FROM'] = os.getenv('MAIL_FROM', app.config['MAIL_USERNAME'])
app.config['MAIL_USE_TLS'] = env_bool('MAIL_USE_TLS', default=True)
app.config['MAIL_USE_SSL'] = env_bool('MAIL_USE_SSL')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = env_bool('SESSION_COOKIE_SECURE')
app.config['FLASK_DEBUG'] = env_bool('FLASK_DEBUG')

# Основные команды Flask выполняются из корневой папки проекта.
#
# Запустить приложение:
# python -m autofixes.run
#
# Посмотреть доступные команды Flask:
# python -m flask --app autofixes.app --help
#
# Посмотреть текущую версию базы:
# python -m flask --app autofixes.app db current

# Посмотреть историю миграций:
# python -m flask --app autofixes.app db history
#
# Создать миграцию после изменения моделей:
# python -m flask --app autofixes.app db migrate -m "описание изменения"

# Применить все миграции:
# python -m flask --app autofixes.app db upgrade

# Откатить последнюю миграцию:
# python -m flask --app autofixes.app db downgrade
#
# Создать главного администратора (команда запросит имя, email и пароль):
# python -m flask --app autofixes.app create-admin
#
# Передать данные администратора сразу через параметры:
# python -m flask --app autofixes.app create-admin --username admin --email admin@example.com
# Пароль в этом случае всё равно будет запрошен безопасно в консоли.

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'register'
login_manager.login_message = 'Сначала зарегистрируйтесь, чтобы создать заявку.'
login_manager.login_message_category = 'info'


@app.cli.command('create-admin')
@click.option('--username', prompt='Имя администратора')
@click.option('--email', prompt='Email администратора')
@click.option('--password', prompt=True, hide_input=True, confirmation_prompt=True)
def create_admin(username, email, password):
    """Создать главного администратора из командной строки."""
    from .models import ROLE_SUPERADMIN, User

    with app.app_context():
        email = email.strip().lower()
        if User.query.filter(
            (User.username == username.strip()) | (User.email == email)
        ).first():
            raise click.ClickException('Пользователь с таким именем или email уже существует.')

        user = User(
            username=username.strip(),
            email=email,
            role=ROLE_SUPERADMIN,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo('Главный администратор создан.')


@app.cli.command('create-admin-from-env')
def create_admin_from_env():
    """Создать главного администратора из переменных окружения."""
    from .models import ROLE_SUPERADMIN, User

    username = os.getenv('ADMIN_USERNAME', '').strip()
    password = os.getenv('ADMIN_PASSWORD', '')
    raw_email = os.getenv('ADMIN_EMAIL', '').strip().lower()

    if not username or not password:
        click.echo('ADMIN_USERNAME или ADMIN_PASSWORD не заданы. Пропускаем создание администратора.')
        return

    email = raw_email or f'{username.lower()}@autofixes.local'

    with app.app_context():
        existing_by_username = User.query.filter_by(username=username).first()
        existing_by_email = User.query.filter_by(email=email).first()

        if (
            existing_by_username is not None
            and existing_by_email is not None
            and existing_by_username.id != existing_by_email.id
        ):
            raise click.ClickException(
                'ADMIN_USERNAME и ADMIN_EMAIL указывают на разных пользователей.'
            )

        existing_user = existing_by_username or existing_by_email
        if existing_user:
            if existing_user.role != ROLE_SUPERADMIN:
                existing_user.role = ROLE_SUPERADMIN
                db.session.commit()
                click.echo('Пользователь повышен до главного администратора.')
            else:
                click.echo('Главный администратор уже существует. Пропускаем создание.')
            return

        user = User(
            username=username,
            email=email,
            role=ROLE_SUPERADMIN,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo('Главный администратор создан из переменных окружения.')

# Import these after creating app and db so they register on this application.
from . import models, routes

if __name__ == '__main__':
    app.run(debug=env_bool('FLASK_DEBUG'))