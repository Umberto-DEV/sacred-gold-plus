"""Exercise the published ANIM2 code and copy barrier on synthetic RAM.

The setter here is a small Thumb double. The experiment also checks each
cartridge's actual setter before accepting an edit or a readback.
"""
from hashlib import sha256
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn import arm_const as arm

from sgp12.rom import bl_thumb
from sgp131 import battle_motion as motion


BUILD = Path(__file__).resolve().parents[1] / 'sgp12/build'
BASE, SETTER = 0x023DB500, 0x020087A4
STATE, SLOT = 0x023DBBA0, 0x023DBBE0
IDLE, STOP, BEGIN_COPY, END_COPY = 0x023DBC9A, 0x023DB6C0, 0x023DBC60, 0x023DBC86
CAPTURE, STOP_TASK, SCHEDULE = 0x023DB65C, 0x02262014, 0x0200E320
BS, OD, PIC, ANIM = 0x02310000, 0x02314000, 0x02315000, 0x02316000
STACK, END = 0x02318000, 0x023DBFFC


def setter():
    # Independent cmp/beq dispatcher plus a table describing the same stores.
    # Branches and leaf addresses differ from those in the game.
    code = bytearray(0x02008A50 - SETTER)
    struct.pack_into('<H', code, 0, 0xE03E)  # b +0x80
    for i, (attr, store) in enumerate(((4, (0x85C2,)), (12, (0x8682,)), (13, (0x86C2,)),
                                      (22, (0x3076, 0x8002)), (38, (0x305B, 0x7002)))):
        at, target = 0x80 + 4*i, 0x100 + 8*i
        struct.pack_into('<h', code, 0x12 + 2*attr, target - 0x14)
        struct.pack_into('<2H', code, at, 0x2900 + attr, 0xD000 + (target - at - 6)//2)
        struct.pack_into('<' + 'H'*(1 + len(store)), code, target, *store, 0x4770)
    struct.pack_into('<H', code, 0x94, 0x4770)
    return bytes(code)


class Fixture:
    def __init__(self):
        self.native = setter()
        self.block = bytearray(2048)
        for at, name in ((0, 'blob'), (0x600, 'canarino'), (0x620, 'tab_u'),
                         (0x640, 'par'), (0x660, 'siti')):
            part = (BUILD / 'anim2' / (name + '.bin')).read_bytes()
            self.block[at:at + len(part)] = part
        self.block[0x6A1] = 0x5A
        self.block[0x760:] = (BUILD / 'manutenzione/copie.bin').read_bytes()
        self.ov12 = bytearray(0x02262040 - 0x022378C0)
        for site, dest in ((0x0223EBD8, 0x023DB65C), (0x0225DC8A, 0x023DB5B8),
                           (0x02262016, 0x023DB70C), (0x02262036, SETTER)):
            struct.pack_into('4s', self.ov12, site - 0x022378C0, bl_thumb(site, dest))
        struct.pack_into('<I', self.ov12, 0x0226200C - 0x022378C0, IDLE | 1)
        struct.pack_into('<H', self.ov12, STOP_TASK - 0x022378C0, 0xB510)

    def overlay(self, index):
        if index != 12:
            raise ValueError('unexpected overlay')
        return bytes(self.ov12)

    def arm(self, address, size):
        if address == SETTER:
            return self.native[:size]
        i = self.offset(address, size)
        return bytes(self.block[i:i + size])

    def offset(self, address, size):
        if not BASE <= address <= address + size <= BASE + len(self.block):
            raise ValueError('outside ANIM2')
        return address - BASE

    def install(self):
        (_, at, part), = motion.edits(self)
        self.block[at:at + len(part)] = part


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.allow_double(Fixture())

    def allow_double(self, image):
        digest = sha256(image.arm(SETTER, 0x02008A50 - SETTER)).hexdigest()
        pin = patch.object(motion, 'POKEPIC_SET_ATTR_SHA256', digest)
        pin.start()
        self.addCleanup(pin.stop)

    def test_only_the_bridge_changes_and_the_reader_rejects_drift(self):
        image = Fixture()
        old = bytes(image.block)
        image.install()
        self.assertEqual(image.block, old[:0x5F0] + bytes.fromhex('014b1847') + old[0x5F4:])
        motion.verify(image)
        with self.assertRaises(ValueError):
            motion.edits(image)
        image.native = b'\x01' + image.native[1:]
        with self.assertRaises(ValueError):
            motion.verify(image)
        image.native = setter()
        for at in (0x474, 0x5F0, 0x5F8, 0x600, 0x640, 0x66C, 0x6C0, 0x760, 0x7FF):
            with self.subTest(offset=at), self.assertRaises(ValueError):
                image.block[at] ^= 1
                motion.verify(image)
            image.block[at] ^= 1
        image.ov12[0x02262016 - 0x022378C0] ^= 1
        with self.assertRaises(ValueError):
            motion.verify(image)

    def test_rejects_lr_consumers_bad_writes_and_broken_return(self):
        for offset, word in ((0x100, 0x4673), (0x108, 0x7002), (0x110, 0x3701),
                             (0x11C, 0xE7FE), (0x122, 0x8002), (0x1A, 0xFFFA)):
            image = Fixture()
            image.native = bytearray(image.native)
            struct.pack_into('<H', image.native, offset, word)
            self.allow_double(image)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                motion.edits(image)

    def test_menu_move_reuse_copy_and_off_have_identical_effects(self):
        original = Fixture()
        candidate = Fixture()
        candidate.install()
        self.assertEqual(self.exercise(original), self.exercise(candidate))

    def exercise(self, image):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.ctl_set_cpu_model(arm.UC_CPU_ARM_946)
        for base, size in ((0x02008000, 0x1000), (0x0200E000, 0x1000), (0x0201A000, 0x1000),
                           (0x02262000, 0x1000), (BS, 0x8000),
                           (0x023D8000, 0x1000), (0x023DB000, 0x1000)):
            cpu.mem_map(base, size)
        write = cpu.mem_write
        write(BASE, bytes(image.block))
        write(SETTER, image.native)
        write(0x023D8703, b'\x02\x5a')
        write(0x023D8716, b'\x01')
        calls = []
        framed = image.block[0x5F0] == 0x80
        path = []

        def bridge(uc, pc, size, data):
            path.append((pc - 0x023DBAF0, uc.reg_read(arm.UC_ARM_REG_SP),
                         uc.reg_read(arm.UC_ARM_REG_LR)))

        cpu.hook_add(UC_HOOK_CODE, bridge, begin=0x023DBAF0, end=0x023DBAF6)

        def watch(uc, pc, size, data):
            if pc == SETTER:
                _, sp, lr = path[-3 if framed else -2]
                self.assertEqual(uc.reg_read(arm.UC_ARM_REG_SP), sp - (8 if framed else 0))
                self.assertEqual(uc.reg_read(arm.UC_ARM_REG_LR), 0x023DBAF7 if framed else lr)
            calls.append((pc, uc.reg_read(arm.UC_ARM_REG_R0), uc.reg_read(arm.UC_ARM_REG_R1),
                          uc.reg_read(arm.UC_ARM_REG_R2)))

        # Preserve the real stop trampoline and caller LR. Stub only the native
        # teardown after the Plus slot has been released.
        write(STOP_TASK, b'\x10\xb5' + bl_thumb(STOP_TASK + 2, 0x023DB70C) + b'\x10\xbd')
        for site in (SETTER, STOP_TASK, SCHEDULE, 0x0226203C, 0x0201AA8C, 0x0201AB0C):
            if site not in (SETTER, STOP_TASK):
                write(site, b'\x70\x47')
            cpu.hook_add(UC_HOOK_CODE, watch, begin=site, end=site)

        def call(pc, r0=0, r1=OD, r2=0):
            path.clear()
            first = len(calls)
            saved = range(arm.UC_ARM_REG_R4, arm.UC_ARM_REG_R11 + 1)
            for reg in saved:
                cpu.reg_write(reg, 0x47000000 + reg)
            cpu.reg_write(arm.UC_ARM_REG_SP, STACK)
            cpu.reg_write(arm.UC_ARM_REG_LR, END | 1)
            cpu.reg_write(arm.UC_ARM_REG_R0, r0)
            cpu.reg_write(arm.UC_ARM_REG_R1, r1)
            cpu.reg_write(arm.UC_ARM_REG_R2, r2)
            cpu.emu_start(pc | 1, END, count=5000)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_PC), END)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_SP), STACK)
            self.assertTrue(all(cpu.reg_read(reg) == 0x47000000 + reg for reg in saved))
            count = sum(r[0] == SETTER for r in calls[first:])
            self.assertEqual([frame[0] for frame in path], ([0, 2, 4, 6] if framed else [0, 2])*count)
            return cpu.reg_read(arm.UC_ARM_REG_R0)

        def read(at, n=4):
            return int.from_bytes(cpu.mem_read(at, n), 'little')

        def word(at, value):
            write(at, struct.pack('<I', value))

        word(STATE + 0x28, BS)
        word(BS + 0x44, 4)
        word(BS + 0x8C, ANIM)
        word(BS + 0x2448, 0x2468ACE0)
        for i in range(4):
            od, pic = OD + i * 0x200, PIC + i * 0x100
            word(BS + 0x34 + 4*i, od)
            word(od + 0x20, pic)
            word(pic, 1)
            word(pic + 0x34, 0x01000100)
            call(IDLE, 0, od)
        self.assertEqual([(pc, pic, attr) for pc, pic, attr, _ in calls],
                         [(SETTER, PIC + 0x100*i, attr) for i in range(4)
                          for attr in (4, 22, 38, 12, 13)])
        for site in (0x0225933D, 0x0225959B, 0x0225DFC3, 0x0225E00F,
                     0x0225E3A3, 0x0225E675, 0x0225FC0F):
            self.assertEqual(call(STOP, OD, site), 1)
            self.assertEqual(read(SLOT), OD)
        for _ in range(47):
            call(IDLE)
        self.assertEqual(read(SLOT + 0x16, 1), 0)  # 48-tick cycle
        # A partner still entering must not suppress the other three battlers.
        manager, entries = ANIM + 0x100, ANIM + 0x200
        word(BS + 0x1C8, manager)
        word(manager, entries)
        write(manager + 9, b'\x04')
        for i in range(4):
            word(entries + 0x1D0*i + 0x20, int(i != 1))
            call(IDLE, 0, OD + 0x200*i)
        self.assertEqual([read(SLOT + 32*i + 0x15, 1) for i in range(4)], [0, 1, 0, 0])
        word(entries + 0x1D0 + 0x20, 1)
        call(IDLE, 0, OD + 0x200)
        self.assertEqual(read(SLOT + 32 + 0x17, 1), 1)
        write(SLOT + 0x10, b'\x04')
        call(IDLE)
        self.assertEqual(read(PIC + 0x5B, 1), 1)
        word(ANIM + 0x10, 1)
        call(IDLE)
        self.assertEqual(read(PIC + 0x5B, 1), 0)
        suspended = len(calls)
        call(IDLE)
        word(ANIM + 0x10, 0)
        for flag in (1, 2, 0x800):
            word(PIC + 0x54, flag)
            call(IDLE)
        word(PIC + 0x54, 0)
        self.assertEqual(len(calls), suspended)
        call(IDLE)
        self.assertEqual(read(PIC + 0x5B, 1), 0)
        self.assertEqual(read(SLOT + 0x17, 1), 1)
        word(PIC + 0x34, 0x0100012C)
        write(PIC + 0x58, b'\x01')
        write(PIC + 0x5B, b'\x07')
        call(IDLE)
        self.assertEqual(read(PIC + 0x34), 0x0100012C)
        self.assertEqual(read(PIC + 0x5B, 1), 7)
        for _ in range(2):
            call(BEGIN_COPY, 5, 0x58)
        self.assertEqual([read(SLOT + 32*i) for i in range(4)], [0]*4)
        call(END_COPY)
        call(IDLE)
        self.assertEqual(read(SLOT), 0)
        call(END_COPY)
        self.assertEqual(read(STATE + 0x20), 0)
        write(PIC + 0x58, b'\0')
        word(PIC + 0x34, 0x01000100)
        for current in (0, PIC):
            word(OD + 0x20, PIC)
            word(PIC, 1)
            call(IDLE)
            word(OD + 0x20, current)
            word(PIC, 0)
            before = len(calls)
            call(IDLE)
            self.assertEqual((len(calls), read(SLOT)), (before, 0))
        word(PIC, 1)
        for site in (0x02258E9D, 0x0225E0B7, 0xFFFFFFFF):
            call(IDLE)
            self.assertEqual(read(SLOT + 0x16, 1), 3)
            self.assertEqual(call(STOP, OD, site), 0)
            self.assertEqual(read(SLOT), 0)
        # Ball use stops only live tasks, before the capture task is created.
        # A failed catch returns through the ordinary idle path with a fresh slot.
        work = ANIM + 0x40
        word(work, BS)
        for od in (OD, OD + 0x200):
            word(od + 0x198, 1)
            call(IDLE, 0, od)
        start = len(calls)
        call(CAPTURE, 0x123, work, 9)
        self.assertEqual([r[1] for r in calls[start:] if r[0] == STOP_TASK], [OD, OD + 0x200])
        self.assertEqual(calls[-1], (SCHEDULE, 0x123, work, 9))
        self.assertEqual((read(SLOT), read(SLOT + 32)), (0, 0))
        call(IDLE)
        self.assertEqual(read(SLOT + 0x16, 1), 3)
        write(0x023D8716, b'\0')
        call(IDLE, 0x321)
        self.assertEqual(calls[-1][:3], (0x0226203C, 0x321, OD))
        self.assertEqual(read(SLOT), 0)
        start = len(calls)
        call(CAPTURE, 0x123, work, 9)
        self.assertEqual(calls[start:], [(SCHEDULE, 0x123, work, 9)])
        self.assertEqual(read(BS + 0x2448), 0x2468ACE0)
        return calls, cpu.mem_read(STATE, 0xC0), cpu.mem_read(PIC, 0x400)
