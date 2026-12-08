"""Unit tests for app/login_guard.py: lock countdown, its wording, and locking when the alert email fails."""
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from app import create_app, db
from app.login_guard import LOCK_MINUTES, MAX_FAILED_ATTEMPTS, locked_message, minutes_locked, record_failed_login
from app.models import User
from config import Config


class LoginGuardTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    MAIL_PASSWORD = None
    BREVO_API_KEY = None
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False


def locked_for(**delta):
    return SimpleNamespace(locked_until=datetime.utcnow() + timedelta(**delta))


class MinutesLockedTests(unittest.TestCase):
    def test_no_lock_or_an_expired_lock_is_zero(self):
        self.assertEqual(minutes_locked(SimpleNamespace(locked_until=None)), 0)
        self.assertEqual(minutes_locked(SimpleNamespace()), 0)
        self.assertEqual(minutes_locked(locked_for(seconds=-1)), 0)

    def test_part_minutes_round_up(self):
        self.assertEqual(minutes_locked(locked_for(seconds=20)), 1)
        self.assertEqual(minutes_locked(locked_for(minutes=5, seconds=30)), 6)
        self.assertEqual(minutes_locked(locked_for(minutes=LOCK_MINUTES)), LOCK_MINUTES)

    def test_message_uses_minute_or_minutes(self):
        self.assertIn('for 1 more minute.', locked_message(locked_for(seconds=20)))
        self.assertIn('for 6 more minutes.', locked_message(locked_for(minutes=5, seconds=30)))


class RecordFailedLoginTests(unittest.TestCase):
    def setUp(self):
        self.scheduler_patch = patch('app.scheduler.start_inactivity_scheduler', return_value=None)
        self.scheduler_patch.start()
        self.app = create_app(LoginGuardTestConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.user = User(email='sam@example.com', name='Sam', is_email_verified=True)
        self.user.set_password('password123')
        db.session.add(self.user)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()
        self.scheduler_patch.stop()

    def test_count_rises_without_locking_before_the_limit(self):
        for _ in range(MAX_FAILED_ATTEMPTS - 1):
            record_failed_login(self.user)
        self.assertEqual(self.user.failed_login_count, MAX_FAILED_ATTEMPTS - 1)
        self.assertIsNone(self.user.locked_until)

    def test_account_still_locks_when_the_alert_email_fails(self):
        with patch('app.email_utils.send_account_locked_email', side_effect=RuntimeError('mail down')):
            for _ in range(MAX_FAILED_ATTEMPTS):
                record_failed_login(self.user)
        db.session.expire_all()
        user = db.session.get(User, self.user.id)
        self.assertEqual(user.failed_login_count, 0)
        self.assertEqual(minutes_locked(user), LOCK_MINUTES)


if __name__ == '__main__':
    unittest.main()
