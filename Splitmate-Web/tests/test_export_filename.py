import unittest
from unittest.mock import patch

from app import create_app, db
from app.models import Group, User
from app.routes.mobile_api import mobile_token_for
from app.routes.split import safe_export_filename
from config import Config


class ExportFilenameConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    MAIL_PASSWORD = None
    BREVO_API_KEY = None
    RATELIMIT_ENABLED = False


class ExportFilenameTests(unittest.TestCase):
    def setUp(self):
        self.scheduler_patch = patch('app.scheduler.start_inactivity_scheduler', return_value=None)
        self.scheduler_patch.start()
        self.app = create_app(ExportFilenameConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        self.scheduler_patch.stop()

    def test_filename_keeps_only_plain_letters_and_numbers(self):
        self.assertEqual(safe_export_filename('Goa Trip 2026'), 'Goa_Trip_2026')
        self.assertEqual(safe_export_filename('गोवा Trip'), 'Trip')
        self.assertEqual(safe_export_filename('गोवा'), 'group')
        self.assertEqual(safe_export_filename(None), 'group')

    def test_group_named_in_another_script_can_be_exported(self):
        with self.app.app_context():
            user = User(email='me@example.com', name='Me Person', is_email_verified=True)
            user.set_password('Strong-pass-1')
            db.session.add(user)
            db.session.flush()
            group = Group(name='गोवा', admin_id=user.id)
            group.members.append(user)
            db.session.add(group)
            db.session.commit()
            group_id = group.id
            headers = {'Authorization': f'Bearer {mobile_token_for(user)}'}

        response = self.client.get(f'/api/mobile/groups/{group_id}/activity.csv', headers=headers)

        self.assertEqual(response.status_code, 200)
        # The live server refuses to send headers with non-English letters.
        disposition = response.headers['Content-Disposition']
        self.assertTrue(disposition.isascii(), disposition)
        self.assertIn('Splitmate_group_activity.csv', disposition)


if __name__ == '__main__':
    unittest.main()
