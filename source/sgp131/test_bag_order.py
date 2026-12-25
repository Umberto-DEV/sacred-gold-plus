"""Class A. Differential checks for the successor's two pocket routines."""
from itertools import product
from pathlib import Path
import struct
import tempfile

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1,
                               UC_ARM_REG_R4 as R4, UC_ARM_REG_R5 as R5,
                               UC_ARM_REG_R6 as R6, UC_ARM_REG_R7 as R7,
                               UC_ARM_REG_LR as LR, UC_ARM_REG_PC as PC,
                               UC_ARM_REG_SP as SP)

from . import bag_pockets as trial
from . import bag_order as successor
from .test_bag_battle import Machine, SLOT, STACK


EMPTY = (0, 0)
COUNTS = (252, 42, 30, 102, 66, 12, 30, 60)
NATIVE = (165, 40, 24, 101, 64, 12, 30, 50)


def packed(slots):
    return b''.join(struct.pack('<HH', *s) for s in slots)


def reference(slots, sort):
    # Reproduce the order of native pair swaps. A stable sort is different
    # on duplicates, and a slot with an ID but no quantity is still swapped.
    result = list(slots)
    for i in range(len(result)-1):
        for j in range(i+1, len(result)):
            a, b = result[i], result[j]
            if not a[1] or (sort and b[1] and a[0] > b[0]):
                result[i], result[j] = b, a
    return result


class OrderTests(Machine):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.code, cls.entries = successor.compile_pockets(Path(work))

    def setUp(self):
        super().setUp()
        self.m.mem_write(trial.START, self.code)
        self.calls = []
        self.writes = []
        for address in (trial.COMPACT, trial.SORT):
            self.m.hook_add(UC_HOOK_CODE, self.native, begin=address, end=address)
        self.m.hook_add(UC_HOOK_MEM_READ, self.read, begin=SLOT-4, end=SLOT+2384)
        self.m.hook_add(UC_HOOK_MEM_WRITE, self.store, begin=SLOT-4, end=SLOT+2384)

    def read(self, cpu, access, address, size, value, user):
        self.assertTrue(self.start <= address < address+size <= self.start+4*self.count)

    def store(self, cpu, access, address, size, value, user):
        self.writes.append((address, size))

    def native(self, cpu, pc, width, user):
        start, n = cpu.reg_read(R0), cpu.reg_read(R1)
        self.assertEqual((start, cpu.reg_read(SP)), (self.start, STACK))
        self.assertFalse(self.writes, 'fallback after a partial change')
        self.assertTrue(1 <= n <= self.count)
        self.calls.append((pc, n))
        slots = struct.iter_unpack('<HH', cpu.mem_read(start, n*4))
        cpu.mem_write(start, packed(reference(slots, pc == trial.SORT)))
        cpu.reg_write(PC, cpu.reg_read(LR))

    def exercise(self, name, slots, offset=0):
        self.calls.clear()
        self.writes.clear()
        self.start, self.count = SLOT+offset, len(slots)
        saved = {R4: 0x44, R5: 0x55, R6: 0x66, R7: 0x77}
        for reg, value in saved.items():
            self.m.reg_write(reg, value)
        self.m.mem_write(self.start-4, b'LEFT'+packed(slots)+b'RITE')
        self.call(self.entries[name], self.start, self.count)
        self.assertEqual({reg: self.m.reg_read(reg) for reg in saved}, saved)
        expected = reference(slots, name == 'sort')
        self.assertEqual(self.m.mem_read(self.start-4, 8+4*len(slots)),
                         b'LEFT'+packed(expected)+b'RITE')
        for address, size in self.writes:
            self.assertTrue(self.start <= address < address+size <= self.start+4*len(slots))
        return self.calls

    def test_quantity_after_empty_slot_is_not_an_empty_tail(self):
        for n in (66, 102):
            for bad in ((0, 2), (17, 0), (0xffff, 0xffff)):
                for index in (2, n-1):
                    slots = [(174, 3)]+[EMPTY]*(n-1)
                    slots[index] = bad
                    with self.subTest(n=n, bad=bad, index=index):
                        self.assertEqual(self.exercise('sort', slots), [(trial.SORT, n)])

    def test_single_insertion_moves_only_the_affected_suffix(self):
        for n, limit in ((66, 999), (102, 99)):
            for used in (2, n//2, n-1, n):
                for pos in sorted({0, (used-1)//2, used-2}):
                    slots = [(2*i+2, i+1) for i in range(used-1)]
                    slots += [(2*pos+1, limit)]+[EMPTY]*(n-used)
                    with self.subTest(n=n, used=used, pos=pos):
                        self.assertFalse(self.exercise('sort', slots))
                        self.assertCountEqual(self.writes, [(SLOT+4*i, 4) for i in range(pos, used)])

    def test_no_writes_for_ordered_slots_and_duplicate_ids(self):
        for n in (66, 102):
            for used in (0, 1, n//2, n):
                slots = [(1+i//2, i+1) for i in range(used)]+[EMPTY]*(n-used)
                self.assertFalse(self.exercise('sort', slots))
                self.assertFalse(self.writes)

    def test_native_duplicate_order_and_multiple_inversions(self):
        for n in (66, 102):
            for seq in ([(8, 1), (8, 2), (4, 3)], [(8, 1), (2, 1), (1, 1), (9, 1)]):
                slots = seq + [EMPTY]*(n-len(seq))
                self.assertEqual(self.exercise('sort', slots), [(trial.SORT, len(seq))])
            for seq in product(((1, 1), (1, 2), (3, 1), (2, 1)), repeat=4):
                self.exercise('sort', list(seq)+[EMPTY]*(n-4))

    def test_compaction_across_all_expanded_boundaries(self):
        for n, old in zip(COUNTS, NATIVE):
            full = [(i+1, 1) for i in range(n)]
            for gap in (0, old-1, n-1):
                slots = full.copy()
                slots[gap] = EMPTY
                self.assertFalse(self.exercise('compact', slots))
            for slots in (full, [EMPTY]*n):
                self.assertFalse(self.exercise('compact', slots))
                self.assertFalse(self.writes)
            for bad in ((0, 999), (536, 0)):
                self.assertEqual(self.exercise('compact', [EMPTY]+full[1:-1]+[bad]),
                                 [(trial.COMPACT, n)])
        for seq in product((EMPTY, (1, 1), (1, 2), (0, 1), (1, 0)), repeat=4):
            self.exercise('compact', seq)

    def test_first_spent_id_survives_at_the_end_even_with_later_holes(self):
        for gap in (0, 164, 165, 250, 251):
            for sparse in (False, True):
                slots = [(i+1, 1) for i in range(252)]
                slots[gap] = (536, 0)
                if sparse:
                    for i in range(gap+1, 252, 2):
                        slots[i] = EMPTY
                with self.subTest(gap=gap, sparse=sparse):
                    self.assertFalse(self.exercise('compact', slots))
                    if gap == 251:
                        self.assertFalse(self.writes)
        for previous in (EMPTY, (42, 0)):
            self.assertEqual(self.exercise('compact', [previous, (1, 2), (36, 0)]),
                             [(trial.COMPACT, 3)])

    def test_lengths_and_alignment(self):
        for key, address, n, invalid in [('sort', trial.SORT, 66, 67),
                                         ('compact', trial.COMPACT, 252, 253)]:
            for slots in ([], [(1, 1)]):
                self.assertFalse(self.exercise(key, slots))
                self.assertFalse(self.writes)
            self.assertEqual(self.exercise(key, [EMPTY]*invalid), [(address, invalid)])
            self.assertEqual(self.exercise(key, [EMPTY]*n, 2), [(address, n)])

    def test_refuse_payload_and_entry_drift_before_site_inspection(self):
        for check in (successor.edits, successor.verify):
            for bad in ((self.code[:-1], self.entries),
                        (bytes(len(self.code)), self.entries),
                        (self.code, dict(self.entries, sort=self.entries['compact'])),
                        (self.code, {})):
                with self.assertRaisesRegex(ValueError, 'order code'):
                    check(None, bad)
