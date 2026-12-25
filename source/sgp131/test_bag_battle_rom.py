"""Class B. Exercise the exact candidate's ARM9, overlays 8/12 and item data.

SGP_TRIAL_ROM_DIR selects the EN/IT reference pair for isolated guard tests.
SGP_SUCCESSOR_ROM_DIR selects all five integrated images. The inventory, touch
input, OS services, flash and final native commit are simulated.
"""
import os
import struct
import unittest

from ndspy import fnt
from ndspy.narc import NARC
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1,
                               UC_ARM_REG_R2 as R2, UC_ARM_REG_LR as LR,
                               UC_ARM_REG_PC as PC)

from sgp12.rom import bl_decode, crc16, sha
from . import bag_battle, menu_trial, release_134, ui_verify, update
from .test_bag_battle import APP, ARGS, CACHE, CONTEXT, Machine, SOURCE, SYSTEM


INPUTS = os.environ.get('SGP_TRIAL_ROM_DIR')
CURRENT = os.environ.get('SGP_SUCCESSOR_ROM_DIR')
SAVE, MANAGER = 0x02120000, 0x02150000
PRIVATE, CURSOR, MEMBER = 0x02320000, 0x02321000, 0x02322000
READ, WRITE, COMMIT = 0x0202877C, 0x02028758, 0x023D17AC
GET, COPY, SLOT, TAKE = 0x0207879C, 0x020781B4, 0x02078724, 0x02078434
OPEN, PICK, LAST, USE = 0x02223BF4, 0x02223CD4, 0x02223B78, 0x02223390
SLOTS = (252, 42, 30, 102, 66, 12, 30, 60)
BAG_BYTES = 0x94C


class BattleInventory(Machine):
    def isolated_patch(self, language):
        targets = menu_trial.references()
        image = ui_verify.Image((SOURCE.parent / INPUTS / (language + '.nds')).read_bytes())
        self.assertEqual(sha(image.raw), targets[language]['sha256'])
        edits = menu_trial.ordered(image.raw,bag_battle.edits(image))
        self.assertEqual(len(edits),4)
        patched = menu_trial.apply(image.raw,edits)
        menu_trial.readback(image.raw,patched,edits)
        return ui_verify.Image(patched)

    def install(self, image):
        bag_battle.verify(image)
        with self.assertRaisesRegex(ValueError, 'hook'):
            bag_battle.edits(image)
        for base, at, n in image.mapped:
            if 0x02000000 <= base < 0x02400000:
                self.m.mem_write(base, image.chunk(at, n))
        for overlay in (8, 12):
            self.m.mem_write(image.records[overlay][1], image.overlay(overlay))
        names = fnt.load(image.chunk(image.fnt, image.fnt_bytes))
        self.items = NARC(image.file(names.idOf('a/0/1/7'))).files
        self.m.mem_write(CACHE, b''.join(bytes(data).ljust(36, b'\0') for data in self.items[:513]))
        self.flash = bytearray(b'\xff' * 0x80000)
        self.commits = self.item_reads = 0
        free, sound = (bl_decode(pc, self.m.mem_read(pc, 4))
                       for pc in (0x02077DA2, 0x02222B60))
        self.assertNotIn(None, (free, sound))
        for target in (READ, WRITE, COMMIT, 0x020272C8, 0x0201AA8C, 0x0201FF98,
                       0x02007524, 0x02007544, 0x02223368, 0x0222417C, free, sound):
            self.m.hook_add(UC_HOOK_CODE, self.service, begin=target, end=target)
        self.put(SAVE + 4, 1, 0)
        self.put(SAVE + 0x23010, 7)
        self.put(SAVE + 0x232B8, 0, 0x10000)
        self.put(SYSTEM + 0x30, CONTEXT)
        self.put(SYSTEM + 0x58, PRIVATE, CURSOR)
        self.put(CONTEXT + 0x2120, CACHE)
        self.put(ARGS, SYSTEM, 0, PRIVATE, 0x44)
        self.m.mem_write(0x023D8703, b'\x02\x5a')

    def service(self, m, address, size, user):
        a, b, n = (m.reg_read(reg) for reg in (R0, R1, R2))
        result = 0
        if address == READ:
            m.mem_write(b, bytes(self.flash[a:a+n]))
            result = 1
        elif address == WRITE:
            self.assertIn((a, n), ((0x70000, 452), (0x70200, 452)))
            self.flash[a:a+n] = m.mem_read(b, n)
            result = 1
        elif address == COMMIT:
            self.commits += 1
            result = 2
        elif address == 0x020272C8:
            self.assertEqual((a, b), (SAVE, 3))
            result = SAVE + 0x654
        elif address == 0x0201AA8C:
            self.assertEqual(b, BAG_BYTES)
            result = PRIVATE
        elif address == 0x0201FF98:
            result = crc16(bytes(m.mem_read(a, b)))
        elif address in (0x02007524, 0x02007544):
            self.assertEqual(a, 17)
            self.item_reads += 1
            m.mem_write(MEMBER, bytes(self.items[b]))
            result = MEMBER
        elif address == 0x02223368:
            result = 1  # second touch rectangle, Cancel
        m.reg_write(R0, result)
        m.reg_write(PC, m.reg_read(LR))

    def stack_limits(self):
        # Enter the unmodified pocket scan directly to reproduce the first-stack
        # asymmetry. Then use both installed public APIs with the same item.
        empty = bytes(BAG_BYTES)
        space, add = 0x02078384,0x02078398
        for item,limit,start in ((17,999,252),(328,99,324)):
            self.m.mem_write(PRIVATE,empty)
            self.assertEqual(self.call(bag_battle.POCKET,PRIVATE,1,item,limit+1,
                                       stack_arg=limit),PRIVATE)
            for bad_id,qty in ((0,1),(537,1),(65535,1),(item,0),(item,limit+1),(item,65535)):
                for entry in (space,add):
                    self.assertEqual(self.call(entry,PRIVATE,bad_id,qty,0x44),0)
                    self.assertEqual(self.m.mem_read(PRIVATE,BAG_BYTES),empty)
            for qty in (limit-1,1):
                self.assertEqual(self.call(space,PRIVATE,item,qty,0x44),1)
                self.assertEqual(self.call(add,PRIVATE,item,qty,0x44),1)
            whole = bytearray(empty)
            struct.pack_into('<HH',whole,4*start,item,limit)
            for entry in (space,add):
                self.assertEqual(self.call(entry,PRIVATE,item,1,0x44),0)
                self.assertEqual(self.m.mem_read(PRIVATE,BAG_BYTES),whole)
        self.m.mem_write(PRIVATE,empty)

    def inventory(self):
        active = self.call(GET, SAVE)
        self.assertEqual(self.m.mem_read(active, BAG_BYTES), bytes(BAG_BYTES))
        self.assertEqual(self.call(0x02078188, 0x44), PRIVATE)
        # All 108 extra slots live. Deliberate repeated IDs force more
        # battle entries than a normal, unique-item inventory can contain.
        pockets = [[(0, 0)] * n for n in SLOTS]
        pockets[0][165:] = [(94, i) for i in range(1, 87)] + [(94, 999)]
        pockets[1] = [(18, 3)] + [(26, i) for i in range(1, 36)] + [(45, 1)] * 5 + [(17, 2)]
        pockets[2][24:] = [(4, i) for i in range(1, 7)]
        pockets[3][-1] = (328, 99)
        pockets[4][-2:] = [(174, 2), (155, 1)]
        pockets[6][-1] = (57, 1)
        pockets[7][50:] = [(442, 1), (450, 1)] * 5
        contents = [v for pocket in pockets for v in pocket] + [(450, 442)]
        data = b''.join(struct.pack('<HH', *v) for v in contents)
        self.assertEqual(len(data), BAG_BYTES)
        self.m.mem_write(active, data)
        self.call(COPY, active, PRIVATE)
        for p, count in enumerate(SLOTS):
            self.assertEqual(self.call(SLOT, PRIVATE, p, count-1),
                             PRIVATE + 4*(sum(SLOTS[:p+1])-1))
            self.assertEqual(self.call(SLOT, PRIVATE, p, count), 0)
        self.assertEqual(self.call(SLOT, PRIVATE, 8, 0), 0)
        return active, data

    def open(self, enabled):
        m = self.m
        m.mem_write(0x023D8716, bytes([enabled]))
        m.mem_write(APP, bytes(0x1160))
        self.put(APP, ARGS)
        m.mem_write(ARGS + 0x2C, b'\xff' * 5)
        self.item_reads = 0
        self.call(OPEN, APP)
        self.assertEqual(bool(self.item_reads), not enabled)
        self.assertEqual(m.mem_read(APP + 0x114F, 5), bytes((36, 1, 6, 1, 0)))
        self.assertEqual(m.mem_read(ARGS + 0x2C, 5), bytes((5, 0, 0, 0, 0)))
        self.assertEqual(m.mem_read(APP + 0x3C + 0x90, 4), struct.pack('<HH', 18, 3))
        self.assertEqual(m.mem_read(APP + 0x3C, 35*4),
                         b''.join(struct.pack('<HH', 26, i) for i in range(1, 36)))
        return self.call(PICK, APP, 5)

    def exercise(self, image):
        self.install(image)
        self.stack_limits()
        m = self.m
        active, before = self.inventory()
        for enabled in (0, 1):
            self.assertEqual(self.open(enabled), 17)
            self.assertEqual(self.call(0x02222AF0, APP), 11)
            self.assertEqual(m.mem_read(APP + 0x114B, 1), b'\x05')
            self.assertEqual(m.mem_read(PRIVATE, BAG_BYTES), before)
            self.assertEqual(m.mem_read(CURSOR, 36), bytes(36))
        self.assertEqual(self.call(TAKE, PRIVATE, 17, 3, 0x44), 0)
        self.assertEqual(m.mem_read(PRIVATE, BAG_BYTES), before)
        after = bytearray(before)
        for remaining in (1, 0):
            self.call(USE, SYSTEM, 17, 0, 0x44)
            self.assertEqual(m.mem_read(CURSOR + 30, 4), struct.pack('<HH', 17, 0))
            struct.pack_into('<HH', after, 293*4, 17 if remaining else 0, remaining)
            self.assertEqual(m.mem_read(PRIVATE, BAG_BYTES), after)
            self.assertEqual(m.mem_read(active, BAG_BYTES), before)
            # Also clear a stale pocket when the remembered item is gone.
            m.mem_write(ARGS + 0x1F, struct.pack('<BH', 0 if remaining else 3, 17))
            self.assertEqual(self.call(LAST, APP), remaining)
            self.assertEqual(m.mem_read(ARGS + 0x1F, 3), struct.pack('<BH', 0, 17*remaining))
            # The next eligible item is now visible in its original order.
            self.assertEqual(self.open(remaining), 17 if remaining else 155)
        self.assertEqual(self.call(TAKE, PRIVATE, 17, 1, 0x44), 0)
        self.call(COPY, PRIVATE, active)
        self.assertEqual(m.mem_read(active, BAG_BYTES), after)
        self.assertEqual(self.commits, 0)
        self.assertEqual(self.flash, b'\xff' * 0x80000)

        # A foreign mirror vetoes the commit. A retry into an erased bank
        # writes both copies. Reload with a bad primary must use the mirror.
        self.flash[0x70200:0x70208] = b'FOREIGN!'
        foreign = bytes(self.flash)
        self.assertEqual(self.call(0x02027C18, SAVE, MANAGER), 3)
        self.assertEqual(self.commits, 0)
        self.assertEqual(self.flash, foreign)
        self.flash[0x70200:0x70208] = b'\xff' * 8
        self.assertEqual(self.call(0x02027C18, SAVE, MANAGER), 2)
        self.assertEqual(self.commits, 1)
        self.assertEqual(self.flash[0x70000:0x701C4], self.flash[0x70200:0x703C4])
        m.mem_write(SAVE + 0x2330A, b'\x01\0')
        m.mem_write(SAVE + 0x1000E, bytes(self.flash[0x7000C:0x7000E]))
        self.flash[0x70014] ^= 1
        m.mem_write(0x023DD700, bytes(0x1400))
        self.assertEqual(m.mem_read(self.call(GET, SAVE), BAG_BYTES), after)
        self.assertEqual(m.mem_read(0x023DE9C0, 4), struct.pack('<I', 2))

    @unittest.skipUnless(INPUTS, 'set SGP_TRIAL_ROM_DIR for the pinned 1.3.5 pair')
    def test_en(self):
        self.exercise(self.isolated_patch('EN'))

    @unittest.skipUnless(INPUTS, 'set SGP_TRIAL_ROM_DIR for the pinned 1.3.5 pair')
    def test_it(self):
        self.exercise(self.isolated_patch('IT'))

    @unittest.skipUnless(CURRENT, 'set SGP_SUCCESSOR_ROM_DIR for the normal build')
    def test_normal_build_all_languages(self):
        for language in update.LANGUAGES:
            with self.subTest(language=language):
                self.setUp()
                data = (SOURCE.parent / CURRENT / (language+'.nds')).read_bytes()
                release_134._authenticate(data, language, update.VERSION)
                self.exercise(ui_verify.Image(data))
                del data
