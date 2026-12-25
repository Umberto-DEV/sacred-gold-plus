"""Run the linked step and storage owners without a cartridge or a real save."""
import struct
import tempfile
import unittest
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1,
                               UC_ARM_REG_R2 as R2, UC_ARM_REG_LR as LR,
                               UC_ARM_REG_PC as PC, UC_ARM_REG_SP as SP)

from sgp12.rom import bl_thumb
from sgp13 import shiny, shiny_core, training
from . import bag_foreign, overworld
from .test_ui import nonproduction_native_compiler_contract


BASE, STATE, RUNTIME = 0x023D2E54, training.STATE, 0x023CB200
FS, SAVE, OPTIONS = 0x02200000, 0x02210000, 0x02240000
STACK, STOP = 0x027E3700, 0x023FF000
SECTORS = (0x31000, 0x71000)
READ, WRITE = 0x0202877C, 0x02028758
OWNER, READY = 0x023D16A0, bag_foreign.STORAGE_READY


class FieldStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            adapter, symbols = overworld.assemble(
                folder, 'shiny/field_step.S', BASE, ('step', 'batch'))
            with nonproduction_native_compiler_contract(
                    training, bag_foreign, shiny, shiny_core):
                resident, _ = bag_foreign.compile_successor(folder)
                native, cls.entry = shiny.compile_native(folder)
                core, cls.core = shiny_core.compile_native(folder)
        cls.images = [(training.BASE, resident), (shiny.BASES['native'], native),
                      (shiny_core.BASE, core), (BASE, adapter)]
        if BASE + len(adapter) > training.CONFIG:
            raise AssertionError('Field step overlaps Training configuration')
        for pc, name in [(0x023C97C4, 'step'), (0x023D1706, 'batch')]:
            cls.images.append((pc, bl_thumb(pc, symbols[name])))

    def setUp(self):
        m = self.m = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        m.mem_map(0x02000000, 0x400000)
        m.mem_map(0x027E0000, 0x4000)
        for address, data in self.images:
            m.mem_write(address, bytes(data))
        self.flash = bytearray(b'\xff' * 0x80000)
        self.reads, self.writes, self.error_at = [], [], None
        for address in (READ, WRITE, 0x0202D0FC, 0x02028EA8):
            m.hook_add(UC_HOOK_CODE, self.service, begin=address, end=address)
        self.put(0x023CB114, self.core['sgp_shiny_valid'])
        self.put(0x023CB12C, bag_foreign.TRAINING_SHINY_ACCESS)
        self.put(0x021D4158, FS)
        self.put(FS + 12, SAVE)
        self.put(RUNTIME, 0x594E4853, 1, 0, 0, FS, SAVE, OPTIONS)
        self.put(STATE, 0x31544E52, SAVE, 1, 1, 1)

    def put(self, address, *values):
        self.m.mem_write(address, struct.pack(f'<{len(values)}I', *values))

    def service(self, m, address, size, user):
        # Only the native statistic, options lookup and flash I/O are simulated.
        pos, buf, count = [m.reg_read(r) for r in (R0, R1, R2)]
        if address == READ:
            if BASE <= m.reg_read(LR) - 1 < training.CONFIG:
                # The record reader also requests 256 bytes on a different stack.
                self.assertIn(count, (224, 256))
                # The exact base of the active caller's 452-byte record.
                self.assertEqual(buf, m.reg_read(SP) + 128 + 32)
                self.assertEqual(buf & 3, 0)
            self.reads.append((pos, count))
            result = int(len(self.reads) != self.error_at)
            if result:
                m.mem_write(buf, bytes(self.flash[pos:pos + count]))
        elif address == WRITE:
            self.writes.append((pos, count))
            self.flash[pos:pos + count] = m.mem_read(buf, count)
            result = 1
        else:
            result = OPTIONS if address == 0x02028EA8 else 77
        m.reg_write(R0, result)
        m.reg_write(PC, m.reg_read(LR))

    def call(self, pc, *args):
        m = self.m
        for reg, value in zip((R0, R1, R2), args):
            m.reg_write(reg, value)
        m.reg_write(SP, STACK)
        m.reg_write(LR, STOP | 1)
        m.mem_write(STACK, b'Z' * 16)
        m.emu_start(pc | 1, STOP, count=200000)
        self.assertEqual((m.reg_read(PC), m.reg_read(SP)), (STOP, STACK))
        self.assertEqual(m.mem_read(STACK, 16), b'Z' * 16)
        return m.reg_read(R0)

    def step(self, which=0, fs=FS):
        self.assertEqual(self.call(self.entry['sgp_shiny_step_impl'], 0, which, fs), 77)
        return self.m.mem_read(RUNTIME + 48, 1)[0]

    def test_idle_uses_resident_record_only_and_never_admits_a_later_read(self):
        for mode, target in [(0, 0), (1, 0), (0, 132)]:
            self.put(STATE + 244, (mode << 24) | target)
            before = self.m.mem_read(STATE, 1056)
            self.assertEqual(self.step(), 0)
            self.assertEqual(self.m.mem_read(STATE, 1056), before)
        self.assertFalse(self.reads)
        self.flash[0x71FFF] = 0
        self.assertEqual(self.call(bag_foreign.TRAINING_SHINY_ACCESS, FS, FS + 256, 0), 0)
        self.assertTrue(self.reads)
        self.assertFalse(self.writes)

    def test_legacy_and_changed_owner_still_run_admission(self):
        for offset, value in ((16, 0), (4, SAVE + 4), (0, 0)):
            self.put(STATE, 0x31544E52, SAVE, 1, 1, 1)
            self.put(STATE + 1052, 0)
            self.put(STATE + offset, value)
            self.reads.clear()
            self.assertEqual(self.step(), 0)
            self.assertTrue(self.reads)
            self.assertEqual(self.m.mem_read(STATE + 1052, 4), b'\1\0\0\0')
        self.assertFalse(self.writes)

    def test_read_only_or_detached_hunt_cannot_charge(self):
        self.put(STATE + 244, (1 << 24) | 132)
        self.put(STATE + 12, 0)
        self.assertEqual(self.step(), 0)
        self.put(STATE + 12, 1)
        self.put(FS + 12, SAVE + 4)
        self.assertEqual(self.step(), 0)
        self.assertFalse(self.reads)
        self.assertFalse(self.writes)

    def test_hunt_charges_only_after_success_and_saturates(self):
        self.put(STATE + 244, (1 << 24) | 132)
        self.assertEqual(self.step(which=1), 0)
        self.assertEqual(self.step(fs=FS + 4), 0)
        self.assertFalse(self.reads)
        self.error_at = 9
        self.assertEqual(self.step(), 0)
        self.assertEqual(len(self.reads), self.error_at)
        self.error_at = None
        self.assertEqual(self.step(), 1)
        count = len(self.reads)
        self.assertEqual([self.step() for _ in range(40)], list(range(2, 41)) + [40])
        self.assertEqual(len(self.reads), count)
        self.assertFalse(self.writes)

    def test_both_banks_exact_coverage_foreign_bytes_and_io_errors(self):
        # Two sectors with an erased marker. A lease is read separately, never
        # included in a batch, and each bank's two records are still validated.
        reads = [(addr, 452) for addr in (0x30000, 0x30200, 0x70000, 0x70200)]
        for bank in SECTORS:
            reads.append((bank + 1024, 32))
            for off in range(0, 4096, 256):
                skip = 32 if off == 1024 else 0
                reads.append((bank + off + skip, 256 - skip))
            reads.extend([(bank, 256), (bank + 512, 256)])
        self.assertEqual(self.call(READY), 1)
        self.assertEqual(self.reads, reads)
        for i, (start, length) in enumerate(reads, 1):
            self.reads.clear()
            self.error_at = i
            self.assertEqual(self.call(READY), 0, i)
            self.assertEqual(self.reads, reads[:i])
            self.error_at = None
            for addr in (start, start + length - 1):
                # 0x42 alone would be a legitimate partial Bag marker.
                self.flash[addr] = 0xA6
                self.assertEqual(self.call(READY), 0, hex(addr))
                self.flash[addr] = 255
        self.assertFalse(self.writes)

    def test_writer_and_unexpected_callers_keep_the_old_32_byte_buffer(self):
        bank = SECTORS[1]
        self.assertEqual(self.call(OWNER, bank, 2), 1)
        self.assertEqual([n for _, n in self.reads], [32] * 128)
        self.assertFalse(self.writes)
        self.flash[bank + 4095] = 0
        self.assertEqual(self.call(OWNER, bank, 1), 0)
        self.assertFalse(self.writes)
        self.flash[bank + 4095] = 255
        self.assertEqual(self.call(OWNER, bank, 1), 1)
        self.assertEqual(self.writes, [(bank + 1024, 32)])
        marker = self.flash[bank + 1024:bank + 1056]
        self.assertEqual(marker[:4], b'TNO1')
        self.writes.clear()
        for end in range(33):
            self.flash[bank + 1024:bank + 1056] = marker[:end].ljust(32, b'\xff')
            before = self.flash[:]
            self.assertEqual(self.call(READY), 1)
            self.assertEqual(self.flash, before)
        self.flash[bank:bank + 8] = b'TNR1\x03\x00\x00\x01'
        self.assertEqual(self.call(READY), 0)
        self.assertFalse(self.writes)
