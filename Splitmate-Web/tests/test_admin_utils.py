import unittest
from datetime import datetime
from types import SimpleNamespace

from app.admin_utils import month_sequence, user_last_usage_at


class MonthSequenceTests(unittest.TestCase):
    def test_returns_requested_number_of_months_oldest_first_ending_this_month(self):
        months = month_sequence(datetime(2026, 11, 30, 18, 41), count=3)

        self.assertEqual([m['label'] for m in months], ['Sep 2026', 'Oct 2026', 'Nov 2026'])
        self.assertEqual(months[-1]['start'], datetime(2026, 11, 1))
        self.assertEqual(months[-1]['end'], datetime(2026, 12, 1))

    def test_default_is_twelve_months_that_wrap_into_the_previous_year(self):
        months = month_sequence(datetime(2026, 2, 10))

        self.assertEqual(len(months), 12)
        self.assertEqual(months[0]['label'], 'Mar 2025')
        self.assertEqual(months[-1]['label'], 'Feb 2026')

    def test_december_ends_on_first_of_january_next_year(self):
        months = month_sequence(datetime(2026, 1, 5), count=2)

        self.assertEqual(months[0]['start'], datetime(2025, 12, 1))
        self.assertEqual(months[0]['end'], datetime(2026, 1, 1))

    def test_months_are_back_to_back_with_no_gaps(self):
        months = month_sequence(datetime(2026, 6, 15))

        for earlier, later in zip(months, months[1:]):
            self.assertEqual(earlier['end'], later['start'])


class UserLastUsageTests(unittest.TestCase):
    created = datetime(2026, 1, 1)
    login = datetime(2026, 5, 1)
    activity = datetime(2026, 9, 1)

    def user(self, **fields):
        values = {'last_activity_at': None, 'last_login_at': None, 'created_at': self.created}
        values.update(fields)
        return SimpleNamespace(**values)

    def test_prefers_last_activity(self):
        self.assertEqual(user_last_usage_at(self.user(last_activity_at=self.activity, last_login_at=self.login)), self.activity)

    def test_falls_back_to_last_login(self):
        self.assertEqual(user_last_usage_at(self.user(last_login_at=self.login)), self.login)

    def test_falls_back_to_signup_date_for_users_who_never_logged_in(self):
        self.assertEqual(user_last_usage_at(self.user()), self.created)


if __name__ == '__main__':
    unittest.main()
