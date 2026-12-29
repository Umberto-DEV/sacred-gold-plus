"""Exercise the original party menu, the one-byte reference edit and the installed rules.

Set SGP_TM_136_ROM_DIR to a directory with the five published 1.3.6
games named EN.nds, IT.nds, FR.nds, ES.nds and DE.nds. Each input must
match the published contract before the ARM tests can run. Set
SGP_TM_137_ROM_DIR separately to exercise both modes on the compiled games.
The reference branch edit alone does not represent the optional 1.3.7 hook.

The ARM9 and Bag overlay run against synthetic, unlocked party records. NARC
reads use the matching cartridge members. Text output and heap services are
simulated. The Bag round trip covers both codecs. Flash and Continue require
separate end-to-end testing.
"""
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from ndspy.narc import NARC
from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_SP)

from . import menu_patch, release_134, reusable_tm, ui_verify

INPUTS = os.environ.get('SGP_TM_136_ROM_DIR')
TARGETS = os.environ.get('SGP_TM_137_ROM_DIR')
REGS = UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
PARTY, MENU, ARGS, FIELD = 0x02280000, 0x02281000, 0x02282000, 0x02283000
BAG, FRESH, DISK, RECORD = 0x02284000, 0x02285000, 0x02286000, 0x02287000
APP, POCKET, SCRATCH = 0x02288000, 0x02289000, 0x0228A000
STOP, STACK = 0x023AF000, 0x023B0000
USE, SELECT, REPLACE, LEARN = 0x02082134, 0x020822CC, 0x02082370, 0x0208254C
TM01, HM01, HM08 = 328, 420, 427
MOVE, PP, PP_UP, FRIENDSHIP, MOOD = 54, 58, 62, 9, 187


class Bench:
    def __init__(self, image):
        cpu = self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x01FF0000, 0x410000)
        for address, offset, size in image.mapped:
            if address < 0x02400000:
                cpu.mem_write(address, image.chunk(offset, size))
        cpu.mem_write(image.records[15][1], image.overlay(15))
        self.files = {i: NARC(image.file(129 + i)).files for i in (2, 11, 17)}
        self.take, self.numbers, self.messages = [], [], []
        for entry in (0x02007508, 0x02007524, 0x0201AA8C, 0x0201AB0C, 0x0201AB80,
                      0x0202551C, 0x02078434, 0x0200BBA0, 0x0200BF8C, 0x0200BFF0,
                      0x0200CBBC, 0x02026380, 0x0207DAEC, 0x021FE914, 0x020200FC,
                      0x0200BFCC, 0x0200BC4C):
            cpu.hook_add(UC_HOOK_CODE, self.boundary, begin=entry, end=entry)
        self.put(PARTY, 'II', 6, 3)
        self.put(MENU + 0x654, 'I', ARGS)
        self.put(ARGS, 'II', PARTY, BAG)
        self.put(ARGS + 0x1C, 'I', FIELD)
        self.put(FIELD + 0x20, 'I', FIELD + 0x100)
        self.put(FIELD + 0x100, 'I', 6)

    def boundary(self, cpu, pc, size, unused):
        a, b, c, d = (cpu.reg_read(reg) for reg in REGS)
        result = 0
        if pc == 0x0202551C:
            raise AssertionError(f'game assertion at LR={cpu.reg_read(UC_ARM_REG_LR):08x}')
        if pc == 0x02078434:
            self.take.append((a, b, c, d))
            return  # run the real Bag_TakeItem, including pocket compaction
        if pc == 0x02007508:
            cpu.mem_write(a, self.files[b][c])
        elif pc == 0x0201AA8C:
            if b != 44:
                raise AssertionError('unexpected personal-data allocation')
            result = SCRATCH + 0x200
        elif pc == 0x02007524:
            result = SCRATCH + 0x100
            cpu.mem_write(result, self.files[a][b])
        elif pc == 0x0200BBA0:
            self.messages.append(b)
        elif pc == 0x0200BFCC:
            self.numbers.append((b, c, d))  # BufferIntegerAsString slot, value, digits
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def put(self, address, fmt, *values):
        self.cpu.mem_write(address, struct.pack('<' + fmt, *values))

    def read(self, address, size):
        return bytes(self.cpu.mem_read(address, size))

    def call(self, entry, *args):
        for reg, value in zip(REGS, args + (0,) * 4):
            self.cpu.reg_write(reg, value)
        for i, value in enumerate(args[4:]):
            self.put(STACK + 4*i, 'I', value)
        self.cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.cpu.emu_start(entry | 1, STOP, count=100000)
        pc = self.cpu.reg_read(UC_ARM_REG_PC)
        if pc != STOP or self.cpu.reg_read(UC_ARM_REG_SP) != STACK:
            raise AssertionError(f'bad return from {entry:08x} at {pc:08x}')
        return self.cpu.reg_read(UC_ARM_REG_R0)

    def mon(self, index, species, moves):
        address = PARTY + 8 + index * 236
        self.cpu.mem_write(address, bytes(236))
        self.put(address + 4, 'H', 3)  # party and box already unlocked
        fields = {5: species, FRIENDSHIP: 70}
        for i, move in enumerate(moves):
            fields.update({MOVE+i: move, PP+i: 2, PP_UP+i: 3})
        for field, value in fields.items():
            self.put(SCRATCH, 'I', value)
            self.call(0x0206EC40, address, field, SCRATCH)
        return address

    def get(self, mon, field):
        return self.call(0x0206E540, mon, field, 0)

    def choose(self, index, item):
        self.put(MENU + 0xC65, 'B', index)
        move = self.call(0x02078000, item)
        self.put(ARGS + 0x28, 'HH', item, move)
        self.messages.clear()
        return move

    def answer_yes(self):
        callback, = struct.unpack('<I', self.read(MENU + 0xC58, 4))
        self.call(callback & ~1, MENU)

    def seed(self, item, count):
        self.bag = BAG
        self.put(ARGS + 4, 'I', BAG)
        self.cpu.mem_write(BAG, bytes(2380))
        self.put(BAG + 165*4, 'HH', 17, 7)  # first extra Items slot
        self.put(BAG + 324*4, 'HH', item, count)
        if item != HM08:
            self.put(BAG + 325*4, 'HH', HM08, 1)
        self.take.clear()

    def quantity(self, item):
        return self.call(0x02078550, self.bag, item, 12)

    def displayed(self):
        # Fetch the first slot through the installed expansion. Run the actual
        # overlay 15 list-entry and quantity routines up to the text formatter.
        slots = self.call(0x02078724, self.bag, 3, 0)
        self.put(POCKET, 'I4xB', slots, 3)
        self.numbers.clear()
        self.call(0x021FF570, APP, 0, 0, POCKET, 0)
        return self.numbers

    def reload_bag(self):
        # cap_export + cap_record_create. Synthetic bank generation and CRC.
        self.call(0x023DC08C, self.bag, DISK)
        self.call(0x023DC3E8, RECORD, self.bag, 7, 0x1234)
        self.bag = FRESH if self.bag == BAG else BAG
        self.cpu.mem_write(self.bag, b'\xA5' * 2380)
        self.call(0x023DC01C, self.bag, DISK)  # cap_import
        if self.call(0x023DC4E4, RECORD, self.bag, 7, 0x1234) != 1:
            raise AssertionError('cap_record_restore failed')
        self.put(ARGS + 4, 'I', self.bag)


class TeachingChecks:
    def check_stack(self, b, item, expected):
        self.assertEqual(b.quantity(item), expected)
        self.assertEqual(b.displayed(), [(0, expected, 3)] if item < HM01 and expected else [])
        self.assertEqual(b.quantity(HM08), 1)

    def check_learned(self, b, mon, slot, move, bonus=True):
        self.assertEqual(b.get(mon, MOVE+slot), move)
        self.assertEqual(b.get(mon, PP_UP+slot), 0)
        self.assertEqual(b.get(mon, PP+slot), b.files[11][move][6])
        self.assertEqual(b.get(mon, FRIENDSHIP), 71 if bonus else 70)
        self.assertEqual(b.get(mon, MOOD), 40 if bonus else 0)

    def check_all_discs(self, b, reusable):
        # Isolate the common final step, after species compatibility and slot
        # selection. The complete party-menu paths below exercise both gates.
        for item in range(TM01, HM08 + 1):
            with self.subTest(item=item, reusable=reusable):
                is_tm = item < HM01
                initial = 57 if is_tm else 1
                b.seed(item, initial)
                mon = b.mon(0, 4, [10])
                move = b.choose(0, item)
                self.assertNotEqual(move, 0)
                self.assertEqual(b.call(0x02078024, move), int(not is_tm))
                b.call(LEARN, MENU, mon, 0)
                self.check_learned(b, mon, 0, move)
                consume = is_tm and not reusable
                self.assertEqual(b.take, [(BAG, item, 1, 12)] if consume else [])
                self.check_stack(b, item, initial - int(consume))
        # Ordinary Bag removals outside the teaching path still work.
        b.seed(TM01, 7)
        self.assertEqual(b.call(0x02078434, BAG, TM01, 2, 12), 1)
        self.check_stack(b, TM01, 5)

    def check_party_menu(self, b, reusable):
        for initial in (1, 99):
            b.seed(TM01, initial)
            original = b.read(BAG, 2380)
            self.check_stack(b, TM01, initial)
            first = b.mon(0, 4, [10, 45])
            move = b.choose(0, TM01)
            self.assertEqual(move, 264)
            b.call(USE, MENU)
            self.assertEqual(b.messages, [62])
            self.check_learned(b, first, 2, move)
            self.assertEqual(b.take, [] if reusable else [(BAG, TM01, 1, 12)])
            expected = initial if reusable else initial-1
            self.check_stack(b, TM01, expected)
            b.reload_bag()
            self.check_stack(b, TM01, expected)
            if reusable:
                self.assertEqual(b.read(FRESH, 2380), original)
            if not expected:
                continue

            # A second compatible Pokémon with four moves. Open the selection,
            # cancel and confirm the cancellation, then try again and replace.
            second = b.mon(1, 7, [33, 39, 55, 110])
            before = b.read(second, 236)
            b.choose(1, TM01)
            b.call(USE, MENU)
            b.answer_yes()
            b.put(ARGS + 0x2C, 'B', 4)
            b.call(SELECT, MENU)
            b.answer_yes()
            self.assertEqual(b.messages, [53, 60, 56, 59])
            self.assertEqual(b.read(second, 236), before)
            self.check_stack(b, TM01, expected)
            b.choose(1, TM01)
            b.call(USE, MENU)
            b.answer_yes()
            b.put(ARGS + 0x2C, 'B', 1)
            b.call(SELECT, MENU)
            self.assertEqual(b.read(MENU + 0xC62, 1), b'\x16')
            b.call(REPLACE, MENU)
            self.assertEqual(b.messages, [53, 60, 61, 62])
            self.check_learned(b, second, 1, move)
            self.assertEqual([b.get(second, MOVE+i) for i in (0, 2, 3)], [33, 55, 110])
            self.assertEqual(b.take, [] if reusable else [(BAG, TM01, 1, 12), (FRESH, TM01, 1, 12)])
            expected = initial if reusable else initial-2
            self.check_stack(b, TM01, expected)
            b.reload_bag()
            self.check_stack(b, TM01, expected)
            if reusable:
                self.assertEqual(b.read(BAG, 2380), original)

            # Known and incompatible moves take neither an item nor a slot.
            third = b.mon(2, 1, [33])
            for index, mon, message in ((0, first, 64), (2, third, 63)):
                before = b.read(mon, 236)
                b.choose(index, TM01)
                b.call(USE, MENU)
                self.assertEqual(b.messages, [message])
                self.assertEqual(b.read(mon, 236), before)
                self.check_stack(b, TM01, expected)

        b.seed(HM01, 1)
        mon = b.mon(0, 4, [10])
        move = b.choose(0, HM01)
        self.assertEqual(move, 15)
        b.call(USE, MENU)
        self.check_learned(b, mon, 1, move)
        self.check_stack(b, HM01, 1)
        mon = b.mon(0, 4, [10])
        b.put(ARGS + 0x28, 'HH', 0, 264)
        b.call(LEARN, MENU, mon, 0)
        self.check_learned(b, mon, 0, 264, bonus=False)
        self.assertEqual(b.take, [])

    def exercise(self, image, reusable):
        b = Bench(image)
        self.check_party_menu(b, reusable)
        self.check_all_discs(b, reusable)


@unittest.skipUnless(INPUTS, 'Set SGP_TM_136_ROM_DIR to the five published 1.3.6 games')
class ReusableTMTests(TeachingChecks, unittest.TestCase):
    def compare(self, language):
        raw = (Path(INPUTS) / f'{language}.nds').read_bytes()
        release_134._authenticate(raw, language, '1.3.6')
        source = ui_verify.Image(raw)
        self.exercise(source, False)
        edits = menu_patch.ordered(raw, reusable_tm.edits(source))
        self.assertEqual(edits, [('reusable-tm', 0x865A6, b'\x07\xE0')])
        after = menu_patch.apply(raw, edits)
        self.assertEqual(menu_patch.readback(raw, after, edits)[0]['changed_bytes'], 1)
        installed = ui_verify.Image(after)
        self.exercise(installed, True)
        with self.assertRaises(ValueError):
            reusable_tm.edits(installed)
        read = source.arm
        for site in (LEARN, 0x020825A6, 0x020825B4, 0x020825D4):
            def changed(address, size):
                data = bytearray(read(address, size))
                if address <= site < address + size:
                    data[site-address] ^= 1
                return bytes(data)
            with patch.object(source, 'arm', changed), self.assertRaises(ValueError):
                reusable_tm.edits(source)

    def test_italian(self):
        self.compare('IT')

    def test_english(self):
        self.compare('EN')

    def test_german(self):
        self.compare('DE')

    def test_french(self):
        self.compare('FR')

    def test_spanish(self):
        self.compare('ES')


@unittest.skipUnless(TARGETS, 'Set SGP_TM_137_ROM_DIR to the five built 1.3.7 games')
class InstalledRulesTests(TeachingChecks, unittest.TestCase):
    def disc_matrix(self, b, keep):
        # The final teaching call runs after the user picks a valid disc.
        # With no copy, check the Bag lookup only. Do not inject a fake selection.
        for item in range(TM01, HM08 + 1):
            is_tm = item < HM01
            b.seed(HM01 if item == HM08 else HM08, 1)
            if item == HM08:
                b.put(BAG + 325*4, 'HH', 0, 0)
            self.assertEqual(b.quantity(item), 0)
            for stock in (1, 2, 98, 99):
                with self.subTest(disc=item, stock=stock, custom=keep):
                    b.seed(item, stock)
                    self.assertEqual(b.quantity(item), stock)
                    self.assertEqual(b.displayed(), [(0, stock, 3)] if is_tm else [])
                    mon = b.mon(0, 4, [10])
                    move = b.choose(0, item)
                    b.call(LEARN, MENU, mon, 0)
                    self.check_learned(b, mon, 0, move)
                    consume = is_tm and not keep
                    self.assertEqual(b.take, [(BAG, item, 1, 12)] if consume else [])
                    count = stock - int(consume)
                    self.assertEqual(b.quantity(item), count)
                    self.assertEqual(b.displayed(), [(0, count, 3)] if is_tm and count else [])

        # Synthetic sparse pocket. A real collection has only 100 distinct discs.
        # Test the final addressable slot and guard both neighbouring pockets.
        for item in (TM01, HM01-1, HM01, HM08):
            b.seed(item, 99)
            b.put(BAG + 324*4, 'HHHH', 0, 0, 0, 0)
            b.put(BAG + 425*4, 'HH', item, 99)
            before = b.read(BAG, 2380)
            self.assertEqual(b.quantity(item), 99)
            mon = b.mon(0, 4, [10])
            move = b.choose(0, item)
            b.call(LEARN, MENU, mon, 0)
            self.check_learned(b, mon, 0, move)
            self.assertEqual(b.quantity(item), 99 if keep or item >= HM01 else 98)
            after = b.read(BAG, 2380)
            self.assertEqual(before[:324*4], after[:324*4])
            self.assertEqual(before[426*4:], after[426*4:])
            if keep or item >= HM01:
                self.assertEqual(before, after)

    def compare(self, language):
        from . import release_137
        raw = (Path(TARGETS) / f'{language}.nds').read_bytes()
        release_134._authenticate(raw, language, '1.3.7')
        image = ui_verify.Image(raw)
        release_137.check_tm(image)
        b = Bench(image)
        save = 0x02290000
        # The real game reads the active array-4 pointer and the profile from SaveData.
        b.put(0x021D2228, 'I', save)
        b.put(save + 0x2305C, 'I', 0xDE4)
        for word, keep in ((0, False), (0x32564720, True), (0x3256475F, False), (0x3256477F, True)):
            with self.subTest(word=hex(word)):
                b.put(save + 0x10AC, 'I', word)
                self.check_party_menu(b, keep)
                self.check_all_discs(b, keep)
                self.assertEqual(b.read(save + 0x10AC, 4), struct.pack('<I', word))
                if word in (0, 0x32564720):
                    self.disc_matrix(b, keep)

        for word in (0x31564720, 0x32564700, 0x325647A0, 0xFFFFFFFF):
            with self.subTest(unknown=hex(word)):
                b.put(save + 0x10AC, 'I', word)
                b.seed(TM01, 2)
                mon = b.mon(0, 4, [10])
                move = b.choose(0, TM01)
                b.call(USE, MENU)
                self.check_learned(b, mon, 1, move)
                self.check_stack(b, TM01, 1)
                self.assertEqual(b.take, [(BAG, TM01, 1, 12)])
                self.assertEqual(b.read(save + 0x10AC, 4), struct.pack('<I', word))

        # Change only the selected rule. Returning to Custom must never restore a spent copy.
        b.seed(TM01, 2)
        for index, (word, expected) in enumerate(((0x32564720, 2), (0, 1), (0x32564720, 1))):
            b.put(save + 0x10AC, 'I', word)
            mon = b.mon(index, 4, [10])
            move = b.choose(index, TM01)
            b.call(USE, MENU)
            self.check_learned(b, mon, 1, move)
            self.check_stack(b, TM01, expected)

    def test_all_installed_editions(self):
        for language in release_134.LANGUAGES:
            with self.subTest(language=language):
                self.compare(language)


if __name__ == '__main__':
    unittest.main()
