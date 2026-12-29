"""Path-independent synthetic fixtures. No game images or save data."""
from importlib import import_module
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from sgp12.rom import sha
from sgp131 import ui_verify

m = import_module(__package__)
HERE = Path(__file__).resolve().parent
BASE = 0x023CF100
LABELS = struct.pack('<48H', 23, 0xffff, *([0]*46))*8
SYMBOLS = dict(choose=BASE+1, gate=BASE+21, issue=BASE+35)
PARTS = (bytes(range(96)), SYMBOLS)


class Bus:
    """Read-only image interface over disjoint native regions and synthetic overlays."""
    mapped = ((0x02000000, 0x100, 0x60000), (0x023CE900, 0x60200, 4096),
              (0x023D5D64, 0x61300, 32), (0x023D7BC0, 0x61320, 12),
              (0x02062000, 0x64000, 0x400))
    records = tuple(range(129))
    files = [(0x61400, 0x64000)]
    arm, chunk, offset = ui_verify.Image.arm, ui_verify.Image.chunk, ui_verify.Image.offset

    def __init__(self, raw):
        self.raw = raw

    def overlay(self, index):
        return self.chunk(0x61400+64*index, 64)

    def change(self, address, value=1):
        p = self.offset(address, 1)
        return Bus(self.raw[:p]+bytes((self.raw[p]^value,))+self.raw[p+1:])

    def scene(self, index=54, offset=0, refs=(0x023cf500,0x023cf800)):
        data = bytearray(self.raw)
        struct.pack_into('<'+'I'*len(refs), data, 0x61400+64*index+offset, *refs)
        return Bus(bytes(data))


def fixture(lang):
    data = bytearray(0x64400)
    image = Bus(data)
    for address, encoded in [
        (0x02000df4,'206b0028'), (0x0205d574,'fff76aff'), (0x0200604c,'18b581b0041c'),
        (0x0205d5d6,'071c301c291c3a1c00f01dfa'),
        (0x0205d44c,'101c7047'), (0x023d5d64,'606a007f042801d1152000e01020400270472076606a007f042800d070bd7047'),
        (0x023ce900,'01020304'), (0x023cf0fc,'10203040'),
    ]:
        blob = bytes.fromhex(encoded)
        p = image.offset(address,len(blob))
        data[p:p+len(blob)] = blob
    struct.pack_into('<3I',data,0x61320,0x32435255,2,('EN','IT','FR','ES','DE').index(lang))
    return Bus(bytes(data))


class Movement(unittest.TestCase):
    def setUp(self):
        image = self.before = fixture('IT')
        self.enterContext(patch.multiple(m, OWNER_SHA=sha(image.arm(0x023ce900,4096)),
            CODE_SHA=sha(PARTS[0]), ENTRIES=SYMBOLS, SIZE=len(PARTS[0]),
            ROUTINES=tuple((a,n,sha(image.arm(a,n))) for a,n,_ in m.ROUTINES),
            CALLERS=tuple((a,n,sha(image.arm(a,n))) for a,n in ((0x02000d50,0x114),(0x0205d4b4,348)))))

    def install(self, image, lang='IT'):
        edits=m.edits(image,lang,PARTS,LABELS)
        self.assertEqual(len(edits),4)
        buf=bytearray(image.raw)
        for _,p,v in edits:buf[p:p+len(v)]=v
        return Bus(bytes(buf))

    def test_languages(self):
        for lang in ('EN','IT','FR','ES','DE'):
            before=fixture(lang)
            after=self.install(before,lang).scene()
            m.verify(after,lang,PARTS,LABELS)
            m.check_owner(before,after,PARTS,LABELS)
            self.assertEqual(after.arm(BASE,2048),PARTS[0].ljust(1024,b'\0')+LABELS+bytes(256))
            self.assertEqual(ui_verify._branch(0x02000df4,after.arm(0x02000df4,4)),SYMBOLS['gate']-1)
            self.assertEqual(after.arm(0x0205d574,4), bytes.fromhex('fff76aff'))
            self.assertEqual(after.arm(0x0205d5d6,6), bytes.fromhex('021c301c291c'))
            self.assertEqual(ui_verify._branch(0x0205d5dc,after.arm(0x0205d5dc,4)),SYMBOLS['issue']-1)
            self.assertEqual(after.arm(0x0205d5e0,2), bytes.fromhex('071c'))
            with self.assertRaises(ValueError):self.install(after,lang)
        with self.assertRaises(ValueError):self.install(self.before,'EN')

    def test_callers_owner_and_rollback(self):
        after=self.install(self.before).scene()
        for address in (0x02000d51,0x02000df4,0x02000df8,0x0205d574,0x0205d578,
                        0x0205d5d6,0x0205d5df,0x0205d5e1,0x0205d5e2,0x0205da24,0x0205c79c,
                        0x0206214c,0x0206234c,0x0205d44c,0x0200604c,0x023d5d64,0x023ce900,0x023cf0ff,
                        BASE,BASE+len(PARTS[0]),0x023cf4ff,0x023cf500,0x023cf7ff,
                        0x023cf800,0x023cf880,0x023cf8ff):
            with self.subTest(address=hex(address)):
                with self.assertRaises(ValueError):self.install(self.before.change(address))
                with self.assertRaises(ValueError):m.verify(after.change(address),'IT',PARTS,LABELS)
        with self.assertRaises(ValueError):
            m.check_owner(self.before,after.change(0x023cf880),PARTS,LABELS)

    def test_illegal_references(self):
        with self.assertRaises(ValueError):self.install(self.before.scene())
        done=self.install(self.before)
        for altered in (done,done.scene(53),done.scene(offset=1),done.scene().scene(55),
                        done.scene(refs=(0x023cf800,)),done.scene(refs=(0x023cf500,0x023cf800,0x023cf804))):
            with self.assertRaises(ValueError):m.verify(altered,'IT',PARTS,LABELS)

    def test_body_and_layout(self):
        self.before.files=[(0x601ff,0x60203)]
        with self.assertRaises(ValueError):self.install(self.before)
        clean=fixture('IT')
        for labels in (b'',bytes(768),LABELS[:-1],LABELS[:-1]+b'\1'):
            with self.assertRaises(ValueError):m.edits(clean,'IT',PARTS,labels)
        for parts in ((PARTS[0][:-1],SYMBOLS), (bytes(96),SYMBOLS),
                      (PARTS[0],SYMBOLS|{'gate':BASE+22})):
            with self.assertRaises(ValueError):m.edits(clean,'IT',parts,LABELS)


class Decisions(unittest.TestCase):
    def test_native_host(self):
        with tempfile.TemporaryDirectory() as work:
            exe=Path(work)/'walk'
            subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',
                            str(HERE/'test_walk.c'),'-o',exe],cwd=work,check=True)
            subprocess.run([exe],cwd=work,check=True)


if __name__=='__main__':unittest.main()
