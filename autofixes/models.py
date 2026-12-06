from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .app import db


ROLE_CLIENT = 'client'
ROLE_WORKER = 'worker'
ROLE_ADMIN = 'admin'
ROLE_SUPERADMIN = 'superadmin'

JOB_STATUSES = {
    'new': 'Новая',
    'assigned': 'Назначена',
    'in_progress': 'В работе',
    'completed': 'Завершена',
    'cancelled': 'Отменена',
}

class Car(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(200), nullable=False)
    vin = db.Column(db.String(200), nullable=False)
    problem_description = db.Column(db.Text, nullable=False)
    service_address = db.Column(db.String(200), nullable=False)
    job_code = db.Column(db.String(8), unique=True, nullable=False)
    status = db.Column(db.String(30), nullable=False, default='new')
    worker_comment = db.Column(db.Text, nullable=True)
    assigned_worker_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    client_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    assigned_worker = db.relationship(
        'User', back_populates='assigned_jobs', foreign_keys=[assigned_worker_id]
    )
    client = db.relationship('User', back_populates='cars', foreign_keys=[client_id])

class ServiceCentres(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    address = db.Column(db.String(300), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=ROLE_CLIENT)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    assigned_jobs = db.relationship(
        'Car', back_populates='assigned_worker', foreign_keys='Car.assigned_worker_id'
    )
    cars = db.relationship('Car', back_populates='client', foreign_keys='Car.client_id')

    @property
    def is_worker(self):
        return self.role == ROLE_WORKER

    @property
    def is_admin(self):
        return self.role in {ROLE_ADMIN, ROLE_SUPERADMIN}

    @property
    def is_superadmin(self):
        return self.role == ROLE_SUPERADMIN

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
