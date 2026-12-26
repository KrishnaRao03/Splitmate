"""Searching expenses finds the text as typed: % and _ are ordinary characters, not "match anything"."""
import unittest

from tests.test_security_fixes import SecurityFixTests as Fixture


class ExpenseSearchTests(unittest.TestCase):
    config_class = Fixture.config_class
    headers_for = Fixture.headers_for
    setUp = Fixture.setUp
    tearDown = Fixture.tearDown

    def assert_search(self, url, headers=None, key=None):
        for description in ('Shoes 50% off', '50 eggs', 'rent_may', 'Rent May'):
            self.client.post(f'/api/mobile/groups/{self.group_id}/expenses', headers=self.admin_h,
                             json={'description': description, 'amount': '10', 'split_type': 'equal'})
        for text, expected in (('50%', ['Shoes 50% off']), ('T_M', ['rent_may']), ('rent', ['Rent May', 'rent_may'])):
            with self.subTest(text):
                rows = self.client.get(url, headers=headers, query_string={'q': text}).get_json()
                rows = rows[key] if key else rows
                self.assertEqual(sorted(row['description'] for row in rows), expected)

    def test_app_activity_search(self):
        self.assert_search(f'/api/mobile/groups/{self.group_id}/activity', self.admin_h, 'expense_results')

    def test_app_expense_list(self):
        self.assert_search(f'/api/mobile/groups/{self.group_id}/expenses', self.admin_h)

    def test_app_expense_search(self):
        self.assert_search(f'/api/mobile/groups/{self.group_id}/expenses/search', self.admin_h)

    def test_website_search(self):
        self.client.post('/login', data={'email': 'admin@example.com', 'password': 'password123'})
        self.assert_search(f'/split/api/group/{self.group_id}/expense-search')


if __name__ == '__main__':
    unittest.main()
