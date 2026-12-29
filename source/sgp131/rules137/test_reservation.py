"""Synthetic archive and native indirection tests. No game inputs."""
import struct
import unittest
from unittest.mock import patch

from ndspy import fnt
from ndspy.narc import NARC

from sgp12.rom import sha
from sgp13 import event_flags
from . import reservation as guard


def directory():
    def leaf(n):
        return fnt.Folder(files=['2'], firstID=n)
    root = fnt.Folder(folders=[
        ('0', fnt.Folder(folders=[('1', leaf(141)), ('3', leaf(161))])),
        ('1', fnt.Folder(folders=[('8', leaf(311))]))])
    return fnt.save(fnt.Folder(folders=[('a', root)]))


def narc(members):
    arc = NARC()
    arc.endiannessOfBeginning = '>'
    arc.files = members
    return bytes(arc.save())


class Fixture:
    fnt = 0
    fnt_bytes = len(directory())

    def __init__(self):
        self.data = {141: [b''] * 965, 161: [b''] * 491, 311: [b''] * 11}
        self.data[141][131] = b'unchanged'

    def chunk(self, pos, size):
        return directory()

    def file(self, i):
        return narc(self.data[i])


class Reservation(unittest.TestCase):
    def setUp(self):
        self.image = Fixture()
        pins = {i: sha(self.image.file(i)) for i in self.image.data}
        for obj, attr, value in ((guard, 'PINS', pins), (guard, 'SCRIPT_131', sha(b'unchanged')),
                                 (event_flags, 'FAMILY_CENSUS_SHA256', sha(b'[]'))):
            context = patch.object(obj, attr, value)
            context.start()
            self.addCleanup(context.stop)

    def test_exact_identity(self):
        self.assertEqual(guard._archives(self.image), 1467)
        with patch.object(fnt.Folder, 'idOf', return_value=141):
            with self.assertRaisesRegex(ValueError, 'ID'):
                guard._archives(self.image)
        self.image.data[161].pop()
        self.image.data[311].append(b'')
        with self.assertRaisesRegex(ValueError, 'count'):
            guard._archives(self.image)

    def test_final_pair_both_alignments(self):
        for i in self.image.data:
            for value in (0x415c, 0x415d):
                for pad in (b'', b'x'):
                    with self.subTest(i=i, value=value, pad=pad):
                        self.image.data[i][-1] = pad + struct.pack('<H', value)
                        with self.assertRaisesRegex(ValueError, 'rules variable'):
                            guard._archives(self.image)
                        self.image.data[i][-1] = b''

    def test_same_size_substitution(self):
        self.image.data[141][131] = b'substitute'[:9]
        with self.assertRaisesRegex(ValueError, '131'):
            guard._archives(self.image)
        self.image.data[141][131] = b'unchanged'
        self.image.data[311][-1] = b'changed'
        with self.assertRaisesRegex(ValueError, 'archive digest'):
            guard._archives(self.image)

    def test_adjacent_hf02_and_family(self):
        self.image.data[161][100] = b'\x5eA'
        with self.assertRaisesRegex(ValueError, 'event flags variable'):
            guard._archives(self.image)
        self.image.data[161][100] = b'\x2ea'
        guard.PINS[161] = sha(self.image.file(161))
        with self.assertRaisesRegex(ValueError, 'family census'):
            guard._archives(self.image)

    def test_mira_is_only_permitted_delta(self):
        first = bytearray(0x8e1)
        struct.pack_into('<H', first, 0x375, 0x7aa - 0x379)
        struct.pack_into('<h', first, 0x8db, 0x1bf - 0x8df)
        first[0x381:0x38c] = first[0x7b0:0x7bb] = bytes(range(11))
        self.image.data[141][260] = first
        guard.PINS[141] = sha(self.image.file(141))
        second = bytearray(first)
        struct.pack_into('<H', second, 0x375, 2)
        struct.pack_into('<3HBi', second, 0x7b0, 32, 0x3fe6, 28, 0, 0x1bf - 0x7bb)
        second[0x8d6] = 10
        struct.pack_into('<h', second, 0x8db, 0x7b0 - 0x8df)
        self.image.data[141][260] = second
        with patch.object(guard, 'MIRA', sha(second)):
            self.assertEqual(guard._archives(self.image), 1467)
            second[-1] = 3
            with self.assertRaisesRegex(ValueError, 'Mira'):
                guard._archives(self.image)

    def test_native_dispatch_and_index(self):
        hf = event_flags
        sites = (hf.GETTER, hf.VAR_GET, hf.SET_VAR)
        sizes = {0x020272c8: 36, hf.GET_VAR_POINTER: 56, 0x02040438: 88, 0x020503b8: 272}
        spans = {addr: bytes(size) for addr, size in sizes.items()}
        spans.update({addr: hf.entry_hook(addr, hf.BASE + 24) for addr in sites})
        spans[hf.TRAMPOLINE] = bytes(8)
        owner = bytearray(spans[0x020503b8])
        off = hf.GETTER - 0x020503b8
        owner[off:off+8] = spans[hf.GETTER]
        spans[0x020503b8] = owner
        pins = {hex(addr): dict(bytes=n, sha256=sha(bytes(n))) for addr, n in sizes.items()}
        self.image.arm = lambda addr, n: spans[addr][:n]
        with patch.object(guard.json, 'loads', return_value={'EN': {'arm9': pins}}):
            self.assertEqual(guard.check(self.image), 1467)
            for site in sites:
                with patch.dict(spans, {site: hf.entry_hook(site, hf.TRAMPOLINE)}):
                    with self.assertRaisesRegex(ValueError, 'dispatch'):
                        guard.check(self.image)
            for site in (*sizes, hf.TRAMPOLINE):
                corrupt = bytearray(spans[site])
                corrupt[0x020504a4 - site if site == 0x020503b8 else 0] = 1
                with patch.dict(spans, {site: corrupt}):
                    with self.assertRaisesRegex(ValueError, 'native access'):
                        guard.check(self.image)
