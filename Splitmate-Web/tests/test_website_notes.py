"""The website's Notes page: add, edit, tick off, list and delete rules (the app's API is in test_note_flow)."""
import unittest
from unittest.mock import patch

from app import db
from app.models import Note, User
from tests.test_web_security import WebSecurityTests


class WebsiteNoteTests(WebSecurityTests):
    def setUp(self):
        super().setUp()
        notify = patch('app.routes.notes.notify_group_item_added')
        self.notify = notify.start()
        self.addCleanup(notify.stop)
        with self.app.app_context():
            outsider = User(email='outsider@example.com', name='Outsider', is_email_verified=True)
            outsider.set_password('password123')
            db.session.add(outsider)
            db.session.commit()

    def switch_to(self, email):
        self.client.post('/logout')
        self.login(email)

    def add_note(self, title='Grocery list', description='milk, eggs'):
        self.client.post('/notes/add', data={
            'group_id': self.group_id, 'title': title, 'description': description,
        })

    def notes(self):
        return self.client.get(f'/notes/api/group/{self.group_id}').get_json()

    def test_added_note_is_listed_and_the_group_is_told(self):
        self.login('member@example.com')
        self.add_note(title='  Grocery list  ')
        [note] = self.notes()
        self.assertEqual((note['title'], note['description']), ('Grocery list', 'milk, eggs'))
        self.assertEqual(note['created_by'], 'Member User')
        self.assertFalse(note['is_completed'])
        self.assertTrue(note['can_compare_prices'])
        self.notify.assert_called_once()

    def test_any_member_can_edit_but_the_title_cannot_be_blank(self):
        self.login('admin@example.com')
        self.add_note()
        edit_url = f"/notes/edit/{self.notes()[0]['id']}"

        self.switch_to('member@example.com')
        self.client.post(edit_url, data={'title': 'Door code', 'description': '1234'})
        self.client.post(edit_url, data={'title': '  ', 'description': 'lost'})
        [note] = self.notes()
        self.assertEqual((note['title'], note['description']), ('Door code', '1234'))
        self.assertFalse(note['can_compare_prices'])

    def test_blank_title_is_not_saved(self):
        self.login('member@example.com')
        self.add_note(title='  ')
        self.assertEqual(self.notes(), [])
        self.notify.assert_not_called()

    def test_ticking_a_note_twice_puts_it_back(self):
        self.login('member@example.com')
        self.add_note()
        toggle_url = f"/notes/toggle/{self.notes()[0]['id']}"
        for expected in (True, False):
            self.assertEqual(self.client.post(toggle_url).get_json()['is_completed'], expected)
            self.assertEqual(self.notes()[0]['is_completed'], expected)

    def test_outsiders_cannot_add_see_change_or_delete(self):
        self.login('admin@example.com')
        self.add_note()
        note_id = self.notes()[0]['id']

        self.switch_to('outsider@example.com')
        self.add_note(title='Sneaky')
        self.client.post(f'/notes/edit/{note_id}', data={'title': 'Sneaky'})
        self.client.post(f'/notes/delete/{note_id}')
        self.assertEqual(self.client.post(f'/notes/toggle/{note_id}').status_code, 403)
        self.assertEqual(self.client.get(f'/notes/api/group/{self.group_id}').status_code, 403)
        self.assertEqual(self.client.get(f'/notes/api/{note_id}/grocery-comparison').status_code, 403)
        with self.app.app_context():
            [note] = Note.query.all()
            self.assertEqual((note.id, note.title, note.is_completed), (note_id, 'Grocery list', False))

    def test_only_the_writer_or_group_admin_can_delete(self):
        self.login('admin@example.com')
        self.add_note(title='Admin note')
        admin_note_id = self.notes()[0]['id']
        self.switch_to('member@example.com')
        self.client.post(f'/notes/delete/{admin_note_id}')
        self.assertEqual([note['id'] for note in self.notes()], [admin_note_id])

        for deleter in ('member@example.com', 'admin@example.com'):
            with self.subTest(deleter):
                self.switch_to('member@example.com')
                self.add_note(title='Member note')
                member_note_id = next(note['id'] for note in self.notes() if note['title'] == 'Member note')
                self.switch_to(deleter)
                self.client.post(f'/notes/delete/{member_note_id}')
                self.assertEqual([note['id'] for note in self.notes()], [admin_note_id])


if __name__ == '__main__':
    unittest.main()
