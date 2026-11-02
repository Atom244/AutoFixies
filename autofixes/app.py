from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///autofixes.db'
app.config['SECRET_KEY'] = 'change-this-secret-key'

'''
# Посмотреть текущую версию базы
python -m flask --app autofixes.app db current

# Посмотреть историю миграций
python -m flask --app autofixes.app db history
# Создание миграции
python -m flask --app autofixes.app db migrate -m "описание изменения"

# Применить все миграции
python -m flask --app autofixes.app db upgrade

# Откатить последнюю миграцию
python -m flask --app autofixes.app db downgrade
'''
db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'register'
login_manager.login_message = 'Сначала зарегистрируйтесь, чтобы создать заявку.'
login_manager.login_message_category = 'info'

# Import these after creating app and db so they register on this application.
from . import models, routes

if __name__ == '__main__':
    app.run(debug=True)