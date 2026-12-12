"""The receipt scanner asks Gemini for a fast read and turns its answer into line items."""
import json
import unittest
from types import SimpleNamespace

import httpx

from app.receipt_scan import MAX_IMAGE_BYTES, ReceiptScanError, scan_receipt_image


class FakeModels:
    def __init__(self, text=None, error=None):
        self.text, self.error, self.config = text, error, None

    def generate_content(self, model, contents, config):
        self.config = config
        if self.error:
            raise self.error
        return SimpleNamespace(text=self.text, candidates=[SimpleNamespace(finish_reason=None)])


class ReceiptScanTests(unittest.TestCase):
    def test_reads_items_with_minimal_thinking(self):
        models = FakeModels(json.dumps({'is_receipt': True, 'merchant': 'Shop', 'currency': 'CAD',
                                        'items': [{'name': 'Milk', 'quantity': 1, 'price': 4.5, 'taxed': True}], 'tax': 0.2, 'total': 4.7}))
        result = scan_receipt_image(b'jpg', 'image/jpeg', client=SimpleNamespace(models=models))
        self.assertEqual(result['items'], [{'name': 'Milk', 'quantity': 1, 'price': 4.5, 'taxed': True}])
        self.assertEqual(models.config.thinking_config.thinking_level.value, 'MINIMAL')

    def test_a_slow_scanner_gives_a_clear_error_instead_of_hanging(self):
        models = FakeModels(error=httpx.ReadTimeout('slow'))
        with self.assertRaises(ReceiptScanError) as caught:
            scan_receipt_image(b'jpg', 'image/jpeg', client=SimpleNamespace(models=models))
        self.assertEqual(caught.exception.status, 504)

    def scan(self, answer):
        return scan_receipt_image(b'jpg', 'image/jpeg', client=SimpleNamespace(models=FakeModels(json.dumps(answer))))

    def test_bad_uploads_are_refused_before_calling_the_scanner(self):
        models = FakeModels(error=AssertionError('scanner should not be called'))
        client = SimpleNamespace(models=models)
        for data, media_type, message in [
            (b'pdf', 'application/pdf', 'Upload a JPG'),
            (b'', 'image/png', 'empty'),
            (b'x' * (MAX_IMAGE_BYTES + 1), 'image/png', 'over 5 MB'),
        ]:
            with self.subTest(media_type=media_type, size=len(data)):
                with self.assertRaises(ReceiptScanError) as caught:
                    scan_receipt_image(data, media_type, client=client)
                self.assertIn(message, caught.exception.message)
                self.assertEqual(caught.exception.status, 400)

    def test_cleans_up_the_scanned_lines_and_totals(self):
        result = self.scan({'is_receipt': True, 'merchant': '  Corner Store ', 'currency': 'cad',
                            'items': [{'name': '  Bread ', 'quantity': 0, 'price': 2.005, 'taxed': False},
                                      {'name': '   ', 'quantity': 1, 'price': 9, 'taxed': True},
                                      {'name': 'Eggs', 'quantity': 2, 'price': 'n/a', 'taxed': 1}],
                            'tax': 0.125, 'total': '7.999'})
        self.assertEqual(result['merchant'], 'Corner Store')
        self.assertEqual(result['currency'], 'CAD')
        self.assertEqual(result['items'], [{'name': 'Bread', 'quantity': 1, 'price': 2.01, 'taxed': False},
                                           {'name': 'Eggs', 'quantity': 2, 'price': 0.0, 'taxed': True}])
        self.assertEqual((result['tax'], result['total']), (0.13, 8.0))

    def test_not_a_receipt_or_no_readable_items_gives_a_clear_error(self):
        for answer, message in [
            ({'is_receipt': False, 'merchant': '', 'currency': '', 'items': [], 'tax': 0, 'total': 0}, 'doesn\'t look like a receipt'),
            ({'is_receipt': True, 'merchant': 'Shop', 'currency': '', 'items': [{'name': '', 'quantity': 1, 'price': 1, 'taxed': False}],
              'tax': 0, 'total': 1}, 'No items could be read'),
        ]:
            with self.subTest(message=message):
                with self.assertRaises(ReceiptScanError) as caught:
                    self.scan(answer)
                self.assertIn(message, caught.exception.message)
                self.assertEqual(caught.exception.status, 422)


if __name__ == '__main__':
    unittest.main()
