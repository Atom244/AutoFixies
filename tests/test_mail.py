import unittest
from types import SimpleNamespace
from unittest.mock import patch

from autofixes.app import app
from autofixes.mail import send_status_notification


class SendStatusNotificationTests(unittest.TestCase):
    def setUp(self):
        self.app_context = app.app_context()
        self.app_context.push()
        self.original_config = {
            key: app.config[key]
            for key in (
                'MAIL_ENABLED',
                'MAIL_SERVER',
                'MAIL_PORT',
                'MAIL_USERNAME',
                'MAIL_PASSWORD',
                'MAIL_FROM',
                'MAIL_USE_TLS',
                'MAIL_USE_SSL',
            )
        }
        app.config.update(
            MAIL_ENABLED=True,
            MAIL_SERVER='localhost',
            MAIL_PORT=1025,
            MAIL_USERNAME='',
            MAIL_PASSWORD='',
            MAIL_FROM='noreply@example.test',
            MAIL_USE_TLS=False,
            MAIL_USE_SSL=False,
        )

    def tearDown(self):
        app.config.update(self.original_config)
        self.app_context.pop()

    @patch('autofixes.mail.smtplib.SMTP')
    def test_sends_status_email_to_client(self, smtp_class):
        job = SimpleNamespace(
            client=SimpleNamespace(email='client@example.test', username='Client'),
            status='in_progress',
            job_code='ABCD2345',
            model_name='Test car',
            vin='TESTVIN',
            service_address='Test workshop',
            worker_comment='Диагностика завершена',
        )
        smtp_class.return_value.send_message.return_value = {}

        self.assertTrue(send_status_notification(job))

        smtp = smtp_class.return_value
        smtp.send_message.assert_called_once()
        sent_message = smtp.send_message.call_args.args[0]
        self.assertEqual(sent_message['To'], 'client@example.test')
        self.assertIn('В работе', sent_message['Subject'])
        self.assertIn('Диагностика завершена', sent_message.get_content())
        smtp.quit.assert_called_once()

    @patch('autofixes.mail.smtplib.SMTP')
    def test_does_not_connect_when_email_is_disabled(self, smtp_class):
        app.config['MAIL_ENABLED'] = False
        job = SimpleNamespace(client=SimpleNamespace(email='client@example.test'))

        self.assertFalse(send_status_notification(job))

        smtp_class.assert_not_called()


if __name__ == '__main__':
    unittest.main()
