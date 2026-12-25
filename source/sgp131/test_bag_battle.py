"""Class A. Execute the proposed Thumb shim and the shipped cache, without a ROM."""
from itertools import product
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1,
                               UC_ARM_REG_R2 as R2, UC_ARM_REG_R3 as R3,
                               UC_ARM_REG_R4 as R4, UC_ARM_REG_R5 as R5,
                               UC_ARM_REG_R6 as R6, UC_ARM_REG_R7 as R7,
                               UC_ARM_REG_LR as LR, UC_ARM_REG_PC as PC,
                               UC_ARM_REG_SP as SP)

from sgp12.rom import sha
from . import bag_battle as bag
from . import bag_pockets as pockets


SOURCE = Path(__file__).resolve().parents[1]
APP, ARGS, SLOT = 0x02300000, 0x02302000, 0x02303000
SYSTEM, CONTEXT, CACHE = 0x02304000, 0x02305000, 0x02308000
STACK, STOP = 0x023B0000, 0x023AF000
MAP, CACHED, NATIVE = 0x02077C18, 0x02257E74, 0x02077D88


class Machine(unittest.TestCase):
    def setUp(self):
        m = self.m = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        m.mem_map(0x02000000, 0x400000)

    def put(self, address, *values):
        self.m.mem_write(address, struct.pack(f'<{len(values)}I', *values))

    def call(self, address, *args, stack_arg=None):
        m = self.m
        for reg, value in zip((R0, R1, R2, R3), args):
            m.reg_write(reg, value)
        m.reg_write(SP, STACK)
        m.reg_write(LR, STOP | 1)
        frame = b'Z'*16 if stack_arg is None else struct.pack('<I',stack_arg)+b'Z'*12
        m.mem_write(STACK, frame)
        m.emu_start(address | 1, STOP, count=3000000)
        self.assertEqual((m.reg_read(PC), m.reg_read(SP)), (STOP, STACK))
        self.assertEqual(m.mem_read(STACK, 16), frame)
        return m.reg_read(R0)


class PocketTests(Machine):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.code, cls.entries = pockets.compile_pockets(Path(work))

    def setUp(self):
        super().setUp()
        self.m.mem_write(pockets.START,self.code)
        self.calls = []
        for pc in (pockets.COMPACT,pockets.SORT):
            self.m.hook_add(UC_HOOK_CODE,self.native,begin=pc,end=pc)

    def native(self,cpu,pc,width,user):
        self.assertEqual((cpu.reg_read(R0),cpu.reg_read(SP)),(SLOT,STACK))
        self.calls.append((pc,cpu.reg_read(R1)))
        cpu.reg_write(PC,cpu.reg_read(LR))

    def run_pocket(self,key,slots,expected,calls=()):
        self.calls.clear()
        def guarded(items):
            return b'LEFT'+b''.join(struct.pack('<HH',*s) for s in items)+b'RITE'
        self.m.mem_write(SLOT-4,guarded(slots))
        self.call(self.entries[key],SLOT,len(slots))
        self.assertEqual(self.calls,list(calls))
        self.assertEqual(self.m.mem_read(SLOT-4,8+4*len(slots)),guarded(expected))

    def test_linear_compaction_preserves_order_duplicates_and_every_capacity(self):
        blank = (0,0)
        for short in product((blank,(17,2),(17,1),(4,1)),repeat=4):
            items = [s for s in short if s!=blank]
            self.run_pocket('compact',short,items+[blank]*(4-len(items)))
        for size in (12,30,42,60,66,102,252):
            full = [(i+1,1) for i in range(size)]
            self.run_pocket('compact',full,full)
            for gap in (0,size//2,size-1):
                seq = full.copy()
                seq[gap] = blank
                self.run_pocket('compact',seq,full[:gap]+full[gap+1:]+[blank])
            self.run_pocket('compact',[blank]*size,[blank]*size)

    def test_sort_skips_only_proven_empty_tail_and_ordered_prefix(self):
        for size in (66,102):
            tail = [(0,0)]*(size-3)
            ordered = [(17,2),(17,1),(35,1)]+tail
            self.run_pocket('sort',ordered,ordered)
            inverted = [(35,1),(17,2),(17,1)]+tail
            self.run_pocket('sort',inverted,inverted,[(pockets.SORT,3)])
            for bad in ((17,0),(0,2),(0,0)):
                gap = [(1,1),bad,(35,1)]+tail
                self.run_pocket('sort',gap,gap,[(pockets.SORT,size)])
                if bad!=(0,0):
                    self.run_pocket('compact',gap,gap,[(pockets.COMPACT,size)])


class NewStackTests(Machine):
    def test_only_valid_requests_can_reach_native_pocket_scan(self):
        cpu = self.m
        cpu.mem_write(bag.ADD_GUARD, bag.ADD_CODE)
        cpu.mem_write(bag.POCKET, b'\x70\x47')  # return the original slots pointer
        saved = {R4:4, R5:5, R6:6, R7:7}
        for reg,value in saved.items():
            cpu.reg_write(reg,value)
        for limit in (99,999):
            for item in (0,1,328,536,537,65535):
                for quantity in (0,1,limit-1,limit,limit+1,65535):
                    with self.subTest(limit=limit,item=item,quantity=quantity):
                        valid = 1 <= item <= 536 and 1 <= quantity <= limit
                        args = (SLOT,252,item,quantity)
                        self.assertEqual(self.call(bag.ADD_GUARD,*args,stack_arg=limit),
                                         SLOT if valid else 0)
                        self.assertEqual({reg:cpu.reg_read(reg) for reg in saved},saved)
                        self.assertEqual(tuple(cpu.reg_read(reg) for reg in (R1,R2,R3)),args[1:])


class GuardTests(Machine):
    def setUp(self):
        super().setUp()
        shipped = (SOURCE / 'sgp12/build/borsa_lotta/blob.bin').read_bytes()
        self.assertEqual(sha(shipped), bag.ORIGINAL)
        self.assertEqual(shipped[152:], bag.OLD)
        self.m.mem_write(0x023DBD00, shipped)
        self.assertEqual(len(bag._guard()), 88)
        self.m.mem_write(0x023DBD98, bag._guard())
        self.m.mem_write(0x023DBDF0, bag.CANARY)
        self.put(APP, ARGS)
        self.put(ARGS, SYSTEM)
        self.put(SYSTEM + 0x30, CONTEXT)
        self.put(CONTEXT + 0x2120, CACHE)
        self.m.mem_write(0x023D8703, b'\x02\x5a')
        self.m.mem_write(0x023D8716, b'\x01')
        self.mask, self.calls = 0, []
        for service in (MAP, CACHED, NATIVE):
            self.m.hook_add(UC_HOOK_CODE, self.service, begin=service, end=service)

    def service(self, m, address, size, user):
        args = tuple(m.reg_read(r) for r in (R0, R1, R2))
        self.calls.append((address, args))
        self.assertEqual(m.reg_read(SP) % 8, 0)
        m.reg_write(R0, min(args[0], 513) if address == MAP else self.mask)
        m.reg_write(PC, m.reg_read(LR))

    def hook(self, mask, counts, item=17, quantity=1):
        m = self.m
        self.mask = mask
        self.calls.clear()
        slot = struct.pack('<HH', item, quantity)
        m.mem_write(SLOT, slot)
        m.mem_write(APP + 0x114F, bytes(counts))
        before = m.mem_read(APP, 0x1160)
        saved = {R4: APP, R5: SLOT, R6: 0x5656, R7: 0x6767}
        for reg, value in saved.items():
            m.reg_write(reg, value)
        result = self.call(0x023DBD98, item, 13, 0x44, 0x33333333)
        self.assertEqual(m.reg_read(R3), 0x33333333)
        self.assertEqual({reg: m.reg_read(reg) for reg in saved}, saved)
        self.assertEqual(m.mem_read(APP, 0x1160), before)
        self.assertEqual(m.mem_read(SLOT, 4), slot)
        self.assertEqual(m.mem_read(0x023DBDF0, 16), bag.CANARY)
        return result

    def test_all_masks_at_each_row_boundary_in_native_append_order(self):
        for counts in product((34, 35, 36), repeat=4):
            for mask in range(32):
                sizes = list(counts)
                accepted = 0
                for bit, row in enumerate((2, 3, 0, 1, 0)):
                    if mask & (1 << bit) and sizes[row] < 36:
                        accepted |= 1 << bit
                        sizes[row] += 1
                self.assertEqual(self.hook(mask, counts), accepted, (mask, counts))
        self.assertEqual(self.hook(31, (37, 255, 0, 1)), 3)

    def test_off_missing_cache_and_last_index_keep_native_getter_and_filter(self):
        counts = (35, 36, 36, 0)
        self.assertEqual(self.hook(31, counts, quantity=999), 6)
        self.assertEqual([a for a, _ in self.calls], [MAP, MAP, CACHED])
        self.assertEqual(self.calls[-1][1], (CONTEXT, 17, 13))
        self.assertEqual(self.hook(31, counts, item=536), 6)
        self.assertEqual(self.calls[-1], (NATIVE, (536, 13, 0x44)))
        self.put(CONTEXT + 0x2120, 0)
        self.assertEqual(self.hook(31, counts), 6)
        self.assertEqual(self.calls, [(NATIVE, (17, 13, 0x44))])
        self.put(CONTEXT + 0x2120, CACHE)
        self.m.mem_write(0x023D8716, b'\0')
        self.assertEqual(self.hook(31, counts, item=1), 6)
        self.assertEqual(self.calls, [(NATIVE, (1, 13, 0x44))])

    def test_invalid_cells_never_reach_either_getter(self):
        for enabled in (0, 1):
            self.m.mem_write(0x023D8716, bytes([enabled]))
            for item, qty in ((0, 1), (537, 1), (65535, 1), (1, 0), (1, 1000), (1, 65535)):
                self.assertEqual(self.hook(31, (0, 0, 0, 0), item, qty), 0, (item, qty))
                self.assertFalse(self.calls)

    def test_refuse_drift_in_cache_hook_padding_or_canary(self):
        prefix = bytes(self.m.mem_read(0x023DBD00, 152))
        for check, suffix in ((bag.edits, bag.OLD.ljust(88, b'\0')), (bag.verify, bag._guard())):
            for index in (0, 151, 152, 161, 162, 239, 240, 255):
                block = bytearray(prefix + suffix + bag.CANARY)
                block[index] ^= 1
                image = SimpleNamespace(arm=lambda address, size: bytes(block))
                with self.assertRaisesRegex(ValueError, 'cache|hook'):
                    check(image)
