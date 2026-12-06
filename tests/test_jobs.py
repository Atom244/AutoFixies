from datetime import datetime, timedelta
from unittest.mock import patch

from helpers import DatabaseTestCase
from autofixes.app import db
from autofixes.models import Car


class ClientJobTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.client_user = self.create_user('client')

    def test_anonymous_job_creation_redirects_to_login(self):
        response = self.client.post(
            '/',
            data={
                'model_name': 'Test car',
                'vin': 'VIN123',
                'problem_description': 'Repair',
                'service_address': 'Workshop',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/login?next=/?create%3D1')
        self.assertEqual(Car.query.count(), 0)

    def test_client_can_create_job_with_all_required_fields(self):
        self.login(self.client_user.email)

        response = self.client.post(
            '/?create=1',
            data={
                'model_name': 'Model X',
                'vin': 'VIN123',
                'problem_description': 'Engine noise',
                'service_address': 'Central workshop',
            },
        )

        job = Car.query.one()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(job.client_id, self.client_user.id)
        self.assertEqual(job.model_name, 'Model X')
        self.assertEqual(job.status, 'new')
        self.assertEqual(len(job.job_code), 8)

    def test_client_job_creation_requires_every_field(self):
        self.login(self.client_user.email)

        response = self.client.post(
            '/?create=1',
            data={
                'model_name': 'Model X',
                'vin': '',
                'problem_description': 'Engine noise',
                'service_address': 'Central workshop',
            },
            follow_redirects=True,
        )

        self.assertIn('Заполните все поля заявки.', response.get_data(as_text=True))
        self.assertEqual(Car.query.count(), 0)

    def test_client_can_update_and_delete_their_new_job(self):
        job = self.create_job(self.client_user)
        self.login(self.client_user.email)

        update = self.client.post(
            f'/jobs/{job.id}/update',
            data={
                'model_name': 'Updated model',
                'vin': 'UPDATEDVIN',
                'problem_description': 'Updated repair',
                'service_address': 'Updated workshop',
            },
        )

        self.assertEqual(update.status_code, 302)
        self.assertEqual(db.session.get(Car, job.id).model_name, 'Updated model')
        delete = self.client.post(f'/jobs/{job.id}/delete')
        self.assertEqual(delete.status_code, 302)
        self.assertIsNone(db.session.get(Car, job.id))

    def test_client_cannot_change_another_clients_job(self):
        other_client = self.create_user('other-client')
        job = self.create_job(other_client)
        self.login(self.client_user.email)

        response = self.client.post(
            f'/jobs/{job.id}/update',
            data={
                'model_name': 'Stolen update',
                'vin': 'VIN',
                'problem_description': 'Repair',
                'service_address': 'Workshop',
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(db.session.get(Car, job.id).model_name, 'Test car')

    def test_client_cannot_change_job_after_it_leaves_new_status(self):
        job = self.create_job(self.client_user, status='assigned')
        self.login(self.client_user.email)

        response = self.client.post(
            f'/jobs/{job.id}/delete',
        )

        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(db.session.get(Car, job.id))

    def test_client_cannot_change_job_older_than_24_hours(self):
        job = self.create_job(
            self.client_user,
            created_at=datetime.utcnow() - timedelta(hours=25),
        )
        self.login(self.client_user.email)

        response = self.client.post(f'/jobs/{job.id}/delete')

        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(db.session.get(Car, job.id))


class WorkerJobTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.client_user = self.create_user('client')
        self.worker = self.create_user('worker', role='worker')

    def test_worker_can_claim_unassigned_job(self):
        job = self.create_job(self.client_user)
        self.login(self.worker.email)

        response = self.client.post('/worker/claim', data={'job_code': 'abcd2345'})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(db.session.get(Car, job.id).assigned_worker_id, self.worker.id)
        self.assertEqual(db.session.get(Car, job.id).status, 'assigned')

    def test_worker_cannot_claim_already_assigned_job(self):
        job = self.create_job(self.client_user, assigned_worker_id=self.worker.id)
        another_worker = self.create_user('another-worker', role='worker')
        self.login(another_worker.email)

        self.client.post('/worker/claim', data={'job_code': job.job_code})

        self.assertEqual(db.session.get(Car, job.id).assigned_worker_id, self.worker.id)

    @patch('autofixes.routes.send_status_notification')
    def test_worker_can_update_status_and_comment_on_assigned_job(self, notify):
        job = self.create_job(
            self.client_user,
            assigned_worker_id=self.worker.id,
            status='assigned',
        )
        self.login(self.worker.email)

        response = self.client.post(
            f'/worker/jobs/{job.id}/update',
            data={'status': 'in_progress', 'worker_comment': 'Diagnostics complete'},
        )

        updated_job = db.session.get(Car, job.id)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(updated_job.status, 'in_progress')
        self.assertEqual(updated_job.worker_comment, 'Diagnostics complete')
        notify.assert_called_once_with(updated_job)

    def test_worker_cannot_update_another_workers_job(self):
        another_worker = self.create_user('another-worker', role='worker')
        job = self.create_job(
            self.client_user,
            assigned_worker_id=another_worker.id,
            status='assigned',
        )
        self.login(self.worker.email)

        response = self.client.post(
            f'/worker/jobs/{job.id}/update',
            data={'status': 'completed', 'worker_comment': ''},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(db.session.get(Car, job.id).status, 'assigned')

    def test_worker_rejects_unknown_status(self):
        job = self.create_job(
            self.client_user,
            assigned_worker_id=self.worker.id,
            status='assigned',
        )
        self.login(self.worker.email)

        response = self.client.post(
            f'/worker/jobs/{job.id}/update',
            data={'status': 'not-a-status', 'worker_comment': 'No change'},
            follow_redirects=True,
        )

        self.assertIn('Недопустимый статус заявки.', response.get_data(as_text=True))
        self.assertEqual(db.session.get(Car, job.id).status, 'assigned')
