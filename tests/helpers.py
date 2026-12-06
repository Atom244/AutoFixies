import os
import unittest

original_database_url = os.environ.get('DATABASE_URL')
os.environ['DATABASE_URL'] = 'sqlite://'

from autofixes.app import app, db
from autofixes.models import Car, User

if original_database_url is None:
    os.environ.pop('DATABASE_URL', None)
else:
    os.environ['DATABASE_URL'] = original_database_url


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.original_config = {
            key: app.config[key]
            for key in ('SECRET_KEY', 'TESTING', 'MAIL_ENABLED')
        }
        app.config.update(
            SECRET_KEY='test-secret-key',
            TESTING=True,
            MAIL_ENABLED=False,
        )
        self.app_context = app.app_context()
        self.app_context.push()
        db.drop_all()
        db.create_all()
        self.client = app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.app_context.pop()
        app.config.update(self.original_config)

    def create_user(self, username, role='client', email=None, password='test-password'):
        user = User(
            username=username,
            email=email or f'{username}@example.test',
            role=role,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def create_job(self, client, **overrides):
        values = {
            'model_name': 'Test car',
            'vin': 'TESTVIN123',
            'problem_description': 'Test repair',
            'service_address': 'Test workshop',
            'job_code': 'ABCD2345',
            'client_id': client.id,
        }
        values.update(overrides)
        job = Car(**values)
        db.session.add(job)
        db.session.commit()
        return job

    def login(self, email, password='test-password'):
        return self.client.post(
            '/login',
            data={'email': email, 'password': password},
        )
