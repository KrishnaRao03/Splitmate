import unittest

from app.security import MAX_NAME_LENGTH, csv_safe, display_name_error, is_safe_link


class DisplayNameTests(unittest.TestCase):
    def test_ordinary_names_are_accepted(self):
        for name in ('Priya', '  Sam Lee  ', 'Café crew', 'x' * MAX_NAME_LENGTH):
            self.assertIsNone(display_name_error(name), name)

    def test_blank_names_are_refused_with_the_field_label(self):
        for blank in (None, '', '   '):
            self.assertEqual(display_name_error(blank), 'Name is required.')
        self.assertEqual(display_name_error('', 'Group name'), 'Group name is required.')

    def test_long_names_are_refused(self):
        self.assertEqual(display_name_error('x' * (MAX_NAME_LENGTH + 1), 'Nickname'),
                         f'Nickname must be {MAX_NAME_LENGTH} characters or fewer.')

    def test_names_with_markup_characters_are_refused(self):
        for name in ('<b>Sam</b>', 'Sam > Priya', 'a<b'):
            self.assertEqual(display_name_error(name), 'Name cannot contain < or >.', name)


class SafeLinkTests(unittest.TestCase):
    def test_web_links_and_our_own_paths_are_allowed(self):
        for url in (None, '', 'https://example.com/receipt.jpg', 'http://example.com/r',
                    '/uploads/receipts/abc.jpg', '  https://example.com  '):
            self.assertTrue(is_safe_link(url), url)

    def test_script_data_and_odd_links_are_refused(self):
        for url in ('javascript:alert(1)', 'data:text/html,hi', '//evil.example.com/x',
                    'ftp://example.com/file', 'https://', 'example.com/receipt'):
            self.assertFalse(is_safe_link(url), url)


class CsvSafeTests(unittest.TestCase):
    def test_cells_that_look_like_formulas_get_a_leading_quote(self):
        for value in ('=SUM(A1:A2)', '+1', '-5', '@cmd', '\tx', '\rx'):
            self.assertEqual(csv_safe(value), "'" + value, repr(value))

    def test_other_values_are_written_as_text_unchanged(self):
        self.assertEqual(csv_safe('Groceries'), 'Groceries')
        self.assertEqual(csv_safe(12.5), '12.5')
        self.assertEqual(csv_safe(None), '')
        self.assertEqual(csv_safe('a=b'), 'a=b')


if __name__ == '__main__':
    unittest.main()
