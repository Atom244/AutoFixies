import secrets
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import SQLAlchemyError

from .app import app, db, login_manager
from .mail import send_status_notification
from .models import (
    JOB_STATUSES,
    ROLE_ADMIN,
    ROLE_CLIENT,
    ROLE_SUPERADMIN,
    ROLE_WORKER,
    Car,
    ServiceCentres,
    User,
)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def roles_required(*roles):
    """Проверяет права на сервере, а не только скрывает кнопки в HTML."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped_view

    return decorator


def unique_job_code():
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    while True:
        code = ''.join(secrets.choice(alphabet) for _ in range(8))
        if not Car.query.filter_by(job_code=code).first():
            return code


def safe_next_url(value):
    if not value or '\\' in value:
        return None
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not value.startswith('/') or value.startswith('//'):
        return None
    return value


@app.route('/register', methods=['GET', 'POST'])
def register():
    next_url = safe_next_url(request.values.get('next'))
    if current_user.is_authenticated:
        return redirect(next_url or url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not username or not email or not password:
            flash('Заполните все поля.', 'error')
            return redirect(url_for('register', next=next_url))
        if User.query.filter(
            (User.username == username) | (User.email == email)
        ).first():
            flash('Пользователь с таким именем или email уже существует.', 'error')
            return redirect(url_for('register', next=next_url))

        user = User(username=username, email=email, role=ROLE_CLIENT)
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не удалось создать аккаунт. Попробуйте ещё раз.', 'error')
            return redirect(url_for('register', next=next_url))

        login_user(user)
        flash('Регистрация прошла успешно. Добро пожаловать!', 'success')
        return redirect(next_url or url_for('index', create=1))

    return render_template('register.html', next_url=next_url)


@app.route('/login', methods=['GET', 'POST'])
def login():
    next_url = safe_next_url(request.values.get('next'))
    if current_user.is_authenticated:
        return redirect(next_url or url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.is_active and user.check_password(request.form.get('password', '')):
            login_user(user)
            flash('Вы успешно вошли.', 'success')
            return redirect(next_url or url_for('index', create=1))

        flash('Неверный email или пароль.', 'error')
        return redirect(url_for('login', next=next_url))

    return render_template('login.html', next_url=next_url)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из аккаунта.', 'info')
    return redirect(url_for('login'))


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'GET' and request.args.get('create') != '1':
        return render_template('about.html')

    if not current_user.is_authenticated:
        return redirect(url_for('login', next=url_for('index', create=1)))

    client_jobs = Car.query.filter_by(client_id=current_user.id).order_by(
        Car.created_at.desc()
    ).all()
    if request.method == 'POST':
        if current_user.role != ROLE_CLIENT:
            abort(403)
        recent_jobs = Car.query.filter(
            Car.client_id == current_user.id,
            Car.created_at >= datetime.utcnow() - timedelta(minutes=5),
        ).count()
        if recent_jobs >= 5:
            flash('Слишком много заявок. Попробуйте снова через несколько минут.', 'error')
            return redirect(url_for('index', create=1))
        fields = {
            'model_name': request.form.get('model_name', '').strip(),
            'vin': request.form.get('vin', '').strip(),
            'problem_description': request.form.get('problem_description', '').strip(),
            'service_address': request.form.get('service_address', '').strip(),
        }
        if not all(fields.values()):
            flash('Заполните все поля заявки.', 'error')
            return redirect(url_for('index', create=1))

        new_car = Car(**fields, job_code=unique_job_code(), client_id=current_user.id)
        try:
            db.session.add(new_car)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не удалось создать заявку. Попробуйте ещё раз.', 'error')
            return redirect(url_for('index', create=1))

        flash(f'Заявка создана. Код заявки: {new_car.job_code}', 'success')
        return redirect(url_for('index', create=1))

    return render_template(
        'index.html',
        service_centres=ServiceCentres.query.all(),
        client_jobs=client_jobs,
        statuses=JOB_STATUSES,
        now=datetime.utcnow(),
    )


def can_client_change_job(job):
    """Клиент может менять только новую заявку в первые 24 часа."""
    return (
        job.client_id == current_user.id
        and job.status == 'new'
        and datetime.utcnow() - job.created_at <= timedelta(hours=24)
    )


@app.route('/jobs/<int:job_id>/update', methods=['POST'])
@login_required
@roles_required(ROLE_CLIENT)
def update_client_job(job_id):
    job = db.get_or_404(Car, job_id)
    if not can_client_change_job(job):
        abort(403)
    fields = {
        'model_name': request.form.get('model_name', '').strip(),
        'vin': request.form.get('vin', '').strip(),
        'problem_description': request.form.get('problem_description', '').strip(),
        'service_address': request.form.get('service_address', '').strip(),
    }
    if not all(fields.values()):
        flash('Заполните все поля заявки.', 'error')
        return redirect(url_for('index', create=1))
    for key, value in fields.items():
        setattr(job, key, value)
    db.session.commit()
    flash('Заявка обновлена.', 'success')
    return redirect(url_for('index', create=1))


@app.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
@roles_required(ROLE_CLIENT)
def delete_client_job(job_id):
    job = db.get_or_404(Car, job_id)
    if not can_client_change_job(job):
        abort(403)
    db.session.delete(job)
    db.session.commit()
    flash('Заявка удалена.', 'success')
    return redirect(url_for('index', create=1))


@app.route('/worker')
@login_required
@roles_required(ROLE_WORKER)
def worker_dashboard():
    selected_status = request.args.get('status', '')
    query = Car.query.filter_by(assigned_worker_id=current_user.id)
    if selected_status in JOB_STATUSES:
        query = query.filter_by(status=selected_status)
    jobs = query.order_by(Car.updated_at.desc()).all()
    return render_template(
        'worker/dashboard.html', jobs=jobs, statuses=JOB_STATUSES,
        selected_status=selected_status,
    )


@app.route('/worker/claim', methods=['POST'])
@login_required
@roles_required(ROLE_WORKER)
def claim_job():
    code = request.form.get('job_code', '').strip().upper()
    job = Car.query.filter_by(job_code=code).first()
    if not job:
        flash('Заявка с таким кодом не найдена.', 'error')
    elif job.assigned_worker_id is not None:
        flash('Эта заявка уже назначена работнику.', 'error')
    else:
        old_status = job.status
        job.assigned_worker_id = current_user.id
        job.status = 'assigned'
        db.session.commit()
        if old_status != job.status:
            send_status_notification(job)
        flash('Заявка назначена вам.', 'success')
    return redirect(url_for('worker_dashboard'))


@app.route('/worker/jobs/<int:job_id>/update', methods=['POST'])
@login_required
@roles_required(ROLE_WORKER)
def update_worker_job(job_id):
    job = db.get_or_404(Car, job_id)
    if job.assigned_worker_id != current_user.id:
        abort(403)

    status = request.form.get('status', '')
    if status not in JOB_STATUSES:
        flash('Недопустимый статус заявки.', 'error')
        return redirect(url_for('worker_dashboard'))

    old_status = job.status
    job.status = status
    job.worker_comment = request.form.get('worker_comment', '').strip()
    db.session.commit()
    if old_status != status:
        send_status_notification(job)
    flash('Заявка обновлена.', 'success')
    return redirect(url_for('worker_dashboard'))


@app.route('/admin')
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def admin_dashboard():
    jobs = Car.query.order_by(Car.created_at.desc()).all()
    workers = User.query.filter_by(role=ROLE_WORKER).order_by(User.username).all()
    service_centres = ServiceCentres.query.order_by(ServiceCentres.name).all()
    return render_template(
        'admin/dashboard.html',
        jobs=jobs,
        workers=workers,
        service_centres=service_centres,
        statuses=JOB_STATUSES,
    )


@app.route('/admin/workers/create', methods=['POST'])
@login_required
@roles_required(ROLE_SUPERADMIN)
def create_worker():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    if not username or not email or not password:
        flash('Для работника заполните имя, email и пароль.', 'error')
        return redirect(url_for('admin_dashboard'))

    if User.query.filter((User.username == username) | (User.email == email)).first():
        flash('Пользователь с таким именем или email уже существует.', 'error')
        return redirect(url_for('admin_dashboard'))

    worker = User(username=username, email=email, role=ROLE_WORKER)
    worker.set_password(password)
    db.session.add(worker)
    db.session.commit()
    flash(f'Аккаунт работника {username} создан.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/workers/<int:worker_id>/delete', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def delete_worker(worker_id):
    worker = db.get_or_404(User, worker_id)
    if worker.role != ROLE_WORKER:
        abort(400)
    affected_jobs = Car.query.filter_by(assigned_worker_id=worker.id).all()
    changed_jobs = [job for job in affected_jobs if job.status != 'new']
    Car.query.filter_by(assigned_worker_id=worker.id).update(
        {'assigned_worker_id': None, 'status': 'new'}
    )
    db.session.delete(worker)
    db.session.commit()
    for job in changed_jobs:
        job.status = 'new'
        send_status_notification(job)
    flash(f'Аккаунт работника {worker.username} удалён.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def delete_admin_job(job_id):
    job = db.get_or_404(Car, job_id)
    db.session.delete(job)
    db.session.commit()
    flash('Заявка окончательно удалена администратором.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/jobs/<int:job_id>/update', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def update_admin_job(job_id):
    job = db.get_or_404(Car, job_id)
    status = request.form.get('status', '')
    worker_id = request.form.get('worker_id', '')
    if status not in JOB_STATUSES:
        flash('Недопустимый статус заявки.', 'error')
        return redirect(url_for('admin_dashboard'))

    old_status = job.status
    job.status = status
    if worker_id:
        worker = User.query.filter_by(id=int(worker_id), role=ROLE_WORKER).first()
        if not worker:
            flash('Выбранный работник не найден.', 'error')
            return redirect(url_for('admin_dashboard'))
        job.assigned_worker_id = worker.id
    else:
        job.assigned_worker_id = None
    db.session.commit()
    if old_status != status:
        send_status_notification(job)
    flash('Заявка обновлена администратором.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/service-centres/create', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def create_service_centre():
    fields = {
        'name': request.form.get('name', '').strip(),
        'address': request.form.get('address', '').strip(),
        'phone_number': request.form.get('phone_number', '').strip(),
    }
    if not all(fields.values()):
        flash('Заполните все поля мастерской.', 'error')
        return redirect(url_for('admin_dashboard'))

    db.session.add(ServiceCentres(**fields))
    db.session.commit()
    flash('Мастерская добавлена.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/service-centres/<int:centre_id>/update', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def update_service_centre(centre_id):
    centre = db.get_or_404(ServiceCentres, centre_id)
    centre.name = request.form.get('name', '').strip()
    centre.address = request.form.get('address', '').strip()
    centre.phone_number = request.form.get('phone_number', '').strip()
    if not centre.name or not centre.address or not centre.phone_number:
        flash('Заполните все поля мастерской.', 'error')
        return redirect(url_for('admin_dashboard'))

    db.session.commit()
    flash('Мастерская обновлена.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/service-centres/<int:centre_id>/delete', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_SUPERADMIN)
def delete_service_centre(centre_id):
    centre = db.get_or_404(ServiceCentres, centre_id)
    if Car.query.filter_by(service_address=centre.name).first():
        flash('Нельзя удалить мастерскую, к которой привязаны заявки.', 'error')
        return redirect(url_for('admin_dashboard'))

    db.session.delete(centre)
    db.session.commit()
    flash('Мастерская удалена.', 'success')
    return redirect(url_for('admin_dashboard'))
