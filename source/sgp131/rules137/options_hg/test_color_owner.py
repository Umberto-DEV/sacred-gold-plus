"""Verify the exact generated owner on host and its isolated Thumb size."""

import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unittest

from sgp131.ui_compile import FLAGS
from sgp131.rules137.options_hg import color_owner as owner


HERE = Path(__file__).resolve().parent


def take(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a)]


def harness():
    body = owner.owner()
    header = re.search(r'^#include .+$', body, re.M)[0]
    constants = '''#define U32 SettingsU32
#define U16 SettingsU16
#define U8 SettingsU8
#define ENTRY
#define OW_MAGIC 0x31574F53u
#define DESC ((const SgpSettingsUiDescriptor *)0)
#define CONF ((const SgpShinyConfig *)0)
'''
    identity = take(body, 'typedef struct {U32 app,', 'typedef struct {\n    U32 magic')
    methods = (
        take(body, 'static void ocopy(', 'static int orange('),
        take(body, 'static void ofrom(', 'static int orecordspace('),
        take(body, 'static U32 onmask(', 'static int ocapability('),
        take(body, 'ENTRY U32 settings_owner_capture(', 'static int orequest('),
        take(body, 'static void ostore(', '/* Every refusal publication'),
    )
    driver = (HERE/'test_color_owner.c').read_text().replace('/* GENERATED */', '\n'.join(methods))
    return '\n'.join((owner.e2.controller(), header, constants, identity, driver))


def host(text):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/'host'
        subprocess.run(['clang', '-std=c11', '-O2', '-Werror', '-Wall', '-Wextra',
                        '-Wno-pointer-to-int-cast','-Wno-int-to-pointer-cast',
                        '-x','c','-','-o',str(path)], input=text, text=True, check=True)
        return subprocess.check_output([path],text=True).strip()


def thumb(text):
    obj = subprocess.run(['clang', *FLAGS, '-fno-inline-functions', '-x','c','-c','-','-o','-'],
                         input=text.encode(), check=True, capture_output=True).stdout
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
    begin, size, count, string_section = header[6],header[11],header[12],header[13]
    sections = [struct.unpack_from('<10I',obj,begin+i*size) for i in range(count)]
    at, size = sections[string_section][4:6]
    names = obj[at:at+size]
    return {names[s[0]:].split(b'\0',1)[0].decode():s[5] for s in sections}


class Proof(unittest.TestCase):
    def test_captured_availability_stale_draft_merge_and_store(self):
        self.assertEqual(host(harness()), '65536 raw, 200 saves, stale/invalid/foreign retained')

    def test_exact_base_owner_and_size(self):
        text=owner.e2.owners()
        generated=owner.innesta('start\n'+text+'\nend')
        self.assertEqual(generated,'start\n'+owner.owner()+'\nend')
        with self.assertRaises(ValueError):
            owner.innesta(text+'\n'+text)
        with self.assertRaises(ValueError):
            owner.owner(text.replace('oraw(&o);raw=MONO;', 'bad preimage', 1))
        sizes=[thumb(owner.e2.controller()+src)['.text'] for src in (text, owner.owner())]
        self.assertTrue(0 < sizes[1]-sizes[0] <= 180)
        print(json.dumps(dict(owner_thumb_base=sizes[0], owner_thumb_colore=sizes[1],
                              delta_text=sizes[1]-sizes[0])))


if __name__ == '__main__':
    unittest.main()
