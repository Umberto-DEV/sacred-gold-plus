"""Contract checks independent of a cartridge or private captures."""
from contextlib import ExitStack
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from . import release_136 as release


class SuccessorTests(unittest.TestCase):
    def test_adjacent_identity(self):
        self.assertEqual((release.BASE, release.VERSION), ('1.3.5', '1.3.6'))
        self.assertEqual(set(release.LANGUAGES), {'EN','IT','FR','ES','DE'})
        self.assertEqual(release.previous.label(release.VERSION)[-4:], b'\x27\x01\xff\xff')
        self.assertEqual(len(release.previous.tiles(release.VERSION)), 384)

    def test_reject_unauthenticated_input_before_assembling(self):
        with self.assertRaisesRegex(ValueError, 'ROM identity'):
            release.compose(b'', 'IT', None)
        with self.assertRaisesRegex(ValueError, 'language'):
            release.compose(b'', 'XX', None)

    def test_refuse_wrong_charmap(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            table = folder / 'map'
            table.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'charmap'):
                release.build(folder, folder/'candidate', charmap=table)
            self.assertFalse((folder/'candidate').exists())

    def overlay_image(self):
        table = bytearray(129 * 32)
        struct.pack_into('<I', table, 60, 0x01000000 | 109672)
        table[-1] = 9
        crc = struct.pack('<I', zlib.crc32(table))
        image = SimpleNamespace(y9=128, y9_bytes=len(table), raw=bytes(40)+crc+bytes(84)+table+bytes(16))
        image.chunk = lambda start, size: image.raw[start:start+size]
        image.offset = lambda address, size: 40 if (address, size) == (0x023D7BA4, 4) else -1
        return image

    def test_menu_loader_crc_covers_the_complete_final_overlay_table(self):
        image = self.overlay_image()
        for size in (109676, 109688, 110080):
            with self.subTest(size=size):
                changes = [('field-size', image.y9+60, struct.pack('<I', 0x01000000 | size)),
                           ('last-byte', image.y9+4127, b'\x08'), ('unrelated', 0, b'A')]
                edits = release.finalize(image, changes)
                out = release.menu_patch.apply(image.raw, edits)
                self.assertEqual(len(edits), 4)
                self.assertEqual(struct.unpack_from('<I', out, 40)[0], zlib.crc32(out[128:128+4128]))
                self.assertEqual(edits, release.finalize(image, list(reversed(changes))))
        self.assertEqual(release.finalize(image, [('same-table', 0, b'A')]), [('same-table', 0, b'A')])

    def test_composition_reads_all_installed_helpers_and_final_menu_crc(self):
        image = self.overlay_image()
        field, landing = release.field_transition, release.field_landing
        parts = (b'S', {'ride': 1}, b'C', b'P', b'W', b'G'), (b'L', {})
        packed_size = struct.pack('<I', 0x01000004)
        views = []

        def view(raw):
            obj = self.overlay_image()
            obj.raw = raw
            obj.records = {1: struct.unpack_from('<8I', raw, obj.y9+32)}
            obj.arm = lambda address, n: raw[{field.START: 0, landing.START: 1, field.PASSAGE: 2, field.TRANSFER: 3}[address]:][:n]
            obj.overlay = lambda index: {1: raw[:1], 2: raw[1:2]}[index]
            obj.file = lambda index: b'pack'
            return obj

        def menus(obj, language):
            self.assertEqual(language, 'IT')
            self.assertEqual(obj.chunk(40, 4), struct.pack('<I', zlib.crc32(obj.chunk(obj.y9, obj.y9_bytes))))
            views.append(obj.raw)

        with ExitStack() as stack:
            for owner, name in ((release.common, '_authenticate'), (release.previous, 'read_labels')):
                stack.enter_context(patch.object(owner, name, return_value=[]))
            labels = [('title', 4, b'T'), ('continue', 5, b'C'),
                      ('plus-settings-version', 6, b'V'), ('plus-settings-member-crc', 7, b'R')]
            stack.enter_context(patch.object(release, 'labels', return_value=labels))
            stack.enter_context(patch.object(release.ui_verify, 'Image', view))
            stack.enter_context(patch.object(release, 'check_menus', menus))
            stack.enter_context(patch.object(field, 'edits', return_value=[
                ('field-helpers', 0, b'S'), ('field-transfer', 3, b'C'), ('surf-passage', 2, b'P'), ('field-models', 8, b'O'), ('field-end', 9, b'E'),
                ('field-size', image.y9+60, packed_size)]))
            stack.enter_context(patch.object(landing, 'edits', return_value=[
                ('landing', 1, b'L'), ('field-moves', 10, b'M')]))
            stack.enter_context(patch.object(landing, 'AFTER', release.sha(b'L')))
            scene = stack.enter_context(patch.object(field, 'stream_scene', return_value=b'S'))
            result = release.compose(image.raw, 'IT', parts)
            self.assertEqual(result[:11], b'SLPCTCVROEM')
            scene.assert_called_once_with(b'\0', parts[0][1], parts[0][4], parts[0][5])
            self.assertEqual(views, [image.raw, result])
            self.assertNotEqual(result[40:44], image.raw[40:44])
            for broken in (((b'?', {}, b'C', b'P', b'W', b'G'), parts[1]), (parts[0], (b'?', {})),
                           ((b'S', {}, b'C', b'?', b'W', b'G'), parts[1]),
                           ((b'S', {}, b'?', b'P', b'W', b'G'), parts[1])):
                with self.assertRaisesRegex(ValueError, 'installed'):
                    release.compose(image.raw, 'IT', broken)
            for other in (labels[:-1], labels+[('texture', 12, b'!')],
                          labels[:-1]+[('decoration', 12, b'!')]):
                with patch.object(release, 'labels', return_value=other):
                    with self.assertRaisesRegex(ValueError, 'edit set'):
                        release.edits(image, 'IT', parts)
            with patch.object(release, 'labels', return_value=labels[:-1]+[('title', 12, b'!')]):
                with self.assertRaisesRegex(ValueError, 'ambiguous'):
                    release.edits(image, 'IT', parts)

    def test_reject_stale_or_ambiguous_menu_inputs(self):
        for at in (40, 128, 128+4127):
            image = self.overlay_image()
            image.raw = image.raw[:at]+bytes([image.raw[at] ^ 1])+image.raw[at+1:]
            with self.assertRaisesRegex(ValueError, 'menu overlay table'):
                release.finalize(image, [('unrelated', 0, b'A')])
        image = self.overlay_image()
        for start in (39, 40, 43, 127, 128+4127):
            with self.subTest(start=start), self.assertRaises(ValueError):
                release.finalize(image, [('conflict', start, b'ab')])
        with self.assertRaises(ValueError):
            release.finalize(image, [('first', 140, b'ab'), ('second', 141, b'cd')])

    def test_menu_descriptors_reject_corrupt_words_and_overlapping_files(self):
        # Synthetic archives, code and metadata. No ROM or assembler required.
        seed = release.mechanics_stages
        image = SimpleNamespace(y9=512, y9_bytes=4128)
        image.raw = bytes(128) + struct.pack('<I', 262144) + bytes(262144-132)
        image.chunk = lambda start, size: image.raw[start:start+size]
        code = bytes(64556)
        archive = release.NARC.fromFilesAndNames
        prefix = 35380 - len(archive([b'']*52).save())
        files = {54: bytes(60000), 145: archive([bytes(0x7f50+509)]).save(),
                 156: archive([b'']*829+[bytes(5000)]).save(),
                 167: archive([bytes(prefix)]+[b'']*50+[bytes(55000)]).save()}
        image.file = files.__getitem__
        image.files = {54: (8192, 68192), 156: (90112, 90112+len(files[156]))}
        image.overlay = lambda index: {54: code}[index]
        image.records = {54: (54, 0x021E5900, 64556, 0, 0x021F552C, 0x021F552C, 54, 0x01000000 | 60000)}
        crc = zlib.crc32
        descriptors = {
            seed.MODULE_SEED: [0x314D4955, 2, 0, 0, 54, 54, *image.records[54][1:6], image.records[54][7],
                               crc(code), 0xC771, 0xD0D1, 0xD51D, crc(files[54]), crc(bytes(4128)),
                               512, 4128, len(image.raw), *image.files[54], 129],
            seed.RESOURCE_SEED: [0x32435255, 2, 1, len(files[167]), 468, 51, 35380, 55000, 48320,
                                 crc(files[167][:468]), crc(bytes(55000)), crc(bytes(509)), 509, 64, 7, 0],
            seed.GUIDE_SEED: [0x31435247, 1, 1, 0, 156, *image.files[156], len(image.raw), len(files[156]),
                              len(files[156])-5000, 5000, crc(bytes(5000)), 4, 467, 0, 0]}
        image.arm = lambda address, n: struct.pack(f'<{n//4}I', *descriptors[address])
        with patch.object(seed, '_image', return_value=image), \
                patch.object(release.previous, 'PAYLOAD', release.sha(code)):
            release.check_menus(image, 'IT')
            for address, words in descriptors.items():
                for i in range(len(words)):
                    words[i] ^= 1
                    with self.subTest(address=hex(address), index=i), self.assertRaises(ValueError):
                        release.check_menus(image, 'IT')
                    words[i] ^= 1
            with self.assertRaises(ValueError):
                release.check_menus(image, 'FR')
            # Even a matching FAT entry and descriptor must leave y9 alone.
            image.files[54] = (4096, 64096)
            descriptors[seed.MODULE_SEED][21:23] = image.files[54]
            with self.assertRaisesRegex(ValueError, 'menu module bounds'):
                release.check_menus(image, 'IT')
