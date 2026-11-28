import unittest
from datetime import datetime
from types import SimpleNamespace

from app.task_utils import (
    add_one_month,
    next_recurring_datetime,
    normalize_task_priority,
    normalize_task_recurrence,
    task_is_overdue,
    wanted_completion,
)


class TaskUtilsTests(unittest.TestCase):
    def test_priority_is_cleaned_up_and_defaults_to_medium(self):
        self.assertEqual(normalize_task_priority(' HIGH '), 'high')
        self.assertEqual(normalize_task_priority('urgent'), 'medium')
        self.assertEqual(normalize_task_priority(None), 'medium')

    def test_recurrence_is_cleaned_up_and_defaults_to_none(self):
        self.assertEqual(normalize_task_recurrence('Weekly'), 'weekly')
        self.assertEqual(normalize_task_recurrence('yearly'), 'none')
        self.assertEqual(normalize_task_recurrence(''), 'none')

    def test_add_one_month_keeps_the_day_when_it_exists(self):
        self.assertEqual(add_one_month(datetime(2026, 3, 15, 9, 30)), datetime(2026, 4, 15, 9, 30))

    def test_add_one_month_clamps_to_the_last_day_of_a_shorter_month(self):
        self.assertEqual(add_one_month(datetime(2026, 1, 31)), datetime(2026, 2, 28))
        self.assertEqual(add_one_month(datetime(2028, 1, 31)), datetime(2028, 2, 29))

    def test_add_one_month_rolls_december_into_the_next_year(self):
        self.assertEqual(add_one_month(datetime(2026, 12, 10)), datetime(2027, 1, 10))

    def test_next_recurring_datetime_for_each_repeat(self):
        start = datetime(2026, 11, 28, 18, 0)
        self.assertEqual(next_recurring_datetime(start, 'daily'), datetime(2026, 11, 29, 18, 0))
        self.assertEqual(next_recurring_datetime(start, 'weekly'), datetime(2026, 12, 5, 18, 0))
        self.assertEqual(next_recurring_datetime(start, 'monthly'), datetime(2026, 12, 28, 18, 0))
        self.assertIsNone(next_recurring_datetime(start, 'none'))
        self.assertIsNone(next_recurring_datetime(None, 'daily'))

    def test_task_is_overdue_only_when_open_and_past_due(self):
        now = datetime(2026, 11, 28, 12, 0)
        past, future = datetime(2026, 11, 27), datetime(2026, 11, 29)
        self.assertTrue(task_is_overdue(SimpleNamespace(due_date=past, is_completed=False), now))
        self.assertFalse(task_is_overdue(SimpleNamespace(due_date=past, is_completed=True), now))
        self.assertFalse(task_is_overdue(SimpleNamespace(due_date=future, is_completed=False), now))
        self.assertFalse(task_is_overdue(SimpleNamespace(due_date=None, is_completed=False), now))

    def test_wanted_completion_uses_the_asked_state_or_flips(self):
        self.assertTrue(wanted_completion({'is_completed': True}, current=True))
        self.assertFalse(wanted_completion({'is_completed': False}, current=False))
        self.assertTrue(wanted_completion({}, current=False))
        self.assertFalse(wanted_completion(None, current=True))


if __name__ == '__main__':
    unittest.main()
