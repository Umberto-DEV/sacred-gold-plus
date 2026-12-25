"""ROM-free execution of the actual Thumb slices, with native continuations as stops."""
from pathlib import Path
import struct
import tempfile
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP)

from sgp131.overworld import BANNER, assemble


INFO, CHAR, SOURCE, PIXELS = 0x2200000, 0x2200100, 0x2201000, 0x2203000
STACK, RETURN = 0x2207000, 0x2207800
UPLOAD, MOVE, DRAW, PRINT, SET_STATE = (BANNER + i for i in (0x48, 0xa2, 0x10a, 0x11e, 0x126))
STOPS = {UPLOAD, MOVE, DRAW, PRINT, SET_STATE, RETURN}


class MapNameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            cls.code, symbols = assemble(Path(directory), 'overworld/map_name.S', BANNER, ('icon_copy',))
        if symbols['icon_copy'] != BANNER + 1 or len(cls.code) != 0x21c:
            raise ValueError('map-name code geometry')

    def setUp(self):
        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(BANNER & ~0xfff, 0x1000)
        cpu.mem_map(INFO, 0x8000)
        cpu.mem_write(BANNER, self.code)
        cpu.hook_add(UC_HOOK_CODE, self.stop)
        # Native callback uses a signed halfword offset relative to its jump table.
        self.descend = 0x9c + struct.unpack_from('<h', self.code, 0x9c)[0]

    def stop(self, cpu, pc, size, data):
        if pc in STOPS:
            self.exit = pc
            cpu.emu_stop()

    def run_slice(self, offset):
        self.exit = None
        self.cpu.emu_start((BANNER + offset) | 1, 0, count=2000)
        self.assertIn(self.exit, STOPS)
        return self.exit

    def test_icon_copy_keeps_skipped_tile_window_edges_and_guard_bytes(self):
        cpu = self.cpu
        src = bytes((i * 43 + (i >> 5)) % 256 for i in range(96 * 32))
        cpu.mem_write(SOURCE, src)
        cpu.mem_write(INFO + 0x34, struct.pack('<I', CHAR))
        cpu.mem_write(CHAR + 0x14, struct.pack('<I', SOURCE))
        cpu.mem_write(INFO + 0x2c, struct.pack('<I', PIXELS))
        cpu.reg_write(UC_ARM_REG_R6, INFO)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        guard = b'\x9b' * 32
        # The real fill clears the window. A nonzero border catches over-wide copies.
        expected = bytearray(b'\xc3' * (32 * 5 * 32))
        cpu.mem_write(PIXELS - 32, guard + expected + guard)
        for tile in range(68):
            y, x = divmod(tile, 17)
            pos = (32 * y + x) * 32
            expected[pos:pos + 32] = src[(tile + 1) * 32:(tile + 2) * 32]
        self.assertEqual(self.run_slice(0), UPLOAD)
        self.assertEqual(cpu.mem_read(PIXELS - 32, len(expected) + 64), guard + expected + guard)
        self.assertEqual(cpu.mem_read(SOURCE, len(src)), src)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_R6), INFO)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), STACK)

    def start(self, icon):
        # The native constructor has registered the task at Y=38 and owns its string.
        cpu = self.cpu
        cpu.mem_write(INFO + 4, b'\x01')
        cpu.mem_write(INFO + 0x40, struct.pack('<I', CHAR))
        cpu.mem_write(STACK, struct.pack('<4I', 0, 11, 12, RETURN | 1))
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_R4, INFO)
        cpu.reg_write(UC_ARM_REG_R5, icon)
        self.assertEqual(self.run_slice(0x1fa), RETURN)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), STACK + 16)
        self.assertEqual(cpu.mem_read(INFO + 0x31, 1)[0], icon)
        self.assertEqual(self.count(), 3)

    def count(self):
        return int.from_bytes(self.cpu.mem_read(INFO + 0x10, 2), 'little')

    def tick(self, queued=False):
        cpu = self.cpu
        cpu.mem_write(STACK, struct.pack('<2I', 11, RETURN | 1))
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_R4, INFO)
        # At the top of an ascent the original task invokes DRAW directly.
        result = DRAW if queued else self.run_slice(self.descend)
        work = []
        if result == DRAW:
            work.append('draw')
            result = self.run_slice(0x11c)
        if result == PRINT:
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R1), CHAR)
            work.append('print')
            result = self.run_slice(0x124)
        if result == RETURN:
            self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), STACK + 8)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R4), 11)
        else:
            self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), STACK)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R4), INFO)
            if result == SET_STATE:
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), 1)
                work.append('descend next')
            else:
                self.assertEqual(result, MOVE)
                work.append('move')
        return work

    def test_first_move_waits_for_both_frame_and_text(self):
        self.start(4)
        for count, work in [(2, []), (1, ['draw']), (0, ['print', 'move']), (0, ['move'])]:
            self.assertEqual(self.tick(), work)
            self.assertEqual(self.count(), count)

    def test_position_eases_at_the_visible_end_and_keeps_ten_ticks(self):
        cpu = self.cpu
        # Replay the two patch sites up to the native store and clamp.
        def distance(offset, y):
            cpu.reg_write(UC_ARM_REG_R0, y)
            cpu.emu_start((BANNER+offset) | 1, BANNER+offset+2, count=10)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), BANNER+offset+2)
            return struct.unpack('<i', struct.pack('<I', cpu.reg_read(UC_ARM_REG_R0)))[0]
        for offset, start, expected in (
            (0xa4, 38, [31,25,20,16,12,9,6,3,1,0]),
            (0xe2, 0, [2,5,8,11,15,19,24,29,35,38]),
        ):
            y = start
            for position in expected:
                y = min(38, max(0, distance(offset, y)))
                self.assertEqual(y, position)
        # Replacing a sign while it is sliding may reverse at any height.
        for y in range(39):
            self.assertLess(distance(0xa4, y), y)
            self.assertGreater(distance(0xe2, y), y)

    def test_cancel_then_restart_always_draws_new_icon_before_text(self):
        for elapsed in range(3):
            with self.subTest(elapsed=elapsed):
                self.start(3)
                for _ in range(elapsed):
                    self.tick()
                # Reset destroys the native task and clears its state and hold time.
                self.cpu.mem_write(INFO, bytes(0x1c))
                self.start(8)
                self.assertEqual(self.tick(), [])
                self.assertEqual(self.tick(), ['draw'])
                self.assertEqual(self.tick(), ['print', 'move'])
                self.assertEqual(self.cpu.mem_read(INFO + 0x31, 1)[0], 8)

    def test_reversal_replaces_pending_work_and_keeps_native_queue_order(self):
        for elapsed in range(4):
            with self.subTest(elapsed=elapsed):
                self.start(3)
                for _ in range(elapsed):
                    self.tick()
                # The native reversal clears the timer and keeps the last requested icon.
                self.cpu.mem_write(INFO + 4, b'\x02')
                self.cpu.mem_write(INFO + 0x10, bytes(2))
                self.cpu.mem_write(INFO + 0x31, b'\x07')
                self.assertEqual(self.tick(queued=True), ['draw', 'print', 'descend next'])
                self.cpu.mem_write(INFO + 4, b'\x01')
                self.assertEqual(self.tick(), ['move'])
                self.assertEqual(self.cpu.mem_read(INFO + 0x31, 1)[0], 7)
