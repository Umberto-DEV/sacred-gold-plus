"""Exercise both hooks in isolation with synthetic camera and trainer data."""
import struct
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4, UC_ARM_REG_R5,
                               UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)
from . import field_landing as landing


class FieldLanding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.entries = landing.assemble(None)

    def test_only_the_lowered_target_uses_the_correction(self):
        for pitch, fov, active in ((-7230, 1857, True), (-7230, 1473, False),
                                   (-8862, 1473, False), (-8862, 1857, False), (0, 0, False)):
            for event, previous, correction in [('cutin', 96, -8)] + [
                    ('land', 93 + delta, delta) for delta in (-4, -6, -7, -8)]:
                with self.subTest(pitch=pitch, fov=fov, event=event, y=previous):
                    self.check_hook(pitch, fov, event, previous, correction, active)

    def check_hook(self, pitch, fov, event, previous, correction, active):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_write(landing.START, self.code)
        camera, jump, vector, stack, stop = 0x2300000, 0x2310000, 0x2320000, 0x2330000, 0x2340000
        if fov:
            cpu.mem_write(0x021D2204, struct.pack('<I', camera))
            cpu.mem_write(camera + 60, struct.pack('<h', pitch))
            cpu.mem_write(camera + 70, struct.pack('<H', fov))
        cpu.mem_write(jump + 20, struct.pack('<i', correction << 12))
        cpu.mem_write(vector, struct.pack('<iii', 128 << 12, previous << 12, -32))
        for reg, value in ((UC_ARM_REG_R0, 42), (UC_ARM_REG_R1, vector), (UC_ARM_REG_R4, jump),
                           (UC_ARM_REG_R5, 37), (UC_ARM_REG_SP, stack), (UC_ARM_REG_LR, stop+1)):
            cpu.reg_write(reg, value)
        target = 0x020247D4 if event == 'land' else 0x0224A418
        cpu.mem_write(target, b'\x70\x47')  # bx lr
        cpu.emu_start(self.entries[event], target, count=64)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), target)
        self.assertEqual((cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)), (42, vector))
        y = previous + (correction if active else 0)
        self.assertEqual(struct.unpack('<iii', cpu.mem_read(vector, 12)), (128 << 12, y << 12, -32))
        cpu.emu_start(target+1, stop, count=8)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), stop)
        self.assertEqual((cpu.reg_read(UC_ARM_REG_R4), cpu.reg_read(UC_ARM_REG_R5)), (jump, 37))
        self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), stack)
