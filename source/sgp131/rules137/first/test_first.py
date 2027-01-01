"""Call all six linked Thumb callbacks with disposable state, no ROM or save.

Native window, audio, input, SaveArray getter and EV lease callbacks are
simulated. The draft, renderer, acceptance gate and stores run as built.
"""
import struct
import unittest
from unittest.mock import patch

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)

from . import (BASE, CONTINUE_FIELD, ENTRIES, EXTRA, EXTRA_LIMIT, HELP, HELP_LIMIT, MENU,
               NEW_FIELD, OAK, SIZE, TEMPLATES, _check_oak, _redirect, apply, assemble, assemble_extra,
               payload)

A, B, RIGHT, LEFT, UP, DOWN, X, Y = 1, 2, 16, 32, 64, 128, 1024, 2048
WINDOW, ACTIVE, DRAFT = 0x023D9F9C, 0x023D9F88, 0x023D9FAC
UI_GUARD, EPOCH = 0x023D9F63, DRAFT+66
SAVE, OWNER, D1 = 0x02200000, 0x021D2228, 0x023D8700
OPTIONS, RULES = SAVE+0x110, SAVE+0x10ac
STATE, TEXT, PIXELS = 0x02141000, 0x02142000, 0x02143000
STOP, SP, GUARD = 0x023ffff0, 0x023f8000, 0x023c8e20
V2, V3 = 0x32564700, 0x33564700
SUB = bytes(n % 251 for n in range(3552))
BG, SUB_PIXELS = TEXT-0x200, PIXELS+0x5000
MAIN_MAP, SUB_MAP = BG+8+2*44, BG+8+5*44
INIT_HIDDEN, ON_VBLANK, DESTROY = 0x0201ad0c, 0x0200e33c, 0x0200e390


def bank():
    """One printable unit per item so native prints can be checked by ID."""
    starts = [30, 32, 34, 37, 41, 43, 45, 47, 49, 69, 74, 76, 79, 0]
    table = struct.pack('<79H', *range(172, 330, 2))
    return (bytes(starts) + table + struct.pack('<79H', *range(1, 80))).ljust(SIZE, b'\0')


def help_bank():
    return (struct.pack('<52H', *range(104, 208, 2)) +
            struct.pack('<52H', *range(101, 153))).ljust(HELP_LIMIT, b'\0')


class Sheet:
    def __init__(self, blocks, *, new=0, raw=0, status=1, guard=0x5a, frame=0,
                 color=0, starter=True, wifi=1, anim=0):
        self.new = new
        self.ev = 0
        self.ev_calls = []
        self.after_ev = None
        self.copies = 0
        self.markers = self.keys_y = self.keys_a = self.confirm = 0
        self.hints = []
        self.frames = []
        self.layers = []
        self.pages = []
        self.lower = []
        self.lower_frame = []
        self.window = None
        self.transfer = []
        self.tasks = []
        self.running = None
        self.destroyed = []
        self.fail = None
        self.calls = []
        self.handoff = []
        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_map(0x04001000, 0x1000)
        cpu.mem_map(0x05000000, 0x1000)
        cpu.mem_map(0x06200000, 0x10000)
        cpu.hook_add(UC_HOOK_CODE, self.native, begin=0x02000000, end=EXTRA-1)
        cpu.hook_add(UC_HOOK_CODE, self.native, begin=EXTRA+EXTRA_LIMIT, end=BASE-1)
        cpu.hook_add(UC_HOOK_CODE, self.enter, begin=EXTRA, end=EXTRA)
        for address, content in blocks:
            cpu.mem_write(address, content)
        self.callbacks = struct.unpack('<3Ii', cpu.mem_read(TEMPLATES+new*16, 16))
        self.put(OWNER, SAVE)
        self.put(SAVE+0x2305c, 0xde4)
        self.put(SAVE+0x2302c, 0x100)
        self.put(SAVE+0xe54, int(not starter), 2)
        self.put(RULES, raw)
        self.put(OPTIONS, 0x8182 | (frame << 10), 2)
        self.put(OPTIONS+2, color, 2)
        self.put(D1+3, status, 1)
        self.put(D1+4, guard, 1)
        self.put(D1+22, anim, 1)
        self.put(D1+24, wifi, 1)
        self.put(0x023d8e41, 0x5a, 1)
        self.put(0x023da240, 0x57, 1)
        self.put(0x023d9ff0, 0xcafe0123)
        self.put(PIXELS-4, 0x10203040)
        self.put(PIXELS+17920, 0x40302010)
        self.put(SUB_PIXELS-4, 0x76543210)

    def put(self, address, value, size=4):
        self.cpu.mem_write(address, value.to_bytes(size, 'little'))

    def get(self, address, size=4):
        return int.from_bytes(self.cpu.mem_read(address, size), 'little')

    def enter(self, cpu, pc, size, _):
        page, frame = cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)
        if page == 15:
            assert frame == 0
            self.markers += 1
            return
        self.pages.append((page, frame))
        self.lower.append([])

    def native(self, cpu, pc, size, _):
        r0, r1 = cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)
        r2, r3 = cpu.reg_read(UC_ARM_REG_R2), cpu.reg_read(UC_ARM_REG_R3)
        sp = cpu.reg_read(UC_ARM_REG_SP)
        self.calls.append(pc)
        out = 1
        if pc == 0x0201ac88:
            out = BG
        elif pc == INIT_HIDDEN:
            assert 1 <= self.pages[-1][0] <= 13
            intro = self.pages[-1][0] == 1
            assert r0 == BG and not self.get(SUB_MAP) and not self.get(MAIN_MAP) and not self.window
            assert (r1, r3, self.get(sp)) == (2 if intro else 5, 0, 0)
            assert (self.get(r2+18, 2), self.get(r2+21, 1)) == (0x041d if intro else 0x011d, 0)
            self.transfer = ['hidden']
            if self.fail != 'map':
                self.put(MAIN_MAP if intro else SUB_MAP, SUB_PIXELS+0x5000)
        elif pc == 0x0201b1e4 and r1 in (2, 5):
            raise AssertionError('layer enabled before transfer')
        elif pc == 0x0201bb4c and r1 in (2, 5):
            layer = MAIN_MAP if r1 == 2 else SUB_MAP
            assert r0 == BG and self.get(layer) and not self.window
            self.put(layer, 0)
            self.transfer.append('free')
        elif pc == ON_VBLANK:
            assert self.transfer == ['hidden', 'copy', 'remove', 'free']
            assert self.window is None and not self.get(SUB_MAP) and not self.get(MAIN_MAP)
            assert r0 & 1 and EXTRA < r0 < EXTRA+EXTRA_LIMIT and r2 == 0
            assert 0 < r1 == self.get(EPOCH, 2)
            self.transfer.append('schedule')
            out = 0
            if self.fail != 'task':
                out = 0x02160000 + self.calls.count(ON_VBLANK)*32
                self.tasks.append((out, r0, r1))
        elif pc == DESTROY:
            assert self.running == r0 and r0 not in self.destroyed
            self.destroyed.append(r0)
        elif pc == 0x02026354:
            self.put(TEXT, r0, 2)
            out = TEXT
        elif pc == 0x0201d40c and r2 in (2, 5):
            assert r0 == BG and SP-1024 <= r1 <= SP-16 and self.get(MAIN_MAP if r2 == 2 else SUB_MAP)
            assert 1 <= self.pages[-1][0] <= 13
            x, y, w, h = (2, 2, 28, 20) if r2 == 2 else (3, 13, 25, 9)
            assert r3 == x and struct.unpack('<5I', cpu.mem_read(sp, 20)) == (y, w, h, 13, 1)
            if self.fail != 'window':
                self.window = r1
                self.end = SUB_PIXELS+32*w*h
                self.put(self.end, 0x01234567)
                self.put(r1+12, SUB_PIXELS)
        elif pc == 0x0201d520 and r0 != WINDOW:
            assert r0 == self.window and self.get(self.end) == 0x01234567
            assert self.get(SUB_PIXELS-4) == 0x76543210
            self.window = None
            self.transfer.append('remove')
        elif pc == 0x0201d40c:
            assert r1 == WINDOW
            self.put(WINDOW+12, PIXELS)
        elif pc == 0x0201d978 and r0 == WINDOW:
            cpu.mem_write(PIXELS, bytes([r1 & 255]) * 17920)
        elif pc == 0x0201d978:
            assert r0 == self.window and r1 == 255
            cpu.mem_write(SUB_PIXELS, bytes([255]) * (self.end-SUB_PIXELS))
        elif pc == 0x02028ea8:
            assert r0 == SAVE
            out = OPTIONS
        elif pc == 0x02007560:
            assert (r0, r1, self.get(cpu.reg_read(UC_ARM_REG_SP))) == (PIXELS, 38, 3552)
            cpu.mem_write(r0, SUB)
        elif pc == 0x0201bc28:
            if (r0, r1) in ((5, 1), (2, 1), (1, 0)):
                assert self.running and self.window is None and not self.get(SUB_MAP)
                assert not self.get(MAIN_MAP)
            if (r0, r1) == (5, 0) and self.tasks and self.get(ACTIVE) == 6:
                assert self.get(EPOCH, 2) == 0
            self.layers.append((r0, r1))
        elif pc == 0x0200e644 and r1 in (2, 5):
            assert r0 == BG and (r2, r3) == (988 if r1 == 2 else 256, 15) and self.window
            self.lower_frame.append(self.get(sp))
        elif pc == 0x0200e644:
            self.frames.append(self.get(sp))
        elif pc == 0x020200fc and r0 != WINDOW:
            assert r0 == self.window and r2 == TEXT and self.get(TEXT+2, 2) == 1
            assert self.get(TEXT+10, 2) == 65535
            page = self.pages[-1][0]
            row = len(self.lower[-1])
            assert 1 <= page <= 13 and self.get(sp+8) == 0x01020f
            assert self.get(sp) == ((56, 76, 104)[row] if page == 1 else 4+16*row)
            self.lower[-1].append(self.get(TEXT+8, 2))
        elif pc == 0x02002f30 and self.get(TEXT+8, 2) == 357:
            out = 58  # Widest confirmation caption.
        elif pc == 0x020200fc:
            assert r0 == WINDOW and self.get(TEXT+2, 2) == 1
            glyph = self.get(TEXT+8, 2)
            assert self.get(TEXT+10, 2) == 65535
            if glyph == 357:
                assert (r3, self.get(sp), self.get(sp+8)) == (101, 1, 0x0f0103)
                self.confirm += 1
            elif self.get(sp+8) == 0x030f00:
                assert (glyph, r3, self.get(sp)) == (0x12b, 89, 1)
                self.keys_a += 1
                assert self.keys_a == self.confirm
            else:
                assert 257 <= glyph <= 335
            if self.get(sp) == 142:
                if r3 == 8:
                    assert self.get(TEXT+8, 2) == 0x143 and self.get(sp+8) == 0x0f0100
                    self.keys_y += 1
                else:
                    assert r3 == 23
                    self.hints.append(self.get(TEXT+8, 2) - 257)
        elif pc == 0x0201d578 and r0 != WINDOW:
            assert self.window == r0
            self.transfer.append('copy')
        elif pc == 0x0201d578:
            self.copies += 1
            assert self.copies == self.markers == self.keys_y == self.keys_a == len(self.hints)
        elif pc == 0x02000ef4:
            assert r0 == 0xffffffff
            self.handoff.append(r1)
        elif pc == GUARD:
            self.ev_calls.append((r0, r1))
            if self.after_ev:
                self.after_ev()
            out = self.ev
        elif pc not in (0x0200fbf4, 0x02022be8, 0x0201acb0, 0x0201a910,
                        0x0201b1e4, 0x0201cae0, 0x0201c1c4, 0x02003030,
                        0x0200e998, 0x0201d978, 0x02002f30,
                        0x0200fa24, 0x0200fb5c, 0x0200604c, 0x0200e9bc,
                        0x0201d8c8, 0x0201d520, 0x02026380, 0x0201bb4c, 0x0201a9c4):
            raise AssertionError(f'unexpected call at {pc:x}')
        cpu.reg_write(UC_ARM_REG_R0, out)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def invoke(self, entry, arg0, arg1):
        cpu = self.cpu
        for reg, value in ((UC_ARM_REG_SP, SP), (UC_ARM_REG_LR, STOP|1),
                           (UC_ARM_REG_R0, arg0), (UC_ARM_REG_R1, arg1)):
            cpu.reg_write(reg, value)
        cpu.emu_start(entry, STOP, count=300000)
        assert cpu.reg_read(UC_ARM_REG_PC) == STOP and cpu.reg_read(UC_ARM_REG_SP) == SP
        assert self.window is None and self.get(SUB_MAP) == self.get(MAIN_MAP) == 0
        assert (self.get(PIXELS-4), self.get(PIXELS+17920), self.get(0x023d9ff0)) == (
            0x10203040, 0x40302010, 0xcafe0123)
        return cpu.reg_read(UC_ARM_REG_R0)

    def call(self, step):
        return self.invoke(self.callbacks[step], 0, STATE)

    def vblank(self):
        task, entry, generation = self.tasks.pop(0)
        self.running = task
        before = self.snapshot()
        self.invoke(entry, task, generation)
        self.running = None
        assert self.destroyed[-1:] == [task]
        assert self.snapshot() == before

    def keys(self, *keys):
        for k in keys:
            self.put(0x021d1150, k)
            self.put(0x021d1154, k)
            self.call(1)

    def repeat(self, key):
        self.put(0x021d1150, key)
        self.put(0x021d1154, 0)
        self.put(0x021d1158, key)
        self.call(1)
        self.put(0x021d1158, 0)

    def open(self):
        assert self.call(0) == 0 and self.call(0) == 1 and self.copies == 1
        self.put(STATE, 0)
        self.keys(A, 0)
        assert self.get(ACTIVE) == 1 + self.new*4
        return self

    def snapshot(self):
        return self.cpu.mem_read(SAVE, 0x2330c), self.cpu.mem_read(D1, 32)


class FirstTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.entries = assemble()
        cls.extra = assemble_extra()
        cls.blocks = payload(cls.code, cls.entries, bank(), cls.extra, help_bank())

    def sheet(self, **kw):
        return Sheet(self.blocks, **kw)

    def test_setup_between_save_initialization_and_oak_only(self):
        body = bytearray((i % 251 for i in range(864)))
        for offset, template in ((0x44, 0x02106068), (0x98, 0x023d9f50), (0x134, 0x023d9f40)):
            struct.pack_into('<I', body, offset, template)
        expected = body.copy()
        struct.pack_into('<I', expected, 0x44, 0x023d9f50)
        struct.pack_into('<I', expected, 0x98, 0x020fa15c)
        self.assertEqual(MENU[1], 0x021e5900)
        self.assertEqual((OAK, NEW_FIELD, CONTINUE_FIELD), (0x02106068, 0x020fa15c, 0x020fa16c))
        self.assertEqual(_redirect(bytes(body)), expected)
        for offset in (0x44, 0x98, 0x134):
            for byte in range(4):
                corrupt = body.copy()
                corrupt[offset+byte] ^= 0x80
                with self.assertRaisesRegex(ValueError, 'successor'):
                    _redirect(corrupt)
        for corrupt in (body[:-1], body+b'!', expected):
            with self.assertRaises(ValueError):
                _redirect(corrupt)

    def test_oak_native_callbacks_preserve_summary_guide(self):
        body = dict(self.blocks)
        self.assertEqual(len(body), 6)
        native = struct.pack('<3I', 0x021e5901, 0x021e5995, 0x021e5b49)
        self.assertEqual(body[OAK], native)
        self.assertTrue(all(a == OAK or a >= EXTRA for a in body))

        class Fixture:
            regions = {0x02088424: bytes.fromhex('004b1847f591ff01'),
                       0x0208856c: bytes.fromhex('004b18472992ff01'),
                       0x01ff91f4: bytes(80)}

            def arm(self, address, size):
                result = self.regions[address]
                assert len(result) == size
                return result

        image = Fixture()
        # Only the synthetic ITCM contents stand in for the existing host.
        with patch(__package__+'.sha', return_value=
                   '33fc20acbb2f33766702b93355cdb58b5d7c4c2871ad21ba5fb7c64d71613841') as digest:
            for after in (False, True):
                guide = struct.pack('<3I', 0x01ff9245, 0x01ff9285, 0x01ff930d)
                image.regions[OAK] = (native if after else guide) + struct.pack('<I', 53)
                _check_oak(image, native=after)
                digest.assert_called_with(bytes(80))
                with self.assertRaises(ValueError):
                    _check_oak(image, native=not after)
                for address in (OAK, 0x02088424, 0x0208856c):
                    raw = image.regions[address]
                    for j in range(len(raw)):
                        image.regions[address] = raw[:j]+bytes([raw[j]^1])+raw[j+1:]
                        with self.assertRaises(ValueError):
                            _check_oak(image, native=after)
                    image.regions[address] = raw
            digest.return_value = '0'*64
            with self.assertRaises(ValueError):
                _check_oak(image, native=True)

    def test_only_absent_runs_graphics(self):
        for new in (0, 1):
            for status, guard in ((0, 90), (2, 90), (3, 90), (4, 90), (1, 0)):
                b = self.sheet(new=new, status=status, guard=guard)
                before = b.snapshot()
                self.assertEqual((b.call(0), b.call(1), b.call(2)), (1, 1, 1))
                self.assertEqual(b.calls, [0x02000ef4])
                self.assertEqual(b.handoff, [OAK if new else CONTINUE_FIELD])
                self.assertEqual(b.snapshot(), before)

    def test_b_discards_everything_including_preview(self):
        for new in (0, 1):
            b = self.sheet(new=new, frame=19, color=0xc963)
            before = b.snapshot()
            b.open()
            b.keys(X, A|B, LEFT, DOWN, LEFT, DOWN, RIGHT, RIGHT, DOWN, RIGHT,
                   DOWN, RIGHT, DOWN, RIGHT, DOWN, RIGHT, DOWN, RIGHT)
            self.assertEqual((b.get(DRAFT, 1), b.get(DRAFT+1, 1)), (11, 3))
            self.assertEqual(b.frames[-2:], [19, 0])
            b.keys(DOWN, UP, B)
            self.assertEqual(b.snapshot(), before)
            self.assertEqual(b.ev_calls, [])
            self.assertEqual((b.get(STATE), b.call(1), b.call(2)), (1, 1, 1))
            self.assertEqual(b.layers, [(5, 0), (4, 1), (1, 1), (2, 0), (5, 0), (4, 0)])
            self.assertEqual(b.calls.count(0x02007560), 1)
            self.assertEqual(b.cpu.mem_read(0x06200000, 1472), SUB[:1472])
            self.assertEqual(b.cpu.mem_read(0x0620f000, 2048), SUB[1472:3520])
            self.assertEqual(b.cpu.mem_read(0x05000400, 32), SUB[3520:])
            self.assertEqual(b.get(0x04001008, 2), 0x1e01)
            self.assertEqual(b.handoff, [OAK if new else CONTINUE_FIELD])

    def test_custom_commits_only_the_owned_bytes(self):
        for new in (0, 1):
            b = self.sheet(new=new).open()
            saved, chunk = b.snapshot()
            b.keys(LEFT, DOWN, DOWN, RIGHT, DOWN, LEFT, DOWN, RIGHT, DOWN, RIGHT,
                   DOWN, RIGHT, DOWN, RIGHT, DOWN, LEFT, DOWN, LEFT, DOWN, RIGHT, DOWN, LEFT)
            self.assertEqual(b.snapshot(), (saved, chunk))
            b.keys(A)
            self.assertEqual(b.ev_calls, [(SAVE, new)])
            self.assertEqual(b.get(STATE), 2 if new else 1)
            struct.pack_into('<I', saved, 0x10ac, V2|127)
            struct.pack_into('<HH', saved, 0x110, 0x8182|(19<<10), 0xc964)
            chunk[1] = chunk[20] = chunk[22] = 1
            chunk[24] = 3
            self.assertEqual(b.snapshot(), (saved, chunk))
            if new:
                b.vblank()
                b.keys(B)
            self.assertEqual((b.call(1), b.call(2)), (1, 1))
            self.assertEqual(b.snapshot(), (saved, chunk))
            self.assertEqual(b.handoff, [OAK if new else CONTINUE_FIELD])

    def test_challenge_retains_custom_rules_and_tm(self):
        b = self.sheet(raw=V2|65, starter=False).open()
        self.assertEqual((b.get(DRAFT+36, 1), b.get(DRAFT+7, 1)), (0, 0))
        b.keys(DOWN, DOWN, DOWN, RIGHT, UP, RIGHT, DOWN, RIGHT, A)
        self.assertEqual(b.get(RULES), V3|227)
        self.assertEqual(b.ev_calls, [(SAVE, 0)])
        self.assertEqual(b.get(D1+24, 1), 1)
        self.assertEqual(b.get(D1, 2), 0x0101)

    def test_return_to_custom_preserves_subchoices(self):
        for key in (LEFT, RIGHT):
            b = self.sheet(raw=V2|127).open()
            before = b.cpu.mem_read(DRAFT+7, 5)
            b.keys(DOWN, DOWN, key)
            self.assertEqual(b.get(DRAFT+2, 1), 8)
            b.keys(LEFT if key == RIGHT else RIGHT)
            self.assertEqual(b.get(DRAFT+2, 1), 12)
            self.assertEqual(b.cpu.mem_read(DRAFT+7, 5), before)
            b.keys(A)
            self.assertEqual(b.get(RULES), V2|127)
            self.assertEqual(b.ev_calls, [])

    def test_repeat_only_scrolls_and_previews_frames(self):
        b = self.sheet().open()
        for key in (LEFT, RIGHT, A, B, UP|DOWN, DOWN|A):
            b.repeat(key)
        self.assertEqual((b.get(STATE), b.copies), (0, 1))
        for expected in (1, 2, 7, 8):
            b.repeat(DOWN)
            self.assertEqual(b.get(DRAFT, 1), expected)
        b.repeat(LEFT)
        b.repeat(RIGHT)
        self.assertEqual(b.frames[-2:], [19, 0])
        b.repeat(UP)
        self.assertEqual(b.get(DRAFT, 1), 7)
        self.assertEqual(b.get(STATE), 0)

    def test_y_key_is_on_the_main_sheet_with_clear_space_before_the_hint(self):
        b = self.sheet().open()
        # Native text drawing is simulated, so only the round background
        # should alter any of the 4,480 pixels below the final option.
        data = b.cpu.mem_read(PIXELS, 17920)
        actual = set()
        for y in range(140, 160):
            for x in range(224):
                offset = 32 * (28 * (y // 8) + x // 8) + 4 * (y % 8) + x % 8 // 2
                color = (data[offset] >> (4 * (x % 2))) & 15
                if color != 15:
                    actual.add((x, y, color))
        widths = (5, 9, 11, 11, 13, 13, 13, 13, 13, 11, 11, 9, 5)
        expected = {(x, y, 1) for y, w in enumerate(widths, 143)
                    for x in range(10 - w//2, 11 + w//2)}
        self.assertEqual(actual, expected)
        self.assertEqual((b.keys_y, b.hints, b.lower), (1, [14], [[]]))
        b.keys(Y, B)
        self.assertEqual(b.cpu.mem_read(PIXELS, 17920), data)
        self.assertEqual((b.copies, b.keys_y, b.layers[-1]), (1, 1, (5, 0)))

    def test_help_tracks_setting_not_screen_row(self):
        for new in (0, 1):
            b = self.sheet(new=new, raw=V2|64, frame=19).open()
            self.assertEqual(b.pages, [(0, 0)])
            self.assertEqual(b.lower, [[]])
            before = b.snapshot()
            for row in range(12):
                self.assertEqual(b.get(DRAFT, 1), row)
                self.assertEqual(b.hints[-1], 14+row)
                draft = b.cpu.mem_read(DRAFT, 64)
                copies = b.copies
                b.keys(Y, RIGHT, DOWN, A|B, UP)
                b.repeat(UP)
                self.assertEqual(b.pages[-1], (row+2, 19))
                self.assertEqual(b.lower[-1], list(range(361+row*4, 365+row*4)))
                self.assertEqual(b.lower_frame[-1], 19)
                self.assertEqual(b.get(DRAFT+64, 1), 1)
                self.assertEqual(len(b.tasks), 1)
                self.assertEqual(b.layers.count((5, 1)), row)
                b.vblank()
                self.assertEqual(b.layers[-1], (5, 1))
                b.keys((Y, A, B)[row % 3])
                self.assertEqual(b.get(DRAFT+64, 1), 0)
                self.assertEqual(b.pages[-1], (14, 19))
                self.assertEqual(b.lower[-1], [])
                self.assertEqual(b.layers[-1], (5, 0))
                self.assertEqual((b.get(STATE), b.copies), (0, copies))
                self.assertEqual(draft, b.cpu.mem_read(DRAFT, 64))
                self.assertEqual(b.snapshot(), before)
                b.keys(DOWN)
            self.assertEqual(b.calls.count(0x02007560), 1)
            self.assertEqual((len(b.destroyed), b.tasks), (12, []))
            b.keys(B)
            self.assertEqual(b.get(STATE), 1)
            self.assertEqual(b.snapshot(), before)

    def test_help_after_refusal_retains_pending_reason(self):
        b = self.sheet(new=1).open()
        before = b.snapshot()
        b.ev = 1
        b.keys(DOWN, DOWN, RIGHT, RIGHT, A)
        self.assertEqual(b.get(DRAFT+3, 1), 1)
        b.keys(Y, A)
        self.assertEqual(b.pages[-2:], [(4, 0), (14, 0)])
        self.assertEqual((b.get(DRAFT+3, 1), b.get(STATE)), (1, 0))
        self.assertEqual(b.hints[-1], 26)
        self.assertEqual(b.ev_calls, [(SAVE, 1)])
        self.assertEqual(b.snapshot(), before)

    def test_welcome_once_after_new_game_commit(self):
        for key in (0, A, B):
            b = self.sheet(new=1, frame=11).open()
            b.keys(LEFT, A)
            self.assertEqual((b.get(STATE), b.get(ACTIVE)), (2, 6))
            self.assertEqual((b.get(D1), b.get(DRAFT+65, 1)), (0x01000100, 90))
            self.assertEqual(b.pages, [(0, 0), (1, 11)])
            self.assertEqual(b.lower[-1], [358, 359, 360])
            self.assertEqual(b.lower_frame, [11])
            self.assertNotIn((5, 1), b.layers)
            self.assertEqual(b.layers[-1], (1, 1))
            self.assertNotIn((2, 1), b.layers)
            b.vblank()
            self.assertEqual(b.layers[-2:], [(1, 0), (2, 1)])
            self.assertNotIn((5, 1), b.layers)
            self.assertEqual(b.cpu.mem_read(0x06200000, 1472), SUB[:1472])
            self.assertEqual(b.cpu.mem_read(0x0620f000, 2048), SUB[1472:3520])
            committed = b.snapshot()
            if not key:
                for _ in range(89):
                    b.keys(Y)
                self.assertEqual((b.get(STATE), b.get(DRAFT+65, 1)), (2, 1))
            b.keys(key)
            self.assertEqual((b.get(STATE), b.call(1), b.call(2)), (1, 1, 1))
            self.assertEqual(b.handoff, [OAK])
            self.assertEqual(b.layers[-3:], [(2, 0), (5, 0), (4, 0)])
            self.assertEqual(b.snapshot(), committed)
            self.assertEqual(b.pages, [(0, 0), (1, 11)])
        b = self.sheet().open()
        b.keys(A)
        self.assertEqual((b.pages, b.get(STATE)), ([(0, 0)], 1))

    def test_queued_reveal_cannot_revive_closed_or_replaced_help(self):
        for reopen in (False, True):
            b = self.sheet().open()
            b.put(EPOCH, 65535, 2)
            b.keys(DOWN)
            self.assertEqual(b.get(EPOCH, 2), 65535)  # Main Y only.
            b.keys(Y, B)
            self.assertEqual((b.tasks[0][2], b.get(EPOCH, 2)), (1, 2))
            if reopen:
                b.keys(Y)
                self.assertEqual(b.tasks[1][2], 3)
            old = b.tasks[0][0]
            b.vblank()
            self.assertEqual((b.destroyed, b.calls[-1]), ([old], DESTROY))
            self.assertNotIn((5, 1), b.layers)
            if reopen:
                b.vblank()
                self.assertEqual(b.layers.count((5, 1)), 1)
            self.assertEqual(b.tasks, [])

    def test_rejected_reveal_destroys_its_task_without_publishing(self):
        for address, value, size in ((ACTIVE, 0, 4), (ACTIVE, 2, 4), (ACTIVE, 8, 4),
                                     (UI_GUARD, 0x54, 1), (EPOCH, 0, 2), (EPOCH, 0x102, 2)):
            with self.subTest(address=hex(address), value=value):
                b = self.sheet().open()
                b.keys(Y)
                task, _, epoch = b.tasks[0]
                self.assertEqual(epoch, 2)
                b.put(address, value, size)
                start = len(b.calls)
                b.vblank()
                self.assertEqual(b.calls[start:], [DESTROY])
                self.assertEqual((b.destroyed, b.tasks), ([task], []))
                self.assertNotIn((5, 1), b.layers)

    def test_welcome_task_delayed_until_after_fade_cannot_enable_layer(self):
        b = self.sheet(new=1).open()
        b.keys(A)
        task, _, epoch = b.tasks[0]
        self.assertEqual((b.get(STATE), epoch), (2, 2))
        b.keys(B)
        self.assertEqual((b.get(STATE), b.call(1)), (1, 1))
        # Exit has not reset the outcome yet. The fade itself must
        # invalidate the pending task before switching off both layers.
        self.assertEqual((b.get(ACTIVE), b.get(EPOCH, 2)), (6, 0))
        self.assertEqual(b.layers[-3:], [(2, 0), (5, 0), (4, 0)])
        start = len(b.calls)
        b.vblank()
        self.assertEqual((b.calls[start:], b.destroyed, b.tasks), ([DESTROY], [task], []))
        self.assertNotIn((5, 1), b.layers)
        self.assertNotIn((2, 1), b.layers)
        self.assertNotIn((1, 0), b.layers)
        self.assertEqual((b.call(2), b.handoff), (1, [OAK]))

    def test_lower_allocation_failure_leaves_the_sheet_usable(self):
        for fail in ('map', 'window', 'task'):
            b = self.sheet(new=1)
            b.fail = fail
            b.open()
            b.keys(Y)
            self.assertEqual(b.get(DRAFT+64, 1), 0)
            b.keys(LEFT, A)
            self.assertEqual(b.get(D1, 2), 0x0100)
            self.assertEqual(b.pages, [(0, 0), (2, 0), (1, 0)])
            self.assertEqual((b.get(STATE), b.call(1), b.call(2)), (1, 1, 1))
            self.assertEqual(b.handoff, [OAK])
            self.assertEqual(b.calls.count(ON_VBLANK), 2 if fail == 'task' else 0)
            self.assertEqual((b.tasks, b.destroyed), ([], []))
            self.assertNotIn((5, 1), b.layers)
            self.assertNotIn((2, 1), b.layers)
            self.assertNotIn((1, 0), b.layers)

    def test_preserve_foreign_values(self):
        b = self.sheet(raw=0x33564701, color=0xc960, frame=20, wifi=4, anim=7).open()
        saved, chunk = b.snapshot()
        self.assertEqual(list(b.cpu.mem_read(DRAFT+20, 12)), [1, 1] + [0]*10)
        b.keys(DOWN, DOWN, RIGHT)
        self.assertEqual(b.get(DRAFT+3, 1), 3)
        b.keys(A)
        chunk[0] = chunk[1] = chunk[19] = chunk[20] = 1
        self.assertEqual(b.snapshot(), (saved, chunk))

    def test_ev_guard_and_stale_owner_never_partially_apply(self):
        for new in (0, 1):
            for reason in (1, 2, 3, 255):
                b = self.sheet(new=new).open()
                before = b.snapshot()
                b.ev = reason
                b.keys(DOWN, DOWN, RIGHT, RIGHT, A)
                self.assertEqual(b.get(DRAFT+3, 1), min(reason, 3))
                self.assertEqual(b.snapshot(), before)
                self.assertEqual(b.get(STATE), 0)
                b.keys(LEFT, A)
                self.assertEqual(b.get(RULES), V2|64)
        for address in (OWNER, SAVE+0xe54, SAVE+0x2305c, SAVE+0x2302c, D1, D1+3, D1+4,
                        D1+19, D1+20, D1+22, D1+24, RULES, OPTIONS, OPTIONS+2,
                        0x023d8e41, 0x023da240, 0x021d1154):
            with self.subTest(address=hex(address)):
                b = self.sheet().open()
                b.keys(DOWN, DOWN, RIGHT, RIGHT)
                snapshots = []
                def interrupt():
                    b.put(address, b.get(address, 1) ^ 1, 1)
                    snapshots.append(b.snapshot())
                b.after_ev = interrupt
                b.keys(A)
                self.assertEqual(b.get(DRAFT+3, 1), 4)
                self.assertEqual([b.snapshot()], snapshots)
                self.assertEqual(b.get(STATE), 0)

    def test_reject_foreign_image_and_bad_linkage(self):
        with patch(__package__+'.assemble') as compiler:
            with self.assertRaisesRegex(ValueError, 'complete Options'):
                apply(b'', 'IT', None)
            compiler.assert_not_called()
        for code, symbols, text in ((b'', self.entries, bank()), (self.code, {}, bank()),
                                    (self.code, self.entries, bank()[:-1]+b'!'),
                                    (self.code, dict(self.entries, **{ENTRIES[0]: BASE}), bank())):
            with self.assertRaises(ValueError):
                payload(code, symbols, text, self.extra, help_bank())
        for extra, help_text in ((self.extra[:-2], help_bank()), (self.extra, help_bank()[:-1])):
            with self.assertRaises(ValueError):
                payload(self.code, self.entries, bank(), extra, help_text)
