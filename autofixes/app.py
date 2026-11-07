import click
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///autofixes.db'
app.config['SECRET_KEY'] = 'change-this-secret-key'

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

# Import these after creating app and db so they register on this application.
from . import models, routes

if __name__ == '__main__':
    app.run(debug=True)