"""Round-trip both sides of the first-setup text interface without a game image."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from sgp131.rules137.challenge.menu import rule_menu
from sgp131.rules137.first import first_text
from sgp131.rules137.options_hg.input import testi


HOST = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned short u16;
static unsigned char bank[1536];
#define FIRST_TEXT_DATA bank
#include "first_text.h"

static void check(unsigned index) {
    u16 glyphs[49];
    memset(glyphs, 0, sizeof(glyphs));
    unsigned n = first_read(index, glyphs, 48);
    assert(n && n < 48 && glyphs[n] == 65535 && !glyphs[n + 1]);
    for (unsigned j = 0; j < n; ++j) {
        assert(glyphs[j] > 256 && glyphs[j] <= 509);
        putchar(glyphs[j] - 256);
    }
    putchar(0);
    memset(glyphs, 0, sizeof(glyphs));
    assert(!first_read(index, glyphs, n) && !glyphs[n]);
    assert(first_read(index, glyphs, n + 1) == n && glyphs[n] == 65535);
}

int main(void) {
    static const unsigned counts[] = {2,2,3,4,2,2,2,2,20,5,2,3};
    u16 out[48];
    assert(fread(bank, 1, sizeof(bank), stdin) == sizeof(bank));
    check(FIRST_TITLE);
    check(FIRST_VERSION);
    for (unsigned r = 0; r < 12; ++r) check(first_label(r));
    for (unsigned r = 0; r < 12; ++r) check(first_hint(r, 0));
    for (unsigned e = 1; e <= 4; ++e) check(first_hint(11, e));
    for (unsigned r = 0; r < 12; ++r) {
        for (unsigned v = 0; v < counts[r]; ++v) check(first_choice(r, v));
        assert(!first_read(first_choice(r, counts[r]), out, 48));
        assert(!first_read(first_choice(r, ~0u), out, 48));
    }
    assert(!first_read(first_choice(12, 0), out, 48));
    assert(!first_read(first_label(12), out, 48));
    assert(!first_read(first_hint(12, 0), out, 48));
    assert(!first_read(first_hint(0, 5), out, 48));
    assert(!first_read(FIRST_TITLE, out, 0));
    assert(!first_read(FIRST_VERSION, NULL, 48));
    bank[14] = bank[15] = 0;
    assert(!first_read(FIRST_TITLE, out, 48));
    bank[14] = (FIRST_CAPACITY - 1) & 255;
    bank[15] = (FIRST_CAPACITY - 1) >> 8;
    bank[FIRST_CAPACITY - 1] = 1;
    bank[FIRST_CAPACITY] = 0;
    assert(!first_read(FIRST_TITLE, out, 48));
    return 0;
}
"""


class FirstTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.locales = ('IT', 'EN', 'FR', 'ES', 'DE')
        cls.words = {lang: first_text.lines(lang) for lang in cls.locales}
        alphabet = sorted(set(''.join(line for words in cls.words.values() for line in words)))
        cls.table = {char: i + 257 for i, char in enumerate(alphabet)}
        cls.widths = bytes([5]) * 509

    def test_labels_and_choices_match_options(self):
        for lang, words in self.words.items():
            with self.subTest(lang=lang):
                rules = rule_menu.lines(lang)
                self.assertEqual(len(words), 79)
                self.assertEqual(words[1], 'SGP v1.3.7')
                self.assertNotIn('1.1', ''.join(words))
                self.assertNotIn('SELECT', ''.join(words))
                self.assertEqual(words[4:6], rules[3:5])
                self.assertEqual(words[26:30], rules[40:44])
                self.assertEqual(words[34:37], (rules[9], rules[10], rules[45]))
                self.assertIn(rules[45], words[16])
                self.assertIn('31 DV' if lang == 'DE' else '31 IV', words[16])
                self.assertIn('0 FP' if lang == 'DE' else '0 EV', words[16])
                self.assertEqual(words[37:41], (*rules[12:15], first_text.BOTH[lang]))
                self.assertEqual(words[41:49], (rules[12], rules[16], rules[17], rules[18],
                                                rules[12], rules[19], rules[11], rules[10]))
                self.assertEqual(words[49:69], tuple(str(i) for i in range(1, 21)))
                self.assertEqual((words[11], *words[69:74]), testi.COLORS[lang])

    def test_reader(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / 'first_reader'
            subprocess.run(['clang', '-Wall', '-Wextra', '-Werror', '-std=c11', '-O2',
                            '-I', str(Path(__file__).parent), '-x', 'c', '-', '-o', str(exe)],
                           input=HOST, text=True, check=True, timeout=30)
            for lang, words in self.words.items():
                with self.subTest(lang=lang):
                    data = first_text.encode(lang, self.table, self.widths)
                    self.assertLessEqual(len(data), first_text.TEXT_CAPACITY)
                    data = data.ljust(first_text.TEXT_SIZE, b'\0')
                    result = subprocess.run([exe], input=data, capture_output=True,
                                            check=True, timeout=5)
                    expected = b''.join(bytes(self.table[c] - 256 for c in line) + b'\0'
                                        for line in words)
                    self.assertEqual(result.stdout, expected)

    def test_refuse_bad_glyphs_and_widths(self):
        for code in (0, 256, 510):
            with self.assertRaisesRegex(ValueError, 'glyphs'):
                first_text.encode('ES', {**self.table, 'í': code}, self.widths)
        with self.assertRaisesRegex(ValueError, 'px'):
            first_text.encode('DE', self.table, bytes([10]) * 509)
        with self.assertRaisesRegex(ValueError, 'catalogue'):
            first_text.encode('IT', self.table, self.widths[:-1])
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            first_text.encode('XX', self.table, self.widths)
