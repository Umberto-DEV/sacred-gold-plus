"""Instrumented, in-memory fixtures for the public Box patcher."""
from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from sgp12.rom import sha

from ..test_options_hg import host_run
from . import apply, layout, linker

package = import_module(__package__)


class PhysicalLayout(unittest.TestCase):
    def test_room_bounds(self):
        self.assertEqual(layout.ROOM_OFFSET, 0x129D5C)
        self.assertEqual(layout.ROOM_OFFSET + layout.ROOM_END - layout.ROOM, 0x129FC0)


def fixture_overlay():
    data = bytearray(layout.LENGTH)

    def put(address, value):
        offset = address-layout.BASE
        data[offset:offset+len(value)] = value

    grid_anchor = bytes(range(16))
    put(linker.GRID+linker.GRID_ANCHOR, grid_anchor)
    table = layout.BASE+0x1000
    for i in range(11):
        grid = linker.GRID if i == 3 else layout.BASE+0x2000+i*0x20
        callbacks = layout.CURSOR.hooks[0][2]-8 if i == 3 else layout.BASE+0x2800+i*16
        if i == 4:
            callbacks = layout.TRAY.hooks[0][2]-8
        put(table+i*12, struct.pack('<3I', layout.BASE+0x1800, grid, callbacks))
        third = layout.NATIVE['CURSOR'] if i == 3 else layout.BASE+0x809
        put(callbacks, struct.pack('<4I', layout.BASE+0x801, layout.BASE+0x805, third, layout.BASE+0x80D))
    states = [layout.BASE+0x201]*linker.STATE_COUNT
    states[13] = linker.NEXT_STATE+1
    states[12] = linker.MOVE_STATE+1
    put(linker.STATE_TABLE, struct.pack(f'<{linker.STATE_COUNT}I', *states))
    put(layout.BASE+0x1DE, struct.pack('<4H', 0x008A, 0x4907, 0x5889, 0x4788))
    put(layout.BASE+0x1F0, struct.pack('<4H', 0x008A, 0x4903, 0x5889, 0x4788))
    put(layout.BASE+0x200, struct.pack('<I', linker.STATE_TABLE))
    for module in layout.MODULES:
        for address, original in linker.original_hooks(module):
            put(address, original)
    for address, target in linker.PANEL_SOUND_WAIT:
        put(address, linker.bl_thumb(address, target))
    return bytes(data), sha(grid_anchor)


class Cartridge:
    fat = (0x220, 0x240)
    room_at = 0x400
    language_at = 0x2F0
    before_overlay = bytes(32)

    def __init__(self):
        self.overlay, self.grid_sha = fixture_overlay()
        self.decoded = {self.before_overlay: self.overlay}
        self.wifi_before = b'W'*(layout.ROOM-layout.WIFI)
        self.wifi_after = bytes(layout.WIFI_END-layout.ROOM_END)
        self.compiled = []
        self.compress_count = 0
        self.fault = None

    def parent(self, language):
        data = bytearray(2048)
        data[self.language_at] = layout.LANGUAGES.index(language)
        return bytes(data)

    def compile(self, module):
        self.compiled.append(module.name)
        if module.name == layout.EARLY.name:
            return b'E'*module.size
        if module is layout.TRAY:
            return b'T'*module.size
        return (b'C' if module is layout.CURSOR else b'S')*module.size

    def compress(self, overlay, *, bersaglio):
        self.compress_count += 1
        assert bersaglio == 32
        packed = sha256(overlay).digest()
        self.decoded[packed] = overlay
        return packed[:-1] if self.fault == 'compression' else packed

    def decompress(self, packed, length):
        assert length == layout.LENGTH
        return self.decoded[packed] if self.fault != 'decoder' else bytes(length)

    def image(self, data):
        class Image:
            records = [(i, layout.BASE, 256, 0, 0, 0, i, 0) for i in range(129)]
            records[layout.OVERLAY] = layout.RECORD
            records[layout.OVERLAY+1] = (15, layout.BASE+layout.LENGTH, 256, 0, 0, 0, 15, 0)
            files = [(0, 0)]*513
            files[layout.OVERLAY] = self.fat

            def offset(_, address, size):
                if address == layout.EARLY.start:
                    assert size == layout.EARLY.size
                    return self.room_at + layout.ROOM_END-layout.ROOM
                assert (address, size) == (layout.ROOM, layout.ROOM_END-layout.ROOM)
                return self.room_at

            def arm(_, address, size):
                if address == layout.ROOM:
                    assert size == layout.ROOM_END-layout.ROOM
                    return data[self.room_at:self.room_at+size]
                if address == layout.GUARD:
                    offset = self.room_at+layout.GUARD-layout.ROOM
                    return data[offset:offset+size]
                if address == layout.WIFI:
                    return self.wifi_before
                if address == layout.ROOM_END:
                    at = self.room_at+layout.ROOM_END-layout.ROOM
                    return data[at:at+size]
                if address == layout.ARENA_HI[0]:
                    return layout.ARENA_HI[1]
                if address == layout.WIFI_HOOK[0]:
                    return layout.WIFI_HOOK[1]
                if address == 0x023D7BC0:
                    return struct.pack('<3I', 0x32435255, 2, data[self.language_at])
                raise AssertionError(f'Unexpected address {address:#x}')

            def file(_, i):
                assert i == layout.OVERLAY
                return data[self.fat[0]:self.fat[1]]

            def overlay(imageself, i):
                packed = imageself.file(i)
                if self.fault == 'independent' and packed != self.before_overlay:
                    return bytes(layout.LENGTH)
                return self.decoded[packed]
        if self.fault == 'overlap':
            Image.records[4] = (4, layout.ROOM-4, 4, 4, 0, 0, 4, 0)
        return Image()

    def patch(self, stack):
        stack.enter_context(patch.multiple(package, Image=self.image, FAT=self.fat,
            SIZES={lang: 2048 for lang in layout.LANGUAGES}, PACKED_SHA=sha(self.before_overlay),
            compile_module=self.compile, blz_comprimi_ottimo=self.compress, blz_decomprimi=self.decompress))
        stack.enter_context(patch.multiple(layout, FAT=self.fat, ROOM_OFFSET=self.room_at,
            WIFI_START_SHA=sha(self.wifi_before), WIFI_END_SHA=sha(self.wifi_after)))
        stack.enter_context(patch.multiple(linker, OVERLAY_SHA=sha(self.overlay), GRID_SHA=self.grid_sha))


class BoxTests(unittest.TestCase):
    def assertHooks(self, overlay, cursor, scroll, tray=False):
        for flag, module in zip((cursor, scroll, tray), layout.MODULES, strict=True):
            hooks = linker.patched_hooks(module) if flag else linker.original_hooks(module)
            for address, value in hooks:
                self.assertEqual(linker.read(overlay, address, len(value)), value)

    def test_early_grid(self):
        for language in layout.LANGUAGES:
            for scroll in (False, True):
                with self.subTest(language=language, scroll=scroll), ExitStack() as stack:
                    cart = Cartridge()
                    cart.patch(stack)
                    parent = cart.parent(language)
                    # The fixture compiler fills the early module with 200 ASCII E bytes.
                    simulated = replace(layout.EARLY, digest=sha(b'E'*layout.EARLY.size))
                    stack.enter_context(patch.object(layout, 'EARLY', simulated))
                    result = apply(parent, language, sha(parent), scroll=scroll, early=True)
                    self.assertEqual(cart.compress_count, 1)
                    self.assertEqual(cart.compiled, ['cursor'] + (['scroll'] if scroll else []) + ['early'])
                    image = cart.image(result)
                    overlay = image.overlay(layout.OVERLAY)
                    self.assertEqual(linker.read(overlay, 0x021F8744, 4), struct.pack('<I', 0x023DA701))
                    expected = linker.patched_hooks if scroll else linker.original_hooks
                    for address, value in expected(layout.SCROLL):
                        self.assertEqual(linker.read(overlay, address, 4), value)
                    for address, target in linker.PANEL_SOUND_WAIT:
                        self.assertEqual(linker.read(overlay, address, 4), linker.bl_thumb(address, target))
                    self.assertEqual(image.arm(layout.GUARD, 16), bytes(16))
                    self.assertEqual(image.arm(layout.ROOM_END, 256), b'E'*200 + bytes(56))

    def test_early_preconditions(self):
        with ExitStack() as stack:
            cart = Cartridge()
            cart.patch(stack)
            parent = cart.parent('IT')
            with self.assertRaisesRegex(ValueError, 'cursor'):
                apply(parent, 'IT', sha(parent), cursor=False, early=True)
            with self.assertRaisesRegex(ValueError, 'boolean'):
                apply(parent, 'IT', sha(parent), early=1)
            for extra in (0, 199, 200, 208, 255):
                damaged = bytearray(parent)
                damaged[cart.room_at + layout.ROOM_END-layout.ROOM + extra] = 1
                with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, 'WFC'):
                    apply(bytes(damaged), 'IT', sha(damaged), early=True)
            self.assertEqual(cart.compiled, [])

    def test_early_readback_checks_code_identity(self):
        with ExitStack() as stack:
            cart = Cartridge()
            cart.patch(stack)
            parent = cart.parent('IT')
            # Correct length and exact readback, but the wrong linked module.
            with self.assertRaisesRegex(ValueError, 'WFC'):
                apply(parent, 'IT', sha(parent), early=True)

    def test_early_wait_panel_and_sound(self):
        for address, _ in linker.PANEL_SOUND_WAIT:
            with self.subTest(call=address), ExitStack() as stack:
                cart = Cartridge()
                mutated = bytearray(cart.overlay)
                mutated[address-layout.BASE] ^= 1
                cart.overlay = cart.decoded[cart.before_overlay] = bytes(mutated)
                cart.patch(stack)
                parent = cart.parent('EN')
                with self.assertRaisesRegex(ValueError, 'panel, sound or wait'):
                    apply(parent, 'EN', sha(parent), early=True)
                self.assertEqual(cart.compiled, [])

    def test_timing_callbacks(self):
        for file in ('test_anticipo.c', 'test_ritmo.c'):
            with self.subTest(file=file):
                self.run_callbacks(file)

    def run_callbacks(self, file):
        source = Path(__file__).with_name(file).read_text()
        include = ('-I', str(Path(__file__).parent))
        for flags in (('-O2',), ('-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all')):
            self.assertEqual(host_run(source, include + flags), '')

    def test_all_modes_and_languages(self):
        for language in layout.LANGUAGES:
            for mask in range(8):
                cursor, scroll, tray = (bool(mask & bit) for bit in (1, 2, 4))
                with self.subTest(language=language, cursor=cursor, scroll=scroll, tray=tray), ExitStack() as stack:
                    cart = Cartridge()
                    cart.patch(stack)
                    parent = cart.parent(language)
                    result = apply(parent, language, sha(parent), cursor=cursor, scroll=scroll, tray=tray)
                    if cursor or scroll or tray:
                        self.assertNotEqual(result, parent)
                    else:
                        self.assertIs(result, parent)
                    self.assertEqual(cart.compiled, [m.name for m, f in zip(layout.MODULES, (cursor, scroll, tray)) if f])
                    installed = cart.image(result)
                    self.assertHooks(installed.overlay(layout.OVERLAY), cursor, scroll, tray)
                    room = installed.arm(layout.ROOM, layout.ROOM_END-layout.ROOM)
                    expected = bytearray(len(room))
                    if cursor:
                        start = layout.CURSOR.start-layout.ROOM
                        expected[start:start+132] = b'C'*132
                    if tray:
                        expected[:96] = b'T'*96
                    if scroll:
                        start = layout.SCROLL.start-layout.ROOM
                        expected[start:start+348] = b'S'*348
                    self.assertEqual(room, expected)
                    self.assertEqual(installed.arm(layout.GUARD, layout.GUARD_SIZE), bytes(layout.GUARD_SIZE))
                    self.assertEqual(len(result), len(parent))
                    self.assertEqual((result[:cart.fat[0]], result[cart.fat[1]:cart.room_at],
                                      result[cart.room_at+len(room):]),
                                     (parent[:cart.fat[0]], parent[cart.fat[1]:cart.room_at],
                                      parent[cart.room_at+len(room):]))

    def test_cold_input_rejects_bad_pin_language_or_slot(self):
        cart = Cartridge()
        parent = cart.parent('IT')
        with ExitStack() as stack:
            cart.patch(stack)
            for language, pin, data, message in (
                ('IT', 'f'*64, parent, 'exact'),
                ('DE', sha(parent), parent, 'language'),
                ('IT', sha(parent+bytes(1)), parent+bytes(1), 'exact'),
            ):
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    apply(data, language, pin, cursor=True, scroll=False)
            for address in (layout.ROOM, layout.ROOM+96, layout.CURSOR.start, layout.CURSOR.start+132, layout.SCROLL.start, layout.GUARD):
                changed = bytearray(parent)
                changed[cart.room_at+address-layout.ROOM] = 1
                frozen = bytes(changed)
                with self.subTest(address=address), self.assertRaisesRegex(ValueError, 'guard'):
                    apply(frozen, 'IT', sha(frozen), cursor=False, scroll=True)
            self.assertEqual(cart.compiled, [])

    def test_routes_of_disabled_module_are_still_verified(self):
        for disabled in layout.MODULES:
            with self.subTest(disabled=disabled.name), ExitStack() as stack:
                cart = Cartridge()
                data = bytearray(cart.overlay)
                offset = disabled.hooks[0][2] - layout.BASE
                data[offset] ^= 2
                cart.overlay = cart.decoded[cart.before_overlay] = bytes(data)
                cart.patch(stack)
                parent = cart.parent('FR')
                with self.assertRaisesRegex(ValueError, 'hook'):
                    apply(parent, 'FR', sha(parent), cursor=disabled is layout.SCROLL,
                          scroll=disabled is layout.CURSOR)
                self.assertEqual(cart.compiled, [])

    def test_rejects_failed_decoder_overlap_or_size(self):
        for fault, message in (('overlap', 'overlap'), ('decoder', 'input'),
                               ('compression', 'extent'), ('independent', 'readback')):
            with self.subTest(fault=fault), ExitStack() as stack:
                cart = Cartridge()
                cart.fault = fault
                cart.patch(stack)
                parent = cart.parent('EN')
                with self.assertRaisesRegex(ValueError, message):
                    apply(parent, 'EN', sha(parent), cursor=True, scroll=False)

    def test_legacy_hook_bytes_and_current_registry(self):
        old = tuple(value.hex() for m in layout.MODULES for _, value in linker.original_hooks(m))
        new = tuple(value.hex() for m in layout.MODULES for _, value in linker.patched_hooks(m))
        self.assertEqual(old, ('8d701f02', '04f014fe', '04f049fe', '85711f02'))
        self.assertEqual(new, ('01a53d02', 'eef1d8ff', 'eff103f8', '9da43d02'))
        layout.check_registry()
