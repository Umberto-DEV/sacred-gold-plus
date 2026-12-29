from pathlib import Path
import hashlib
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
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp) / 'oak'
            src = body.replace('/* NATIVE */', native_controller()).replace('/* CONTROLLER */', controller)
            subprocess.run(['clang','-std=c11','-Oz','-Wall','-Wextra','-Werror','-I',str(HERE),
                            '-x','c','-','-o',str(host)], input=src, text=True, check=True)
            result = subprocess.run([host], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_oak(self):
        self.host((HERE / 'test_oak.c').read_text(), '#include "rule_menu.c"')

    def test_composition(self):
        menu = module('oak_menu', HERE / 'rule_menu.py')
        program = bytes(range(20))
        entries = dict(zip(('game_rules_read','game_rules_main','rules_panel_step',
                            'rules_panel_draw','rules_text'),range(0x023ca601,0x023ca615,4)))
        menu.LINKED = (hashlib.sha256(program).hexdigest(),entries.copy())
        memory = bytearray(0x400000)
        callback = 0x3d9f54
        struct.pack_into('<I',memory,callback,0x023d9ea3)

        class Fixture:
            def offset(self,addr,n):
                return addr-0x02000000
            def arm(self,addr,n):
                off = self.offset(addr,n)
                return memory[off:off+n]
            def overlay(self,idx):
                return bytes([idx])

        image = Fixture()
        def digest(b):
            return hashlib.sha256(b).hexdigest()
        menu.ROOT_SHA = digest(image.arm(0x023d9000,0xf60))
        menu.SAVE_SHA = digest(image.arm(0x020272b0,60))
        menu.SHINY_SHA = digest(image.arm(0x023c9100,8192))
        menu.OV36_SHA = digest(bytes([36]))
        def prepare(code=program, symbols=entries, bank=b'packed'):
            return menu.plan(image,(code,symbols),bank)
        self.assertEqual([(o,data) for name,o,data in prepare()],
                         [(0x3ca600,program),(0x3cad40,b'packed'),
                          (callback,struct.pack('<I',0x023ca605))])
        for offset in (callback,0x272b1,0x3d9010,0x3c9101,0x3cb0df,0x3ca600):
            memory[offset] ^= 1
            with self.assertRaises(ValueError):
                prepare()
            memory[offset] ^= 1
        with self.assertRaises(ValueError):
            prepare(bytes(len(program)))
        with self.assertRaises(ValueError):
            prepare(symbols=dict(entries,game_rules_main=0x023ca609))
        with self.assertRaises(ValueError):
            prepare(bank=bytes(0x3cd))

    def test_language_bank(self):
        menu = module('oak_menu', HERE / 'rule_menu.py')
        alphabet = sorted(set("0123456789"+"".join(sum(menu.LABELS.values(), ()))))
        table = {c:257+i for i,c in enumerate(alphabet)}
        for lang in ('IT','EN','FR','ES','DE'):
            with self.subTest(lang=lang):
                lines = menu.lines(lang)
                bank = menu.encode(lines, table, bytes([6])*509)
                self.assertEqual(len(lines),45)
                if lang=='IT':self.assertIn('nella Borsa',lines[38])
                # Five help lines share the in-game pool with labels and controls.
                self.assertLessEqual(sum(map(len,lines[34:39])),132)
                self.assertLessEqual(len(bank), 0x38c)
                for i, offset in enumerate(struct.unpack_from('<45H',bank)):
                    actual = bank[offset:bank.index(b'\0',offset)]
                    self.assertEqual([x+256 for x in actual]+[65535],[table[ch] for ch in lines[i]]+[65535])
                with self.assertRaises(ValueError):
                    menu.encode(lines,table,bytes([16])*509)
                with self.assertRaises(ValueError):
                    menu.encode(['A'*13]*45,table,bytes(509))
                over = ['A'*28+str(i) for i in range(45)]
                over[2]='→'
                with self.assertRaisesRegex(ValueError,'text uses'):
                    menu.encode(over,table,bytes([3])*509)
                with self.assertRaises(ValueError):
                    menu.encode(lines,dict(table,X=42),bytes([6])*509)


if __name__ == '__main__':
    unittest.main()
