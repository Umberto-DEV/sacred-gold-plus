"""Decode the independent setup help bank without a game image."""
import struct
import unittest
from unittest import mock

from sgp131.rules137.first import first_help, first_text


class FirstHelpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.locales = ('IT', 'EN', 'FR', 'ES', 'DE')
        alphabet = sorted(set(''.join(''.join(first_help.lines(lang)) for lang in cls.locales)))
        cls.table = {char: i + 257 for i, char in enumerate(alphabet)}
        cls.widths = bytes([5]) * 509

    def test_offsets_and_row_order(self):
        for lang in self.locales:
            with self.subTest(lang=lang):
                raw = first_help.encode(lang, self.table, self.widths)
                self.assertLessEqual(len(raw), 1536)
                words = first_help.lines(lang)
                self.assertEqual(len(words), 52)
                for word, start in zip(words, struct.unpack_from('<52H', raw)):
                    self.assertGreaterEqual(start, 104)
                    self.assertEqual(raw[start:raw.index(0, start)],
                                     bytes(self.table[c]-256 for c in word))
                rows = [' '.join(words[i:i+4]) for i in range(4, 52, 4)]
                for i in range(4, 52, 4):
                    self.assertTrue(all(words[i:i+3]))
                self.assertIn('100', rows[1])
                for name in first_text.lines(lang)[35:37]:
                    self.assertIn(name, rows[2])
                for row in (2, 3, 4):
                    self.assertIn('31', rows[row])
                self.assertIn('0 FP' if lang == 'DE' else '0 EV', rows[2])
                self.assertIn('20', rows[8])
                self.assertIn('3', rows[11])

    def test_confirm_and_welcome(self):
        labels = {'IT': 'Conferma', 'EN': 'Apply', 'FR': 'Valider',
                  'ES': 'Confirmar', 'DE': 'Bestätigen'}
        for lang, label in labels.items():
            with self.subTest(lang=lang):
                button, thanks, title, wish = first_help.lines(lang)[:4]
                self.assertEqual(button, label)
                self.assertTrue(thanks and wish)
                self.assertIn('Sacred Gold Plus', title)
                message = ' '.join((thanks, title, wish))
                self.assertNotIn('fan', message.casefold())
                self.assertEqual(message.count('.'), 2)
                if lang == 'IT':
                    self.assertEqual(message, 'Grazie per aver scelto Sacred Gold Plus. Buona avventura.')

    def test_distinct_button_welcome_and_help_widths(self):
        # Mix six- and one-pixel glyphs to fill each region exactly.
        table = {'a': 257, 'b': 258}
        widths = bytes([5]) * 256 + bytes([6, 1]) + bytes([5]) * 251
        for i, limit in enumerate((58, 204, 204, 204, 198)):
            with self.subTest(index=i):
                words = ['a'] * 52
                words[i] = 'a' * (limit // 6) + 'b' * (limit % 6)
                with mock.patch.object(first_help, 'lines', return_value=words):
                    first_help.encode('IT', table, widths)
                    words[i] += 'b'
                    with self.assertRaisesRegex(ValueError, 'px'):
                        first_help.encode('IT', table, widths)

    def test_reject_invalid_inputs(self):
        for code in (0, 256, 510):
            with self.assertRaisesRegex(ValueError, 'glyph'):
                first_help.encode('ES', {**self.table, 'í': code}, self.widths)
        with self.assertRaisesRegex(ValueError, 'px'):
            first_help.encode('DE', self.table, bytes([10]) * 509)
        with self.assertRaisesRegex(ValueError, 'catalogue'):
            first_help.encode('IT', self.table, self.widths[:-1])
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            first_help.lines('XX')
