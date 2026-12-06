from helpers import DatabaseTestCase
from autofixes.app import db
from autofixes.models import Car, ROLE_ADMIN, ROLE_CLIENT, ROLE_SUPERADMIN, ROLE_WORKER, ServiceCentres, User


class AdminAccessTests(DatabaseTestCase):
    def test_admin_dashboard_requires_admin_role(self):
        response = self.client.get('/admin')
        self.assertEqual(response.status_code, 302)

        client_user = self.create_user('client', role=ROLE_CLIENT)
        self.login(client_user.email)
        self.assertEqual(self.client.get('/admin').status_code, 403)

        admin = self.create_user('admin', role=ROLE_ADMIN)
        self.client.get('/logout')
        self.login(admin.email)
        self.assertEqual(self.client.get('/admin').status_code, 200)

    def test_only_superadmin_can_create_workers(self):
        regular_admin = self.create_user('admin', role=ROLE_ADMIN)
        self.login(regular_admin.email)

        forbidden = self.client.post(
            '/admin/workers/create',
            data={
                'username': 'blocked-worker',
                'email': 'blocked-worker@example.test',
                'password': 'worker-password',
            },
        )
        self.assertEqual(forbidden.status_code, 403)
        self.assertIsNone(User.query.filter_by(username='blocked-worker').first())

        self.client.get('/logout')
        superadmin = self.create_user('superadmin', role=ROLE_SUPERADMIN)
        self.login(superadmin.email)
        created = self.client.post(
            '/admin/workers/create',
            data={
                'username': 'new-worker',
                'email': 'new-worker@example.test',
                'password': 'worker-password',
            },
        )

        self.assertEqual(created.status_code, 302)
        worker = User.query.filter_by(username='new-worker').one()
        self.assertEqual(worker.role, ROLE_WORKER)
        self.assertTrue(worker.check_password('worker-password'))

    def test_service_centre_with_assigned_job_cannot_be_deleted(self):
        superadmin = self.create_user('superadmin', role=ROLE_SUPERADMIN)
        self.client_user = self.create_user('client', role=ROLE_CLIENT)
        centre = ServiceCentres(
            name='Central workshop',
            address='Main street',
            phone_number='555-0100',
        )
        db.session.add(centre)
        db.session.commit()
        job = Car(
            model_name='Test car',
            vin='TESTVIN',
            problem_description='Repair',
            service_address=centre.name,
            job_code='ABCD2345',
            client_id=self.client_user.id,
        )
        db.session.add(job)
        db.session.commit()
        self.login(superadmin.email)

        response = self.client.post(f'/admin/service-centres/{centre.id}/delete')

        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(db.session.get(ServiceCentres, centre.id))
        self.assertIsNotNone(db.session.get(Car, job.id))

    def test_worker_cannot_open_admin_dashboard(self):
        worker = self.create_user('worker', role=ROLE_WORKER)
        self.login(worker.email)

        self.assertEqual(self.client.get('/admin').status_code, 403)
