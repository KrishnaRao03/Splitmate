import unittest
from decimal import Decimal

from app import grocery_compare


class GroceryListParsingTests(unittest.TestCase):
    def test_note_lines_drop_bullets_numbers_and_ticks(self):
        text = '- milk\r\n* eggs; 2) bread, [x] rice\n\n  -  '
        self.assertEqual(grocery_compare.split_note_lines(text), ['milk', 'eggs', 'bread', 'rice'])

    def test_quantities_and_units_are_read_from_each_line(self):
        items = grocery_compare.parse_grocery_items_from_text(
            '2 x apples\n3 kg potatoes\nbananas x4\nmilk (2%)')
        self.assertEqual(
            [(item['name'], item['quantity'], item['unit']) for item in items],
            [('apples', 2.0, None), ('potatoes', 3.0, 'kg'), ('bananas', 4.0, None), ('milk', 1.0, None)],
        )

    def test_repeated_items_and_filler_words_are_skipped(self):
        items = grocery_compare.parse_grocery_items_from_text('2 x apples\nApples x 2\n2x apples\nthe')
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['raw'], '2 x apples')

    def test_bad_or_non_positive_amounts_fall_back_to_one(self):
        self.assertEqual(grocery_compare.decimal_from('abc'), Decimal('1'))
        self.assertEqual(grocery_compare.decimal_from('-3'), Decimal('1'))
        self.assertEqual(grocery_compare.decimal_from('0'), Decimal('1'))
        self.assertEqual(grocery_compare.decimal_from('2.5'), Decimal('2.5'))

    def test_only_grocery_style_notes_offer_price_comparison(self):
        enabled = grocery_compare.grocery_comparison_enabled_for_text
        self.assertTrue(enabled('Grocery list', ''))
        self.assertTrue(enabled('Saturday', 'buy milk'))
        self.assertFalse(enabled('Trip ideas', 'beach'))
        self.assertFalse(enabled('', ''))

    def test_web_price_reply_json_is_pulled_out_safely(self):
        parse = grocery_compare._parse_web_price_json
        self.assertEqual(parse('```json\n{"stores": []}\n```'), {'stores': []})
        self.assertEqual(parse('no json here'), {})
        self.assertEqual(parse('{not valid}'), {})
        self.assertEqual(parse(None), {})

    def test_location_is_tidied_and_defaults_to_toronto(self):
        self.assertEqual(grocery_compare.clean_location('  '), grocery_compare.DEFAULT_LOCATION)
        self.assertEqual(grocery_compare.clean_location(' North   York '), 'North York')
        self.assertEqual(len(grocery_compare.clean_location('x' * 200)), 80)


if __name__ == '__main__':
    unittest.main()
