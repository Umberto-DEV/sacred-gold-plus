"""Camera trial checks requiring only the pinned toolchain and fixture-free data."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from sgp12.rom import sha
from . import TARGETS
from . import camera_cxx17 as c


class CameraTrial(unittest.TestCase):
    def test_signed_build(self):
        blob = c.compile_camera()
        self.assertEqual(len(blob), 84)
        self.assertEqual(sha(blob), '73f8d19b2d1da67e4ded4bb9b55bae7e4bbdea4fd800c7184652848935abaf4a')
        self.assertEqual(blob, c.compile_camera())
        for i in range(len(blob)):
            with self.subTest(byte=i), self.assertRaises(ValueError):
                c.validate(blob[:i] + bytes([blob[i] ^ 1]) + blob[i + 1:])
        for variant in (blob[:-1], blob + b'\x00', b''):
            with self.assertRaises(ValueError):
                c.validate(variant)

    def test_known_targets(self):
        self.assertEqual(set(c.TRIAL), set(TARGETS))
        outputs = [s for pins in c.TRIAL.values() for s in pins]
        self.assertEqual(len(set(outputs)), 10)
        for digest in outputs:
            self.assertNotIn(digest, TARGETS.values())
            self.assertEqual(len(bytes.fromhex(digest)), 32)

    def test_unknown_base_rejected_first(self):
        with patch.object(c, 'compile_camera') as compile_camera:
            for lang in [*TARGETS, 'XX']:
                with self.assertRaises(ValueError):
                    c.install(b'wrong image', lang)
            compile_camera.assert_not_called()

    def test_source_checked_before_build(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            old, out = folder / 'old.nds', folder / 'new.xdelta'
            old.write_bytes(b'wrong source')
            with patch.object(c, 'build') as build, self.assertRaises(ValueError):
                c.make_patch('IT', folder / 'missing', folder / 'mapping', old, folder, out)
            build.assert_not_called()
            self.assertFalse(out.exists())

    def test_refuse_occupied_or_wrong_output(self):
        with tempfile.TemporaryDirectory() as name:
            base = Path(name)
            occupied = base / 'used.xdelta'
            occupied.write_bytes(b'user file')
            link = base / 'link.xdelta'
            link.symlink_to(base / 'missing')
            for dest in (link, occupied, base / 'image.nds'):
                with self.assertRaisesRegex(ValueError, 'new .xdelta'):
                    c.make_patch('IT', base, base, base, base, dest)
            self.assertEqual(occupied.read_bytes(), b'user file')
            self.assertFalse((base / 'missing').exists())
