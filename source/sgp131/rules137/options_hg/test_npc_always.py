"""Synthetic cartridge and load-state checks. No ROM or save fixtures."""

from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ndspy import fnt
from sgp12.rom import sha
from sgp13.compiler import compiler_environment, compiler_path

from sgp131.rules137.options_hg import npc_always as stage


HERE = Path(__file__).resolve().parent


def cartridge(old):
    """Build only the structures required by the real immutable Image parser."""
    arm_at, ram = 0x4000, 0x02000000
    static_end = 0x02111860
    spans = ((0x01FF8000, 8192, 0), (0x027E0000, 96, 32), (0x023C8000, 98304, 0))
    table_start = static_end + sum(size for _, size, _ in spans)
    table_end = table_start + 12*len(spans)
    arm_size = table_end-ram
    overlay_at = arm_at+arm_size
    overlay_base = 0x021E5900
    hook = overlay_at+stage.npc.A_CONTESTO-overlay_base
    overlay_size = hook-overlay_at+len(stage.INSTALLED_HOOK)
    fnt_at, fat_at, y9_at = 0x200, 0x800, 0x2000
    two = fnt.Folder(files=[str(i) for i in range(8)], firstID=149)
    three = fnt.Folder(files=[str(i) for i in range(9)], firstID=159)
    names = fnt.save(fnt.Folder([('a', fnt.Folder([('0', fnt.Folder([('2', two), ('3', three)]))]))]))
    data = bytearray(overlay_at+overlay_size)
    struct.pack_into('<4I', data, 0x20, arm_at, ram, ram, arm_size)
    struct.pack_into('<6I', data, 0x40, fnt_at, len(names), fat_at, 4104, y9_at, 4128)
    data[fnt_at:fnt_at+len(names)] = names
    struct.pack_into('<9I', data, arm_at+0xBA0, table_start, table_end, static_end, static_end,
                     overlay_base, 0, 0, 0xDEC00621, 0x2106C0DE)
    for i, span in enumerate(spans):
        struct.pack_into('<3I', data, arm_at+table_start-ram+12*i, *span)
    for i in range(129):
        struct.pack_into('<8I', data, y9_at+32*i, i, 0, 0, 0, 0, 0, i, 0)
    struct.pack_into('<8I', data, y9_at+32, 1, overlay_base, overlay_size, 0, 0, 0, 1, 0)
    struct.pack_into('<2I', data, fat_at+8, overlay_at, overlay_at+overlay_size)
    data[hook:hook+len(stage.INSTALLED_HOOK)] = stage.INSTALLED_HOOK
    resident = arm_at+table_start-ram-spans[-1][1]+stage.npc.BLOCK_BASE-spans[-1][0]
    content = old+stage.TRAILER
    data[resident:resident+len(content)] = content
    return bytes(data), resident, hook


class NpcTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = stage.compile_blobs()
        cls.data, cls.resident, cls.hook = cartridge(cls.old)

    def test_exact_native_build_and_unchanged_trampoline(self):
        self.assertEqual(self.old, (stage.reserve.SOURCE/'sgp12/build/npc/blob.bin').read_bytes())
        self.assertEqual(sha(self.new), stage.NEW_SHA)
        self.assertEqual(self.new[stage.HOOK_OFFSET:], self.old[stage.HOOK_OFFSET:])

    def test_install_preserves_every_other_byte(self):
        result = stage.apply(self.data)
        self.assertEqual(len(result), len(self.data))
        self.assertEqual(result[:self.resident], self.data[:self.resident])
        self.assertEqual(result[self.resident:self.resident+144], self.new)
        self.assertEqual(result[self.resident+128:], self.data[self.resident+128:])
        with self.assertRaisesRegex(ValueError, 'resident blob'):
            stage.apply(result)

    def test_rejects_all_slot_and_hook_regions_before_compile(self):
        probes = (
            (self.hook, 'field hook'), (self.hook+12, 'field hook'),
            (self.hook+15, 'field hook'), (self.resident, 'resident blob'),
            (self.resident+143, 'resident blob'), (self.resident+144, 'padding'),
            (self.resident+0xE2, 'state'), (self.resident+0xFF, 'padding'),
            (self.resident+0x100, 'canary'), (self.resident+0x10F, 'canary'),
        )
        with patch.object(stage, 'compile_blobs') as compiler:
            for at, message in probes:
                data = bytearray(self.data)
                data[at] ^= 1
                with self.subTest(at=at), self.assertRaisesRegex(ValueError, message):
                    stage.apply(bytes(data))
            compiler.assert_not_called()

    def test_rejects_overlay_and_file_overlap(self):
        for at, fmt, value, message in (
            (0x2000+2*32+4, '<3I', (stage.npc.BLOCK_BASE, 0, 16), 'overlaps an overlay'),
            (0x800+2*8, '<2I', (self.resident, self.resident+4), 'overlaps a FAT file'),
        ):
            data = bytearray(self.data)
            struct.pack_into(fmt, data, at, *value)
            with self.subTest(at=at), self.assertRaisesRegex(ValueError, message):
                stage.apply(bytes(data))

    def test_actual_c_policy(self):
        host = stage._sources()[1].split('/* Trampolina'.encode(), 1)[0]
        host = host.replace(b'#include "sgp_chunk.h"', b'''#include "sgp_chunk.h"
static SgpStato host_plus;
#undef SGP_STATO
#define SGP_STATO (&host_plus)''')
        host = host.replace(
            b'#define SGP_NPC_STATO ((volatile SgpNpcStato *)SGP_STATO_NPC_ADDR)',
            b'static SgpNpcStato host_npc;\n#define SGP_NPC_STATO (&host_npc)')
        host = host.replace(b', section(".text")', b'')
        host += (HERE/'test_policy.c').read_bytes()
        cc = compiler_path(stage.COMPILER_SHA)
        sdk = subprocess.check_output(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-path'],
                                      text=True, timeout=5).strip()
        with tempfile.TemporaryDirectory(prefix='npc-test-') as name:
            obj = str(Path(name)/'npc-policy')
            env = {**compiler_environment(), 'TMPDIR': name}
            for flags in (('-O2',), ('-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all')):
                subprocess.run([cc, *flags, '-isysroot', sdk, '-I', str(stage.ORIGINAL_SOURCE.parent), '-x', 'c',
                                '-Wno-int-to-pointer-cast', '-', '-o', obj],
                               input=host, check=True, env=env, timeout=15)
                subprocess.run([obj], check=True, env=env, timeout=15)


if __name__ == '__main__':
    unittest.main()
