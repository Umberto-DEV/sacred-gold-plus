"""Successor checks that do not need a cartridge."""
import struct
import unittest
from unittest.mock import patch

from . import onboarding_version, release_134, ui_resource, update


class SuccessorTests(unittest.TestCase):
    def test_each_scene_keeps_space_after_native_block_headers(self):
        # Five background blocks for each scene. The Guide keeps both resources.
        self.assertEqual(update.heap_space(68484, 91508), (9100, 16308))
        self.assertEqual(update.heap_space(69256, 96564), (8328, 10480))
        self.assertEqual(update.heap_space(69392, 98716), (8192, 8192))
        for ui, guide in ((69396, 90000), (69392, 98720), (69391, 98716),
                          (69392, 98715), (0, 400), (400, 0), (69632, 131072)):
            with self.subTest(ui=ui, guide=guide), self.assertRaises(ValueError):
                update.heap_space(ui, guide)

    def test_compact_heap_needs_successor_profile(self):
        with self.assertRaisesRegex(ValueError, 'successor'):
            update.ui_compile.compile_payloads(update.CONFIG, None, compact_heap=True)

    def test_refuse_foreign_heap_bridge_and_moved_entry(self):
        from types import SimpleNamespace
        m = update.menu_reads
        seed = bytes(m.CAPACITY)
        code = b'Z' * 9736
        image = SimpleNamespace(arm=lambda p, n: seed, offset=lambda p, n: 0)
        part = dict(data=code, base=m.BRIDGE, symbols=dict(m.BRIDGE_EXPORTS))
        with self.assertRaises(ValueError):
            m.compact_bridge_edit(image, part)
        with patch.object(m, 'BRIDGE_SHA', m.sha(seed)), \
                patch.object(m, 'COMPACT_BRIDGE_SHA', m.sha(code.ljust(m.CAPACITY, b'\0'))):
            self.assertEqual(m.compact_bridge_edit(image, part)[2], code)
            for other in (dict(part, base=m.BRIDGE+4), dict(part, data=code+b'x'),
                          dict(part, symbols={}), dict(part, symbols=dict(part['symbols'], ui_bridge_main=3))):
                with self.assertRaises(ValueError):
                    m.compact_bridge_edit(image, other)

    def test_measured_reader_pair_and_bag_fixes_are_part_of_the_normal_build(self):
        # The second pass needs the map reader and Shiny redirects from the first.
        with patch.object(update, '_compose_base', return_value=(b'base', ['first'])) as base, \
                patch.object(update.menu_patch, 'install', return_value=(b'new', ['second'])) as install, \
                patch.object(update, '_check_passes') as spans, \
                patch.object(update, '_verify_shared') as verify:
            parts = {'bridge': object(), 'readers': object(), 'pockets': object()}
            self.assertEqual(update.compose(b'previous', 'IT', parts), b'new')
            base.assert_called_once_with(b'previous', 'IT', parts, None)
            install.assert_called_once_with(b'base', ('glyphs', 'archives', 'pockets', 'bag', 'shiny'),
                                            parts, pocket_owner=update.bag_order, compact_heap=True)
            spans.assert_called_once_with(['first'], ['second'])
            verify.assert_called_once_with(b'new', 'IT', parts)

    def test_pocket_installer_checks_its_own_code_for_both_recipes(self):
        from . import bag_order, bag_pockets, menu_patch as stage
        token = object()
        for owner in (bag_order, bag_pockets):
            with self.subTest(owner=owner.__name__), \
                    patch.object(stage.ui_verify, 'Image', side_effect=lambda data: data), \
                    patch.object(owner, 'edits', return_value=[('sort', 1, b'Z')]) as edits, \
                    patch.object(owner, 'verify') as verify:
                options = {} if owner is bag_pockets else {'pocket_owner': owner}
                stage.install(b'abc', ('pockets',), {'pockets': token}, **options)
                edits.assert_called_once_with(b'abc', token)
                verify.assert_called_once_with(b'aZc', token)

    def test_only_the_four_exact_map_reader_hooks_can_replace_first_pass_bytes(self):
        first = [('title', 0, bytes(4))]
        second = []
        for i, (start, name, delta) in enumerate((
                ('field-02007352', 'lookup-0200735e', 12),
                ('field-02007742', 'pair-02007748', 6),
                ('field-020077b2', 'pair-020077b8', 6),
                ('field-0200780c', 'pair-02007812', 6))):
            pos = 32 * (i+1)
            first.append((start, pos, bytes(20)))
            second.append(dict(name=name, offset=pos+delta, bytes=4))
        update._check_passes(first, second + [dict(name='extra', offset=4, bytes=28)])
        for bad in (second[1:], second + [dict(name='extra', offset=3, bytes=2)],
                    [dict(second[0], offset=43), *second[1:]],
                    [dict(second[0], bytes=5), *second[1:]],
                    [dict(second[0], name='extra'), *second[1:]]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'overlap'):
                update._check_passes(first, bad)

    def test_second_pass_rejects_changes_to_neighbours_and_checks_postimages(self):
        from . import menu_patch as stage
        with patch.object(stage.ui_verify, 'Image', side_effect=lambda data: data), \
                patch.object(stage.bag_battle, 'edits', return_value=[('field', 1, b'Z')]), \
                patch.object(stage.bag_battle, 'verify') as verify:
            after, report = stage.install(b'abc', ('bag',), {})
            self.assertEqual(after, b'aZc')
            self.assertEqual(report, [dict(name='field', offset=1, bytes=1, changed_bytes=1)])
            verify.assert_called_once_with(after)
            for other in (b'aZ!', b'AZc', b'abc', b'aZ'):
                with self.subTest(other=other), self.assertRaises(ValueError):
                    stage.install(b'abc', ('bag',), {}, after=other)
            verify.side_effect = ValueError('bad installed call')
            with self.assertRaisesRegex(ValueError, 'bad installed call'):
                stage.install(b'abc', ('bag',), {})

    def test_field_menu_refuses_a_foreign_resident_or_dispatcher(self):
        from . import overworld
        from types import SimpleNamespace
        from unittest.mock import patch
        for bad in (0x023d4000, 0x0203bfe4):
            with self.subTest(address=bad):
                def arm(address, size):
                    if address == bad:
                        return bytes(size)
                    return bytes.fromhex('98f3d6fb') if size == 4 else b'x'*size
                image = SimpleNamespace(arm=arm)
                with patch.object(overworld, 'MENU_BEFORE', overworld.sha(b'x'*3072)):
                    with self.assertRaisesRegex(ValueError, 'menu preimage'):
                        overworld.fieldbook_edits(image, {})

    def test_field_record_only_claims_erased_padding_before_the_next_file(self):
        from . import overworld
        from types import SimpleNamespace
        n = 109652
        image = SimpleNamespace(files=[(0,4),(4,4+n),(24+n,40+n)],
            records=[None,(1,0,0,0,0,0,1,0x01000000|n)],
            chunk=lambda offset,size: b'\xff'*size if offset==4+n else b'')
        self.assertEqual(overworld.scene_size_word(image), 0x01000000|109672)
        image.files[2]=(23+n,40+n)
        with self.assertRaisesRegex(ValueError, 'padding'):
            overworld.scene_size_word(image)
        image.files[2]=(24+n,40+n)
        image.chunk=lambda *_: b'\xff'*19+b'\0'
        with self.assertRaisesRegex(ValueError, 'padding'):
            overworld.scene_size_word(image)

    def test_foreign_light_and_sign_resources_are_never_recolored(self):
        from . import overworld
        for fn, n in [(overworld.daylight,2005),(overworld.sign_colors,33388)]:
            with self.assertRaisesRegex(ValueError, 'preimage'):
                fn(bytes(n))

    def test_terrain_budget_matches_first_and_continued_reads(self):
        from . import overworld
        base = 0x021F6600
        original = bytearray(b'\xcd' * 0xA0)
        struct.pack_into('<HHH', original, 0x54, 0x200e, 0x68a5, 0x0300)
        struct.pack_into('<HH', original, 0x86, 0x200e, 0x0300)
        expected = original.copy()
        # Both asynchronous paths use the same 8 KiB budget (immediate << 12).
        expected[0x54] = expected[0x86] = 2
        for offset in (0x54, 0x86):
            unknown = original.copy()
            unknown[offset] ^= 1
            before = bytes(unknown)
            with self.assertRaisesRegex(ValueError, 'terrain'):
                overworld.limit_terrain_reads(unknown, base)
            self.assertEqual(unknown, before)
        overworld.limit_terrain_reads(original, base)
        self.assertEqual(original, expected)

    def test_native_version_is_the_same_in_all_three_views(self):
        old = update.label('1.3.4')
        new = update.label('1.3.5')
        self.assertEqual(old, release_134.CURRENT_VERSION)
        self.assertEqual(new, struct.pack('<7H', 0x140, 0x122, 0x1ae, 0x124, 0x1ae, 0x126, 0xffff))
        self.assertEqual(update.tiles('1.3.4'), release_134.title_pixels())
        tiles = update.tiles('1.3.5')
        self.assertEqual(len(tiles), 384)
        self.assertNotEqual(tiles, update.tiles('1.3.4'))
        lines = [release_134.GAME_NAME + old] * 29
        bank = release_134.onboarding_bank(onboarding_version.pack(lines), old, new)
        lines[20] = release_134.GAME_NAME + new
        self.assertEqual(onboarding_version.parse(bank), lines)
        with self.assertRaises(ValueError):
            release_134.onboarding_bank(bank, old, new)

        def member(value):
            return ui_resource._pack_member('IT', bytes(ui_resource.ASSET_BYTES),
                    {i: (0x12B, 0xffff) for i in range(1, 494)},
                    {2: struct.unpack('<7H', value), 3: struct.unpack('<7H', old)}, 5)
        self.assertEqual(release_134.settings_member(member(old), old, new), member(new))
        with self.assertRaises(ValueError):
            release_134.settings_member(member(new), old, new)

    def test_migration_hint_matches_the_single_options_list(self):
        for lang, old, new in [
                ('EN', 'Change them in OPTIONS with SELECT.', 'Change them in OPTIONS.'),
                ('IT', 'Si cambiano dalle OPZIONI con SELECT.', 'Si cambiano dalle OPZIONI.'),
                ('FR', 'Modifiables dans les OPTIONS.', 'Modifiables dans les OPTIONS.')]:
            lines = [release_134.GAME_NAME + update.label(update.BASE)] * 29
            lines[25] = update.hint(old)
            bank = update.migration(onboarding_version.pack(lines), lang,
                                    update.label(update.BASE), update.label(update.VERSION))
            lines[20] = release_134.GAME_NAME + update.label(update.VERSION)
            lines[25] = update.hint(new)
            self.assertEqual(onboarding_version.parse(bank), lines)
        with self.assertRaisesRegex(ValueError, 'hint'):
            update.migration(bank, 'IT', update.label(update.VERSION), update.label('1.3.6'))

    def test_training_copy_uses_native_width_and_keeps_links(self):
        from . import guide_content, player_text
        def encode(s):
            return [0xe000 if c=='\n' else 1 for c in s]+[65535]
        for lang in update.LANGUAGES:
            tips, pages = player_text.compile_text(lang, encode, [6]*509)
            self.assertEqual(set(pages), {4001,4002})
            self.assertTrue(all(1 <= len(p['lines']) <= 7 for item in pages.values() for p in item))
            self.assertTrue(all(p['reference']==1113 for p in pages[4001]))
            self.assertTrue(all(p['reference']==0 for p in pages[4002]))
            self.assertTrue(all(v[-1]==65535 for v in tips.values()))
            graph = [dict(id=4,title=(1,65535),entries=[
                dict(id=k,title=(1,65535),pages=v) for k,v in pages.items()]+[
                dict(id=1113,title=(1,65535),pages=pages[4002])])]
            self.assertEqual(guide_content.read_content(guide_content.pack_graph(graph)),graph)

    def test_future_digits_and_incompatible_width(self):
        for i in range(10):
            self.assertEqual(len(update.tiles('1.3.' + str(i))), 384)
        for version in ('1.3.10', '1.3.x', 'V1.3.5', '1.3.５', '1.3'):
            with self.subTest(version=version), self.assertRaises(ValueError):
                update.label(version)

    def test_reject_foreign_input_and_unowned_writes(self):
        with self.assertRaisesRegex(ValueError, 'identity'):
            update.compose(b'foreign', 'IT', {})
        with self.assertRaisesRegex(ValueError, 'unowned'):
            release_134._verify_edits(b'1234', b'0534', [('owned', 1, b'5')])
