"""The small country and currency helpers in app/regions.py, which need no app or database."""
import unittest

from app.regions import (
    CURRENCIES, CURRENCY_SYMBOLS, COUNTRIES, countries_payload, country_name, currency_for_country, currency_symbol,
    normalize_country, normalize_currency, payment_fields_for,
)


class RegionHelperTests(unittest.TestCase):
    def test_normalize_country_accepts_supported_codes_in_any_case(self):
        self.assertEqual(normalize_country(' in '), 'IN')
        self.assertEqual(normalize_country('gb'), 'GB')

    def test_normalize_country_rejects_unknown_or_empty_values(self):
        for value in ('XX', 'Canada', '', None):
            self.assertIsNone(normalize_country(value))

    def test_missing_or_unknown_country_falls_back_to_canada(self):
        for code in (None, '', 'XX'):
            self.assertEqual(country_name(code), 'Canada')
            self.assertEqual(currency_for_country(code), 'CAD')
        self.assertEqual(currency_for_country('DE'), 'EUR')

    def test_normalize_currency_only_allows_currencies_of_supported_countries(self):
        self.assertEqual(normalize_currency(' eur '), 'EUR')
        self.assertIsNone(normalize_currency('CHF'))
        self.assertIsNone(normalize_currency(None))

    def test_currency_symbol_uses_known_symbols_and_falls_back_to_the_code(self):
        self.assertEqual(currency_symbol('inr'), '₹')
        self.assertEqual(currency_symbol('BRL'), 'R$')
        self.assertEqual(currency_symbol('chf'), 'CHF ')
        self.assertEqual(currency_symbol(None), ' ')

    def test_every_supported_currency_has_a_symbol(self):
        self.assertEqual([code for code in CURRENCIES if code not in CURRENCY_SYMBOLS], [])

    def test_payment_fields_offer_upi_only_in_india(self):
        self.assertEqual(payment_fields_for('IN'), ('upi_id', 'paypal_username'))
        self.assertEqual(payment_fields_for('CA'), ('paypal_username',))
        self.assertEqual(payment_fields_for(None), ('paypal_username',))

    def test_countries_payload_lists_every_country_sorted_by_name(self):
        payload = countries_payload()
        names = [item['name'] for item in payload]
        self.assertEqual(len(payload), len(COUNTRIES))
        self.assertEqual(names, sorted(names))
        india = next(item for item in payload if item['code'] == 'IN')
        self.assertEqual(india, {'code': 'IN', 'name': 'India', 'currency': 'INR',
                                 'payment_fields': ['upi_id', 'paypal_username']})


if __name__ == '__main__':
    unittest.main()
