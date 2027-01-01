"""Exercise the input IRQ emitted by the complete localized Options scene."""

from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sgp12.rom import sha
from sgp131 import guide_content, ui_compile
from sgp131.rules137.options_hg import scena
from sgp131.rules137.options_hg.test_options_hg import host_run


LANGUAGES = ('IT', 'EN', 'FR', 'ES', 'DE')
DRIVER = Path(__file__).with_name('test_input_irq.c')
EXPECTED = 'IRQ lifecycle, guarded 6/2 cadence, VBlank sliding and 4096 CRC splits OK'


class Glyphs(dict):
    def __missing__(self, char):
        value = len(self) + 257
        if value > 509:
            raise AssertionError('Synthetic character map is full')
        self[char] = value
        return value


def generated(language, charmap):
    """Use a different deterministic synthetic charset for each language."""
    glyphs = Glyphs()
    glyphs[language[0]]
    glyphs[language[1]]
    codec = SimpleNamespace(carica_charmap=lambda path: (glyphs, None))
    original_module = scena.ui.module

    def module(path, name):
        return codec if Path(path).name == 'codifica_testo.py' else original_module(path, name)

    with patch.object(guide_content, 'CHARMAP_SHA256', sha(charmap.read_bytes())), \
         patch.object(scena.ui, 'module', side_effect=module):
        return scena.scene_source(ui_compile.SCENE_UNITS, 0x023c0000, language=language, charmap=charmap)


def one(pattern, text):
    matches = list(re.finditer(pattern, text, re.M | re.S))
    if len(matches) != 1:
        raise AssertionError(f'Expected one emitted block: {pattern}')
    return matches[0]


def emitted_irq(text):
    return one(r'(^enum \{ VB_TASK\b.*?)(?=^static UiSceneResult sc_hold\([^;\n]+;)', text)[1]


def emitted_crc(text):
    table = one(r'hg_crc:\\n\.word ([0-9,]+)\\n\.size hg_crc,', text)[1]
    words = [int(value) for value in table.split(',')]
    if len(words) != 32:
        raise AssertionError('Expected the factored byte CRC table')
    definition = 'const unsigned hg_crc[32]={' + ','.join(f'{word}u' for word in words) + '};\n'
    return definition + one(r'^(static unsigned rcrc\([^\n]+\n.*?^\})', text)[1] + '\n'


def check_native_addresses(test, source):
    # Validate presence and address kind in each generated language. The
    # installer belongs to the ROM-specific preimage checks.
    def address(name):
        return int(one(rf'^#define {name} [^\n]*?\b(0x[0-9a-fA-F]+)', source)[1], 16)

    for name in ('VB_CREATE', 'VB_DESTROY'):
        test.assertTrue(0x02000000 < address(name) < 0x02400000 and address(name) & 1, name)
    test.assertNotEqual(address('VB_CREATE'), address('VB_DESTROY'))
    for name in ('B_DISABLE', 'B_RESTORE'):
        test.assertTrue(0x02000000 < address(name) < 0x02400000 and not address(name) & 3, name)
    test.assertNotEqual(address('B_DISABLE'), address('B_RESTORE'))
    test.assertTrue(0x02000000 <= address('SC_SYS') <= 0x023fff98 and not address('SC_SYS') & 3)
    test.assertEqual(address('VB_KEY'), 0x04000130)
    test.assertEqual(address('VB_SHARED'), 0x027fffa8)
    test.assertRegex(source, r'(?m)^#define VB_Q\s+SW\(SC_SYS\s*\+\s*0x1[cC]u?\)')


def check_routes(test, source):
    test.assertNotRegex(source, r'SW\(SC_SYS\s*\+\s*0x30u?\)\s*=(?!=)')
    main = one(r'(^UiSceneResult ui_scene_main\([^;\n]+\) \{\n.*?^\})', source)[1]
    options, guide = main.split('  result=sc_guide_input', 1)
    test.assertLess(options.index('SC_CONSUME('), options.index('vb_take('))
    test.assertLess(options.index('vb_take('), options.index('result=settings_scene_input'))
    test.assertEqual(options.count('vb_take('), 2)
    test.assertIn('vb_take(c,eligible?3u:0u,mode,&mapped,&repeated)', options)
    test.assertIn('unsigned cadence=eligible?(a->model.cursor.depth<2?3u:1u):0u;', options)
    test.assertIn('vb_take(c,cadence,mode,&mapped,&repeated)', options)
    test.assertRegex(options, r'(?s)SETTINGS_ROOT && !a->model.notice && !a->model.awaiting_apply && !a->model.release_gate;[^{}]*vb_take\(')
    test.assertRegex(options, r'c->bg.front<2 && !a->model.release_gate;[^{}]*vb_take\(')
    test.assertIn('vb_epoch(c);', guide)
    for name in ('sc_close', 'sc_hold', 'ui_scene_exit'):
        function = one(rf'^(?:static )?UiSceneResult {name}\([^;\n]+\) \{{\n.*?^\}}', source)[0]
        test.assertIn('vb_drop(c)', function)
        if name == 'ui_scene_exit':
            test.assertLess(function.index('vb_drop(c)'), function.index('ui_bg_retire('))


class OptionsInputIrqTests(unittest.TestCase):
    def test_localized_scenes_emit_the_complete_irq_path(self):
        payloads = set()
        with tempfile.TemporaryDirectory(prefix='options-irq-test-') as name:
            root = Path(name)
            for language in LANGUAGES:
                with self.subTest(language=language):
                    charmap = root / language
                    charmap.write_text(f'Synthetic characters for {language}\n')
                    source = generated(language, charmap)
                    payloads.add(one(r'hg_txt:\\n\.byte ([0-9,]+)', source)[1])
                    check_native_addresses(self, source)
                    check_routes(self, source)
                    if language == 'IT':
                        without_destroy = re.sub(r'(?m)^#define VB_DESTROY [^\n]+\n', '', source, count=1)
                        with self.assertRaises(AssertionError):
                            check_native_addresses(self, without_destroy)
                        with self.assertRaises(AssertionError):
                            check_routes(self, source + '\nSW(SC_SYS+0x30)=1;\n')
                    irq, crc = emitted_irq(source), emitted_crc(source)
                    slide = one(r'(^static void hg_slide\(.*?^\})', source)[1]
                    slide = slide.replace('(volatile BHalf *)(0x0600f000+b->front*2048)', 'maps[b->front]')
                    # Stub addresses/registers, but execute the emitted C bodies.
                    driver = DRIVER.read_text().replace('/* INNESTO */', irq).replace('/* CRC */', crc)
                    driver = driver.replace('/* SCORRIMENTO */', slide)
                    runs = (('-O2',), ('-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all'))
                    for flags in runs:
                        self.assertEqual(host_run(driver, ('-Wno-pointer-to-int-cast', *flags)), EXPECTED)
                    args = ['clang', '--target=armv5te-none-eabi', '-mcpu=arm946e-s', '-mthumb', '-std=c11',
                            '-ffreestanding', '-fsyntax-only', '-Werror', '-x', 'c', '-',
                            '-DUI_SCENE_WORK_CALLS=64', '-DUI_SCENE_GLYPH_BUDGET=8', '-DUI_SCENE_LAST_START_LINE=240',
                            '-DSGP_UI_COMPACT_HEAP=1', '-DSGP_UI_SCENE_PHYSICAL_CONSUME=0x023d6f01',
                            '-DSGP_UI_SCENE_PHYSICAL_ACK=0x023d6e91']
                    result = subprocess.run(args, input=source, text=True, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(payloads), len(LANGUAGES))


if __name__ == '__main__':
    unittest.main()
