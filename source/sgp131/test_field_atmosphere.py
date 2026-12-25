"""Synthetic 4-bit wave frames. No ROM, graphics or player state required."""
import struct
import unittest
from unittest.mock import patch

from sgp12.rom import sha
from sgp131 import field_atmosphere as surf


def pixels(frame):
    return [index for value in frame for index in (value & 15, value >> 4)]


class Fixture:
    def __init__(self):
        banks = bytearray(0x1A0000)
        for offset in surf.PALETTES.values():
            struct.pack_into('<16H', banks, offset, *(i * 801 for i in range(16)))
        # Alternate nibble values and leave the first and last rows transparent.
        self.frame = bytes(16) + bytes.fromhex('2143') * 240 + bytes(16)
        self.data = {173: bytes(banks), 268: bytes(0xF44) + self.frame * 6 + bytes(32)}
        self.files = {i: (i << 20, (i << 20) + len(raw)) for i, raw in self.data.items()}

    def file(self, index):
        return self.data[index]

    def apply(self, edits):
        last = 0
        for _, offset, value in sorted(edits, key=lambda row: row[1]):
            index, = [i for i, (start, end) in self.files.items()
                      if start <= offset < offset + len(value) <= end]
            if offset < last:
                raise ValueError('overlap')
            last = offset + len(value)
            pos = offset - self.files[index][0]
            data = self.data[index]
            self.data[index] = data[:pos] + value + data[pos + len(value):]

    def hashes(self):
        return {i: sha(raw) for i, raw in self.data.items()}


class Shoreline(unittest.TestCase):
    def setUp(self):
        self.image = Fixture()
        self.original = self.image.data.copy()
        pins = patch.dict(surf.BEFORE, self.image.hashes())
        pins.start()
        self.addCleanup(pins.stop)

    def test_foam_moves_without_changing_the_rest_frame_or_transparency(self):
        edits = surf.edits(self.image)
        self.assertEqual(self.image.data, self.original)
        self.image.apply(edits)
        data = self.image.file(268)
        self.assertEqual(data[:0x1144], self.original[268][:0x1144])
        self.assertEqual(data[0x1B44:], self.original[268][0x1B44:])
        original = pixels(self.image.frame)
        marks = []
        for start in range(0x1144, 0x1B44, 512):
            result = pixels(data[start:start + 512])
            changed = {i for i, (a, b) in enumerate(zip(original, result)) if a != b}
            self.assertTrue(changed)
            for i in changed:
                self.assertIn(original[i], range(1, 5))
                self.assertEqual(result[i], original[i] + 8)
            marks.append(frozenset(changed))
        self.assertEqual(len(set(marks)), 5)

    def test_only_cherrygrove_has_colored_highlights(self):
        self.image.apply(surf.edits(self.image))
        self.assertEqual(set(surf.PALETTES), {2, 7, 11, 18, 19, 75, 93, 94})
        for bank, offset in surf.PALETTES.items():
            old = struct.unpack_from('<16H', self.original[173], offset)
            new = struct.unpack_from('<16H', self.image.file(173), offset)
            self.assertEqual((old[:5], old[13:]), (new[:5], new[13:]))
            if bank == 2:
                self.assertTrue(all(new[i + 8] != old[i] for i in range(1, 5)))
                self.assertTrue(all(0 <= c < 0x8000 for c in new))
            else:
                self.assertEqual(new[:9], old[:9])
                self.assertEqual(new[9:13], old[1:5])

    def test_disabled_is_exact_and_verify_rejects_mixed_states(self):
        self.assertEqual(surf.edits(self.image, enabled=False), [])
        surf.verify(self.image, enabled=False)
        changes = surf.edits(self.image)
        self.image.apply(changes)
        with patch.dict(surf.AFTER, self.image.hashes()):
            surf.verify(self.image)
            with self.assertRaises(ValueError):
                surf.edits(self.image)
            with self.assertRaises(ValueError):
                surf.verify(self.image, enabled=False)
            for index in self.original:
                with patch.dict(self.image.data, {index: self.original[index]}):
                    with self.assertRaises(ValueError):
                        surf.verify(self.image)

    def test_unexpected_content_even_outside_the_effect_fails_closed(self):
        for index, raw in self.original.items():
            for bad in (raw[:-1], b'!' + raw[1:]):
                with patch.dict(self.image.data, {index: bad}):
                    for enabled in (False, True):
                        with self.assertRaises(ValueError):
                            surf.edits(self.image, enabled=enabled)

    def test_do_not_repurpose_a_transparent_or_already_aliased_texel(self):
        for value in (0x00, 0x99):
            with self.assertRaises(ValueError):
                surf.foam(bytes([value]) * 2560)
