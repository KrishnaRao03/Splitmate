import unittest

from app.email_validation import email_error_message, normalize_email, suggested_email_domain


class EmailValidationTestCase(unittest.TestCase):
    def test_rejects_missing_at_and_unrealistic_domains(self):
        self.assertIsNone(normalize_email('123.com'))
        self.assertIsNone(normalize_email('person@123.com'))
        self.assertIsNone(normalize_email('person@gmail.123'))

    def test_accepts_common_real_email_domains(self):
        self.assertEqual(normalize_email('Person@Gmail.com'), 'person@gmail.com')
        self.assertEqual(normalize_email('person@hotmail.com'), 'person@hotmail.com')
        self.assertEqual(normalize_email('person@yahoo.com'), 'person@yahoo.com')
        self.assertEqual(normalize_email('person@outlook.com'), 'person@outlook.com')

    def test_suggests_the_provider_for_common_typos(self):
        self.assertEqual(suggested_email_domain('gmial.com'), 'gmail.com')
        self.assertEqual(suggested_email_domain('gmail.c'), 'gmail.com')
        self.assertEqual(suggested_email_domain('GMAIL.CO'), 'gmail.com')
        self.assertEqual(suggested_email_domain('hotmail.con'), 'hotmail.com')
        self.assertEqual(suggested_email_domain('yahooo.com'), 'yahoo.com')

    def test_leaves_correct_and_regional_domains_alone(self):
        self.assertIsNone(suggested_email_domain('gmail.com'))
        self.assertIsNone(suggested_email_domain('yahoo.ca'))
        self.assertIsNone(suggested_email_domain('hotmail.co.uk'))
        self.assertIsNone(suggested_email_domain('company.co'))
        self.assertIsNone(suggested_email_domain(None))

    def test_typo_domains_are_refused(self):
        self.assertIsNone(normalize_email('person@gmial.com'))
        self.assertIsNone(normalize_email('person@outlook.cm'))
        self.assertEqual(normalize_email('person@yahoo.ca'), 'person@yahoo.ca')

    def test_error_message_offers_the_corrected_address(self):
        self.assertEqual(
            email_error_message(' person@gmial.com '),
            'Check the email address. Did you mean person@gmail.com?',
        )
        generic = 'Enter a valid email address, like name@gmail.com.'
        self.assertEqual(email_error_message('person@123.com'), generic)
        self.assertEqual(email_error_message('no-at-sign'), generic)
        self.assertEqual(email_error_message(None), generic)


if __name__ == '__main__':
    unittest.main()
