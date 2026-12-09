from helpers import DatabaseTestCase
from autofixes.app import db
from autofixes.models import User


class AuthenticationTests(DatabaseTestCase):
    def test_public_home_and_registration_pages_load(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/register').status_code, 200)

    def test_registration_creates_client_and_signs_them_in(self):
        response = self.client.post(
            '/register',
            data={
                'username': 'new-client',
                'email': 'CLIENT@example.test',
                'password': 'secret-password',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/?create=1')
        user = User.query.filter_by(username='new-client').one()
        self.assertEqual(user.email, 'client@example.test')
        self.assertEqual(user.role, 'client')
        self.assertTrue(user.check_password('secret-password'))
        self.assertEqual(self.client.get('/worker').status_code, 403)

    def test_password_hash_column_fits_current_werkzeug_hash(self):
        user = self.create_user('long-hash')

        self.assertGreater(len(user.password_hash), 128)
        self.assertGreaterEqual(
            User.__table__.c.password_hash.type.length,
            len(user.password_hash),
        )
        self.assertTrue(user.check_password('test-password'))

    def test_registration_rejects_missing_fields(self):
        response = self.client.post(
            '/register',
            data={'username': 'incomplete', 'email': '', 'password': 'password'},
            follow_redirects=True,
        )

        self.assertIn('Заполните все поля.', response.get_data(as_text=True))
        self.assertIsNone(User.query.filter_by(username='incomplete').first())

    def test_registration_rejects_duplicate_username_or_email(self):
        self.create_user('existing', email='existing@example.test')

        duplicate_username = self.client.post(
            '/register',
            data={
                'username': 'existing',
                'email': 'different@example.test',
                'password': 'another-password',
            },
        )
        duplicate_email = self.client.post(
            '/register',
            data={
                'username': 'different-user',
                'email': 'existing@example.test',
                'password': 'another-password',
            },
        )

        self.assertEqual(duplicate_username.status_code, 302)
        self.assertEqual(duplicate_email.status_code, 302)
        self.assertEqual(User.query.count(), 1)

    def test_login_accepts_case_insensitive_email(self):
        self.create_user('client', email='client@example.test')

        response = self.login(' CLIENT@EXAMPLE.TEST ')

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/?create=1')
        self.assertEqual(self.client.get('/worker').status_code, 403)

    def test_login_rejects_wrong_password_and_inactive_account(self):
        user = self.create_user('client', email='client@example.test')

        wrong_password = self.login(user.email, password='incorrect')
        self.assertEqual(wrong_password.headers['Location'], '/login')

        user.is_active = False
        db.session.commit()
        inactive_login = self.login(user.email)
        self.assertEqual(inactive_login.headers['Location'], '/login')
        self.assertEqual(self.client.get('/worker').status_code, 302)

    def test_login_ignores_external_next_redirect(self):
        self.create_user('client', email='client@example.test')

        response = self.client.post(
            '/login',
            data={
                'email': 'client@example.test',
                'password': 'test-password',
                'next': 'https://attacker.example',
            },
        )

        self.assertEqual(response.headers['Location'], '/?create=1')

    def test_logout_requires_login_and_ends_authenticated_session(self):
        self.assertEqual(self.client.get('/logout').status_code, 302)
        self.create_user('client', email='client@example.test')
        self.login('client@example.test')

        response = self.client.get('/logout')

        self.assertEqual(response.headers['Location'], '/login')
        self.assertEqual(self.client.get('/worker').status_code, 302)
