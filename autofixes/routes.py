from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import SQLAlchemyError

from .app import app, db, login_manager
from .models import Car, ServiceCentres, User


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not username or not email or not password:
            flash('Заполните все поля.', 'error')
            return redirect(url_for('register'))

        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing_user:
            flash('Пользователь с таким именем или email уже существует.', 'error')
            return redirect(url_for('register'))

        user = User(username=username, email=email)
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не удалось создать аккаунт. Попробуйте ещё раз.', 'error')
            return redirect(url_for('register'))

        login_user(user)
        flash('Регистрация прошла успешно. Добро пожаловать!', 'success')
        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash('Вы успешно вошли.', 'success')
            return redirect(url_for('index'))

        flash('Неверный email или пароль.', 'error')
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из аккаунта.', 'info')
    return redirect(url_for('login'))


@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    if request.method == 'POST':
        model_name = request.form['model_name']
        vin = request.form['vin']
        problem_description = request.form['problem_description']
        service_address = request.form['service_address']
        new_car = Car(
            model_name=model_name,
            vin=vin,
            problem_description=problem_description,
            service_address=service_address,
        )
        try:
            db.session.add(new_car)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не удалось создать заявку. Попробуйте ещё раз.', 'error')
            return redirect(url_for('index'))

        flash('Заявка успешно создана.', 'success')
        return redirect(url_for('index'))

    service_centres = ServiceCentres.query.all()
    car_list = Car.query.all()
    return render_template(
        'index.html',
        service_centres=service_centres,
        car_list=car_list,
    )
