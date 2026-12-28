"""Insights keep people (and groups) that share a name on separate rows."""
import unittest

from flask import template_rendered

from app import db
from app.models import Group, User
from tests.test_security_fixes import SecurityFixTests as Fixture


class SameNameInsightsTests(unittest.TestCase):
    config_class = Fixture.config_class
    headers_for = Fixture.headers_for
    tearDown = Fixture.tearDown

    def setUp(self):
        Fixture.setUp(self)
        with self.app.app_context():
            admin, member = db.session.get(User, self.admin_id), db.session.get(User, self.member_id)
            admin.name = member.name = 'Sam'
            other = Group(name='Flat', admin_id=admin.id)
            other.members.extend([admin, member])
            db.session.add(other)
            db.session.commit()
            other_id = other.id
        self.add_expense(self.group_id, self.admin_h, '40')
        self.add_expense(self.group_id, self.member_h, '10')
        self.add_expense(other_id, self.admin_h, '5')
        self.client.post('/login', data={'email': 'admin@example.com', 'password': 'password123'})

    def add_expense(self, group_id, headers, amount):
        response = self.client.post(f'/api/mobile/groups/{group_id}/expenses', headers=headers,
                                    json={'description': 'Food', 'amount': amount, 'split_type': 'equal'})
        self.assertEqual(response.status_code, 201, response.get_json())

    def assert_rows(self, rows, *totals):
        self.assertEqual([row['total'] for row in rows], list(totals))
        self.assertEqual(len({row['name'] for row in rows}), 1)

    def test_app_group_insights(self):
        data = self.client.get(f'/api/mobile/groups/{self.group_id}/activity', headers=self.admin_h).get_json()
        self.assert_rows(data['analytics']['payer_totals'], 40, 10)

    def test_website_group_insights(self):
        data = self.client.get(f'/split/api/group/{self.group_id}/analytics').get_json()
        self.assert_rows(data['payer_totals'], 40, 10)

    def test_app_home_insights(self):
        insights = self.client.get('/api/mobile/dashboard', headers=self.admin_h).get_json()['spending_insights']
        self.assert_rows(insights['payer_totals'], 45, 10)
        self.assert_rows(insights['group_totals'], 50, 5)

    def test_website_insights_page(self):
        contexts = []

        def record(sender, template, context, **extra):
            contexts.append(context)

        with template_rendered.connected_to(record, self.app):
            self.client.get('/insights')
        insights = contexts[0]['spending_insights']
        self.assert_rows(insights['payer_totals'], 45, 10)
        self.assert_rows(insights['group_totals'], 50, 5)


if __name__ == '__main__':
    unittest.main()
