"""The website's Tasks page: add, complete, list, reminders and delete rules (the app's API is in test_task_flow)."""
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from app import db
from app.models import Task, User
from tests.test_web_security import WebSecurityTests


class WebsiteTaskTests(WebSecurityTests):
    def setUp(self):
        super().setUp()
        notify = patch('app.routes.tasks.notify_group_item_added')
        self.notify = notify.start()
        self.addCleanup(notify.stop)
        with self.app.app_context():
            outsider = User(email='outsider@example.com', name='Outsider', is_email_verified=True)
            outsider.set_password('password123')
            db.session.add(outsider)
            db.session.commit()
            self.outsider_id = outsider.id

    def switch_to(self, email):
        self.client.post('/logout')
        self.login(email)

    def add_task(self, **fields):
        data = {'group_id': self.group_id, 'title': 'Take out bins', 'due_date': '2030-01-31T18:00', **fields}
        self.client.post('/tasks/add', data=data)

    def tasks(self):
        return self.client.get(f'/tasks/api/group/{self.group_id}').get_json()

    def test_added_task_is_listed_and_the_group_is_told(self):
        self.login('member@example.com')
        self.add_task(priority='high', recurrence='monthly')
        [task] = self.tasks()
        self.assertEqual((task['title'], task['due_date']), ('Take out bins', '2030-01-31T18:00:00'))
        self.assertEqual((task['priority'], task['recurrence']), ('high', 'monthly'))
        self.assertEqual(task['created_by'], 'Member User')
        self.assertFalse(task['is_completed'])
        self.notify.assert_called_once()

    def test_invalid_tasks_are_not_saved(self):
        self.login('member@example.com')
        for bad in ({'title': '  '}, {'due_date': ''}, {'due_date': 'tomorrow'}, {'assigned_to_id': self.outsider_id}):
            with self.subTest(bad):
                self.add_task(**bad)
                self.assertEqual(self.tasks(), [])
        self.notify.assert_not_called()

    def test_outsiders_cannot_add_see_complete_or_delete(self):
        self.login('admin@example.com')
        self.add_task()
        task_id = self.tasks()[0]['id']

        self.switch_to('outsider@example.com')
        self.add_task(title='Sneaky')
        self.assertEqual(self.client.get(f'/tasks/api/group/{self.group_id}').status_code, 403)
        self.assertEqual(self.client.post(f'/tasks/complete/{task_id}').status_code, 403)
        self.client.post(f'/tasks/delete/{task_id}')
        with self.app.app_context():
            [task] = Task.query.all()
            self.assertEqual((task.id, task.is_completed), (task_id, False))

    def test_completing_a_monthly_task_adds_next_months(self):
        self.login('member@example.com')
        self.add_task(recurrence='monthly')
        done = self.client.post(f"/tasks/complete/{self.tasks()[0]['id']}").get_json()
        self.assertTrue(done['is_completed'])
        following = {task['id']: task for task in self.tasks()}[done['next_task_id']]
        self.assertEqual(following['due_date'], '2030-02-28T18:00:00')
        self.assertFalse(following['is_completed'])

    def test_only_the_creator_or_group_admin_can_delete(self):
        self.login('admin@example.com')
        self.add_task()
        task_id = self.tasks()[0]['id']
        self.switch_to('member@example.com')
        self.client.post(f'/tasks/delete/{task_id}')
        self.assertEqual([task['id'] for task in self.tasks()], [task_id])

        self.add_task(title='Member task')
        member_task_id = next(task['id'] for task in self.tasks() if task['title'] == 'Member task')
        self.switch_to('admin@example.com')
        self.client.post(f'/tasks/delete/{member_task_id}')
        self.assertEqual([task['id'] for task in self.tasks()], [task_id])

    def test_upcoming_reminders_skip_past_and_completed_tasks(self):
        self.login('member@example.com')
        now = datetime.utcnow()
        for title, days in (('Later', 2), ('Soon', 1), ('Done', 1), ('Past', -1)):
            self.add_task(title=title, reminder_time=(now + timedelta(days=days)).isoformat())
        done_id = next(task['id'] for task in self.tasks() if task['title'] == 'Done')
        self.client.post(f'/tasks/complete/{done_id}')
        reminders = self.client.get('/tasks/api/upcoming').get_json()
        self.assertEqual([task['title'] for task in reminders], ['Soon', 'Later'])

        self.switch_to('outsider@example.com')
        self.assertEqual(self.client.get('/tasks/api/upcoming').get_json(), [])


if __name__ == '__main__':
    unittest.main()
