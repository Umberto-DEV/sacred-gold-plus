"""Synthetic overlay 54 boundaries and module readback."""
import unittest
from unittest.mock import patch

from sgp131 import update
from . import check_scene, check_module
from sgp131.ui_compile import sha


class Scene(unittest.TestCase):
    def setUp(self):
        self.code = bytes(range(14)) + bytes(2)
        self.record = dict(size=16, digest=sha(self.code), shiny=8, end=16,
                           entries=[1, 3, 5], callbacks=[update.ADDRESS+i for i in (9, 11, 13)])
        pin = patch(__package__+'.SCENE_SHA', self.record['digest'])
        pin.start()
        self.addCleanup(pin.stop)

        roles = patch(__package__+'.SCENE_ROLES', (tuple(self.record['entries']),
                                                   tuple(self.record['callbacks'])))
        roles.start()
        self.addCleanup(roles.stop)

    def test_pack_in_place_or_stop(self):
        from . import pack_scene
        from sgp12.blz import blz_decomprimi, ndspy_decomprimi_sicuro
        code = b'field' * 1024
        packed = pack_scene(code, 2048)
        self.assertLessEqual(len(packed), 2048)
        self.assertEqual(len(packed) % 4, 0)
        self.assertEqual(code, blz_decomprimi(packed, len(code)))
        self.assertEqual(code, ndspy_decomprimi_sicuro(packed, len(code)))
        with self.assertRaises(ValueError):
            pack_scene(code, 8)

    def test_bounds(self):
        check_scene(self.code, self.record)
        check_scene(self.code, dict(self.record, end=14))

    def test_order(self):
        from itertools import permutations
        for field in ('entries', 'callbacks'):
            for order in permutations(self.record[field]):
                if list(order) != self.record[field]:
                    with self.subTest(field=field, values=order), self.assertRaises(ValueError):
                        check_scene(self.code, {**self.record, field: list(order)})

    def test_dispatch(self):
        base = update.ADDRESS
        for field, invalid in (('entries', (-1, 0, 2, 8, 9, 17, base+1)),
                               ('callbacks', (0, 9, base+7, base+8, base+10, base+16, base+17))):
            valid = self.record[field]
            for i in range(3):
                for bad in (*invalid, valid[(i+1) % 3]):
                    values = valid.copy()
                    values[i] = bad
                    with self.subTest(field=field, slot=i, value=bad), self.assertRaises(ValueError):
                        check_scene(self.code, {**self.record, field: values})
            for values in ([], valid[:2], valid+[valid[2]+2]):
                with self.subTest(field=field, count=len(values)), self.assertRaises(ValueError):
                    check_scene(self.code, {**self.record, field: values})
        with self.assertRaises(ValueError):
            check_scene(self.code, dict(self.record, end=14, callbacks=[base+9, base+11, base+15]))

    def test_identity(self):
        for change in (dict(size=12), dict(digest='0'*64), dict(shiny=0),
                       dict(shiny=16), dict(end=8), dict(end=18)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_scene(self.code, {**self.record, **change})
        changed = b'X' + self.code[1:]
        for digest in (self.record['digest'], sha(changed)):
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                check_scene(changed, dict(self.record, digest=digest))

    def test_module(self):
        expected = bytes(range(96))
        check_module(expected, expected)
        for offset in range(96):
            data = bytearray(expected)
            data[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                check_module(bytes(data), expected)
        for data in (expected[:-1], expected+b'\0'):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                check_module(data, data)
