from pathlib import Path
import os
import importlib.util
import struct
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
from sgp131.ui_compile import SOURCE
OPTIONS = SOURCE / "features/options/sorgenti"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def native_controller():
    text = (OPTIONS / 'continua_domanda.c').read_text()
    start = text.index('static u32 cont_main(')
    return text[start:text.index('\n}', start)+2]


class NewGame(unittest.TestCase):
    def host(self, body, controller):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            host = Path(tmp) / 'oak'
            src = body.replace('/* NATIVE */', native_controller()).replace('/* CONTROLLER */', controller)
            extra=['-fsanitize=address,undefined','-fno-sanitize-recover=all'] if os.environ.get('SGP_OAK_SAN')=='1' else []
            subprocess.run(['clang',*extra,'-std=c11','-Oz','-Wall','-Wextra','-Werror','-I',str(HERE),
                            '-x','c','-','-o',str(host)], input=src, text=True, check=True)
            result = subprocess.run([host], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_oak(self):
        self.host((HERE / 'test_oak.c').read_text(), '#include "rule_menu.c"')

    def test_limits(self):
        menu = module('oak_menu', HERE / 'rule_menu.py')
        lines=list(menu.lines('ES'))
        alphabet=sorted(set(''.join(lines)))
        table={c:257+i for i,c in enumerate(alphabet)}
        widths=bytes([5])*509
        self.assertEqual(menu.sheet_units(lines)['challenge'],176)
        lines[49]+='.'
        with self.assertRaisesRegex(ValueError,'Settings string pool'):
            menu.encode(lines,table,widths)
        lines[49]=lines[49][:-1]
        lines[15]='A'*20
        with self.assertRaisesRegex(ValueError,'Settings value'):
            menu.encode(lines,table,widths)
        lines[15]='A'
        lines[46]='A'*35
        with self.assertRaisesRegex(ValueError,'label/value overlap'):
            menu.encode(lines,table,widths)
        self.assertEqual(menu.lines('IT')[3:8],('EV e IV','IV massimi','IV allenatori','Guadagni EV','EV allenatori'))
        self.assertEqual(menu.lines('IT')[45:48],('Sfida','IV allenatori/selvatici','EV allenatori/selvatici'))
        self.assertEqual(menu.lines('IT')[15],'Starter+Catture')

    def test_language_bank(self):
        menu = module('oak_menu', HERE / 'rule_menu.py')
        alphabet = sorted(set("0123456789"+"".join(sum(menu.LABELS.values(), ()))))
        table = {c:257+i for i,c in enumerate(alphabet)}
        for lang in ('IT','EN','FR','ES','DE'):
            with self.subTest(lang=lang):
                lines = menu.lines(lang)
                bank = menu.encode(lines, table, bytes([5])*509)
                self.assertEqual(len(lines),50)
                if lang=='IT':self.assertIn('nella Borsa',lines[38])
                # Five help lines share the in-game pool with labels and controls.
                self.assertLessEqual(sum(map(len,lines[34:39])),132)
                self.assertLessEqual(len(bank), 1152)
                for i, offset in enumerate(struct.unpack_from('<50H',bank)):
                    actual = bank[offset:bank.index(b'\0',offset)]
                    self.assertEqual([x+256 for x in actual]+[65535],[table[ch] for ch in lines[i]]+[65535])
                with self.assertRaises(ValueError):
                    menu.encode(lines,table,bytes([16])*509)
                with self.assertRaises(ValueError):
                    menu.encode(['A'*13]*50,table,bytes(509))
                over = ['A'*28+str(i) for i in range(50)]
                over[2]='→'
                with self.assertRaisesRegex(ValueError,'text uses'):
                    menu.encode(over,table,bytes([3])*509)
                with self.assertRaises(ValueError):
                    menu.encode(lines,dict(table,X=42),bytes([5])*509)


if __name__ == '__main__':
    unittest.main()
