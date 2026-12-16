import unittest
from unittest.mock import patch

from app.email_utils import _invite_token, app_url, format_amount, logo_url


class EmailHelperTests(unittest.TestCase):
    def test_app_url_uses_the_hosted_app_by_default(self):
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(app_url(), 'https://splitmate-app.onrender.com')
            self.assertEqual(app_url('/groups/4'), 'https://splitmate-app.onrender.com/groups/4')

    def test_app_url_follows_app_url_setting_without_double_slash(self):
        with patch.dict('os.environ', {'APP_URL': 'http://localhost:8081/'}):
            self.assertEqual(app_url('/settle'), 'http://localhost:8081/settle')

    def test_logo_url_points_at_the_website_static_logo(self):
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(logo_url(), 'https://splitmate-web.onrender.com/static/images/splitmate-logo.png')
        with patch.dict('os.environ', {'WEB_URL': 'http://localhost:5000/'}):
            self.assertEqual(logo_url(), 'http://localhost:5000/static/images/splitmate-logo.png')

    def test_format_amount_shows_symbol_two_decimals_and_code(self):
        self.assertEqual(format_amount(12.5), '$12.50 CAD')
        self.assertEqual(format_amount('1234.567', 'inr'), '₹1,234.57 INR')
        self.assertEqual(format_amount(3, None), '$3.00 CAD')

    def test_format_amount_falls_back_to_the_code_for_unknown_currencies(self):
        self.assertEqual(format_amount(7, 'chf'), 'CHF 7.00 CHF')

    def test_invite_token_is_the_last_part_of_the_link(self):
        self.assertEqual(_invite_token('https://splitmate-web.onrender.com/invite/abc123'), 'abc123')
        self.assertEqual(_invite_token('https://splitmate-web.onrender.com/invite/abc123/'), 'abc123')
        self.assertEqual(_invite_token(None), '')


if __name__ == '__main__':
    unittest.main()
