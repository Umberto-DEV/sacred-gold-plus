"""Run all three directory paths on a synthetic DS archive, without a ROM."""
from pathlib import Path
import struct
import tempfile
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1, UC_ARM_REG_R2 as R2,
                               UC_ARM_REG_R3 as R3, UC_ARM_REG_R4 as R4, UC_ARM_REG_R5 as R5,
                               UC_ARM_REG_SP as SP, UC_ARM_REG_PC as PC, UC_ARM_REG_LR as LR)

from . import overworld as field


SEEK, READ, ASSERT = 0x020d83dc, 0x020d83cc, 0x0202551c
STACK, PATHS = 0x02210000, 0x0210f210


class IndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.code = field.compile_field(Path(tmp))[0]

    def run_reader(self, route, archive, pointer, count, gmif, member, error=''):
        arm = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        arm.mem_map(0x02000000, 0x400000)
        start, end = [field.INDEX + i for i in field.READERS[route]]
        for a, b in field.READERS:
            arm.mem_write(field.INDEX+a, self.code[a:b])
        arm.mem_write(PATHS+archive*4, struct.pack('<I', pointer))
        stack = STACK + (8 if route == 2 else 0)
        arm.mem_write(STACK-8, b'P'*8 + b'X'*8 + bytes(16) + b'F'*72)
        arm.reg_write(SP, stack)
        arm.reg_write(R0, int(error != 'open'))
        arm.reg_write(R4, archive if route == 2 else pointer)
        arm.reg_write(R5, member)
        # Exercise the native fallback with a different header and name table.
        header = 20 if pointer == 0x020a0030 else 16
        fat = 12 + count*8
        data = bytearray(gmif+8)
        struct.pack_into('<H', data, 12, header)
        struct.pack_into('<IH', data, header+4, fat, count)
        struct.pack_into('<I', data, header+fat+4, gmif-header-fat)
        for i in range(count):
            struct.pack_into('<II', data, header+12+8*i, 17*i, 17*i+12)
        reads = []
        cursor = 0
        failed = False

        def io(m, pc, width, _):
            nonlocal cursor, failed
            if pc == ASSERT:
                raise ValueError('invalid member')
            if pc not in (SEEK, READ):
                return
            self.assertEqual(m.reg_read(R0), STACK+24)
            offset, length = m.reg_read(R1), m.reg_read(R2)
            if pc == SEEK:
                self.assertEqual(length, 0)
                cursor = offset
                fail = error == 'seek' and not failed
                failed |= fail
                result = int(not fail)
            else:
                if error == 'short' and not failed:
                    self.assertEqual(length, 8)
                    failed = True
                    length = 3
                reads.append((cursor, length))
                block = data[cursor:cursor+length]
                self.assertEqual(len(block), length)
                m.mem_write(offset, bytes(block))
                cursor += length
                result = length
            m.reg_write(R0, result)
            for reg in (R1, R2, R3):
                m.reg_write(reg, 0xdeadbeef)
            m.reg_write(PC, m.reg_read(LR))

        arm.hook_add(UC_HOOK_CODE, io)
        arm.emu_start(start | 1, end, count=500)
        self.assertEqual((arm.reg_read(PC), arm.reg_read(SP)), (end, stack))
        self.assertEqual(arm.reg_read(R2), gmif)
        self.assertEqual(bytes(arm.mem_read(STACK-8, 16)), b'P'*8 + b'X'*8)
        self.assertEqual(bytes(arm.mem_read(STACK+24, 72)), b'F'*72)
        self.assertEqual(struct.unpack('<II', arm.mem_read(STACK+12, 8)), (17*member+12, 17*member))
        return reads

    def test_one_pair_read_for_first_middle_and_last_members(self):
        for row in field.MAPS:
            for route in range(3):
                for i in (0, row[2]//2, row[2]-1):
                    self.assertEqual(self.run_reader(route, *row, i), [(28+i*8, 8)])

    def test_unknown_paths_use_the_actual_header_and_six_reads(self):
        for route in range(3):
            reads = self.run_reader(route, 9, 0x020a0030, 7, 152, 3)
            self.assertEqual(reads, [(12, 2), (24, 4), (28, 2), (92, 4), (56, 4), (60, 4)])

    def test_failed_or_short_fast_read_restarts_from_the_header(self):
        for error in ('open', 'seek', 'short'):
            for route in range(3):
                reads = self.run_reader(route, *field.MAPS[3], 8, error)
                self.assertEqual(reads[-6:], [(12, 2), (20, 4), (24, 2), (176, 4), (92, 4), (96, 4)])

    def test_out_of_bounds_still_enters_the_native_assertion(self):
        for route in range(3):
            with self.assertRaisesRegex(ValueError, 'invalid member'):
                self.run_reader(route, *field.MAPS[3], 18)

    def test_open_handles_read_once_or_retry_original_pair_at_same_position(self):
        for start, end in field.OPEN_PAIRS:
            for short in (False, True):
                arm = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
                arm.mem_map(0x02000000, 0x400000)
                for a, b in field.READERS + field.OPEN_PAIRS:
                    arm.mem_write(field.INDEX+a, self.code[a:b])
                handle = 0x02220000
                arm.mem_write(handle + 72, struct.pack('<I', 20))
                arm.reg_write(R4, 97)
                arm.reg_write(R5, handle)
                arm.reg_write(SP, STACK)
                offset = 20 + 12 + 97*8
                arm.mem_write(STACK-16, b'G'*40)
                pair = struct.pack('<II', 0x12124, 0x13456)
                cursor = offset
                log = []

                def io(m, pc, width, _):
                    nonlocal cursor
                    if pc not in (SEEK, READ):
                        return
                    self.assertEqual(m.reg_read(R0), handle)
                    arg, n = m.reg_read(R1), m.reg_read(R2)
                    if pc == SEEK:
                        self.assertEqual((arg, n), (offset, 0))
                        cursor, result = arg, 1
                        log.append('seek')
                    else:
                        log.append(n)
                        result = 5 if short and len(log) == 1 else n
                        pos = cursor - offset
                        m.mem_write(arg, pair[pos:pos+result])
                        cursor += result
                    m.reg_write(R0, result)
                    for reg in (R1, R2, R3):
                        m.reg_write(reg, 0xdeadbeef)
                    m.reg_write(PC, m.reg_read(LR))

                arm.hook_add(UC_HOOK_CODE, io)
                arm.emu_start((field.INDEX+start) | 1, field.INDEX+end, count=200)
                self.assertEqual(arm.reg_read(PC), field.INDEX+end)
                self.assertEqual(log, [8, 'seek', 4, 4] if short else [8])
                self.assertEqual(cursor, offset+8)
                self.assertEqual((arm.reg_read(SP), arm.reg_read(R5)), (STACK, handle))
                self.assertEqual(bytes(arm.mem_read(STACK, 8)), pair[4:]+pair[:4])
                self.assertEqual(bytes(arm.mem_read(STACK-16, 8)), b'G'*8)
                self.assertEqual(bytes(arm.mem_read(STACK+8, 16)), b'G'*16)
