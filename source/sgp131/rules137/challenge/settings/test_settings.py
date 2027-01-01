"""Host tests for the generated controller and renderer. No cartridge inputs."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from sgp131.rules137.settings import variant as base
from . import variant as v

D = Path(__file__).resolve().parent


def run(body):
    with tempfile.TemporaryDirectory(dir=D) as tmp:
        exe = Path(tmp)/'host'
        subprocess.run(['clang','-I',base.UI,'-std=c11','-Wall','-Wextra','-Werror',
                        '-x','c','-','-o',exe],input=body,text=True,check=True)
        return subprocess.check_output([exe],text=True).strip()


def options(mod):
    owners = mod.owners()
    gate = owners[owners.index('static unsigned rule_gate('):owners.index('static int rule_options(')]
    return run(mod.controller()+'\n'+base.owner_test(owners)+'\n#define RULE_EV(x) (x)\n'+
               gate+(D/'test_options.c').read_text())


class TestSettings(unittest.TestCase):
    def test_options(self):
        self.assertEqual(options(v), '65536 transitions, 256 activations, 256 invalid tags')

    def test_packed_settings_in_all_locales(self):
        from localization.catalogue import ui_catalogue
        from .check_widths import layout
        from .geometry import menu, pace
        # The real catalogue headers and copy, using a synthetic five-pixel
        # font. The build operator repeats this with the native font and NARC.
        copy = ui_catalogue()
        widths = bytes([5])*509
        for locale, rows in menu.LABELS.items():
            with self.subTest(locale=locale):
                text = ''.join(e['text'][locale] for e in copy['entries'])
                chars = sorted(set(text+''.join(rows)+''.join(pace.LABELS[locale])))
                table = {ch:i for i,ch in enumerate(chars,257)}
                def encode(s):
                    return [table[ch] if ch!='\n' else 0xe000 for ch in s]+[65535]
                rec = layout(copy,locale,widths,table,encode)
                self.assertEqual(rec['plans'],70932)
                self.assertLessEqual(rec['peak'],352)
                self.assertGreaterEqual(rec['peak'], 2*sum(
                    1+len(rows[i]) for i in (3,45,4,15,46,16,6,18,47,19,48,49,27)))

    def test_owner_store(self):
        body = v.owners()
        gate = body[body.index('static unsigned rule_gate('):body.index('static int rule_options(')]
        masks = body[body.index('static U32 onmask('):body.index('static U32 ogaddress(')]
        store = body[body.index('static void ostore('):body.index('/* Every refusal publication')]
        driver = (D/'test_store.c').read_text().replace('/* STORE */',masks+store)
        src = v.controller()+base.owner_test(body)+'\n#define RULE_EV(x) (x)\n'+gate+driver
        self.assertEqual(run(src), '65536 store decisions, 256 unknown tags unchanged')

    def test_repeated_inputs_and_starter(self):
        # Keep D's full 128x128 Custom matrix, adapting only the two row-0
        # movements: pressing Right while already in Custom now enters Challenge.
        body = v.patch(base.local('test_controller.c'),
            ('press(&a,SETTINGS_A);edit(&a,0,1);', '''press(&a,SETTINGS_A);
        if(!(before&64))press(&a,SETTINGS_RIGHT);
        press(&a,SETTINGS_DOWN);'''),
            ('edit(&a,0,dest&64);', 'if(!(dest&64))press(&a,SETTINGS_LEFT);'))
        self.assertEqual(run(v.controller()+body), '16384 transitions ok')

    def test_reviewed_locations(self):
        body = v.owners()
        self.assertIn('0x023C8E21u)(save,0)', body)
        self.assertIn('if((f&0x60000u) && !rule_options(id.fs))return 0;', body)
        self.assertIn('if((f&0x30000u) && rule_gate(s,rule_word(id.save),rule_starter(id.save),id.save))return 0;', body)
        self.assertIn('if(reason && reason<=4)state->rules.cursor=39+reason;', body)
        self.assertIn('WORD(save+0x2305c)==0xde4 && WORD(0x021D2228u)==save', body)
        self.assertIn('!HALF(save+0xe54) && !(BYTE(save+0x10e1)&4)', body)
        self.assertNotIn('rules.value>127', body)
        self.assertIn('!s->rules.page && s->awaiting_apply==1', body)
        run(base.local('test_field.c').replace('#include "field.c"',base.local('field.c')))


if __name__ == '__main__':
    unittest.main()
