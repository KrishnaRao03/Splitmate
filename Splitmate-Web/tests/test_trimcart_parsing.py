import unittest

from app import grocery_compare as gc


SAMPLE_PAGE = """
<script>
  const STORES = ['nofrills', 'walmart'];
  const ITEMS = [
    { name: 'Milk (4 L)', cat: 'dairy', statcan: 6.15, img: 'milk.png',
      prices: { nofrills: 5.99, Walmart: 6.27 } },
    { name: 'Baker\\'s Bread [white]', cat: 'bakery', prices: { nofrills: 2.5 } },
    { name: 'Mystery item', cat: 'other' },
  ];
  const OTHER = [1, 2];
</script>
"""


class TrimCartParsingTests(unittest.TestCase):
    def test_array_text_skips_brackets_inside_strings(self):
        text = gc.js_array_text_after(SAMPLE_PAGE, 'const ITEMS =')
        self.assertTrue(text.startswith('['))
        self.assertTrue(text.endswith(']'))
        self.assertIn('[white]', text)
        self.assertNotIn('OTHER', text)

    def test_array_text_errors_are_clear(self):
        with self.assertRaisesRegex(ValueError, 'was not found'):
            gc.js_array_text_after('nothing here', 'const ITEMS =')
        with self.assertRaisesRegex(ValueError, 'array was not closed'):
            gc.js_array_text_after("const ITEMS = [{ name: 'x' }", 'const ITEMS =')

    def test_split_objects_keeps_nested_braces_together(self):
        objects = gc.split_js_objects("[{ a: 1, b: { c: 2 } }, { d: '}' }]")
        self.assertEqual(objects, ["{ a: 1, b: { c: 2 } }", "{ d: '}' }"])

    def test_parse_items_reads_name_category_and_lowercased_prices(self):
        items = gc.parse_trimcart_items(SAMPLE_PAGE)

        self.assertEqual(len(items), 2)  # the item without prices is skipped
        milk, bread = items
        self.assertEqual(milk['name'], 'Milk (4 L)')
        self.assertEqual(milk['category'], 'dairy')
        self.assertEqual(milk['statcan'], '6.15')
        self.assertEqual(milk['prices'], {'nofrills': '5.99', 'walmart': '6.27'})
        self.assertEqual(bread['name'], "Baker's Bread [white]")
        self.assertIsNone(bread['statcan'])

    def test_parse_items_fails_when_nothing_usable(self):
        with self.assertRaisesRegex(ValueError, 'No TrimCart grocery items'):
            gc.parse_trimcart_items("const ITEMS = [{ name: 'No price' }];")

    def test_size_and_generic_name_come_from_the_brackets(self):
        self.assertEqual(gc.item_size_from_name('Milk ( 4 L )'), '4 L')
        self.assertEqual(gc.item_size_from_name('Bananas'), '')
        self.assertEqual(gc.generic_name_from_trimcart_name('Milk (4 L)'), 'milk')


if __name__ == '__main__':
    unittest.main()
