import unittest
from unittest.mock import patch

from app import create_app, db
from app.models import ExpenseHistory, Group, User
from config import Config


class MonthlySpendingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    MAIL_PASSWORD = None
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False


class MonthlySpendingTests(unittest.TestCase):
    def setUp(self):
        self.scheduler_patch = patch('app.scheduler.start_inactivity_scheduler', return_value=None)
        self.scheduler_patch.start()
        self.app = create_app(MonthlySpendingConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        self.scheduler_patch.stop()

    def test_groups_with_the_same_name_each_keep_their_own_month_total(self):
        with self.app.app_context():
            user = User(email='me@example.com', name='Me Person', is_email_verified=True)
            user.set_password('password123')
            db.session.add(user)
            db.session.flush()
            for amount in (41.25, 17.5):
                group = Group(name='Trip', admin_id=user.id)
                group.members.append(user)
                db.session.add(group)
                db.session.flush()
                db.session.add(ExpenseHistory(
                    description='Food', amount=amount, group_id=group.id, paid_by_id=user.id))
            db.session.commit()

        self.client.post('/login', data={'email': 'me@example.com', 'password': 'password123'})
        page = self.client.get('/').get_data(as_text=True)
        month_list = page.split('<div class="spending-list">', 1)[1].split('class="card"', 1)[0]
        self.assertEqual(month_list.count('<span class="spending-group">Trip</span>'), 2)
        self.assertIn('41.25', month_list)
        self.assertIn('17.50', month_list)


if __name__ == '__main__':
    unittest.main()
