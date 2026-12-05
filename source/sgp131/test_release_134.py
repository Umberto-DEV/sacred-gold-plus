"""ROM-free regressions for the three in-game version surfaces."""

import struct
import unittest

from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP

from . import identity, onboarding_version, release_134, ui_resource


OLD_VERSION = (0x140, 0x122, 0x1AE, 0x124, 0x1AE, 0x124, 0xFFFF)
NEW_VERSION = (0x140, 0x122, 0x1AE, 0x124, 0x1AE, 0x125, 0xFFFF)
GAME_NAME = (0x13D, 0x145, 0x147, 0x156, 0x149, 0x148, 0x1DE, 0x131,
             0x153, 0x150, 0x148, 0x1DE, 0x13A, 0x150, 0x159, 0x157, 0x1DE)


class MartSellScreen(unittest.TestCase):
    def test_sell_screen_loader_is_called_with_a_valid_nscr_member(self):
        # Native Sell mode's setup and BL, entered with the original heap
        # argument on the stack. Stop before entering the retail loader.
        site, loader, stack = 0x021FD744, 0x020079D8, 0x027E0800
        code = bytes.fromhex('0f209521002201ab0af644f9')
        arm = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for addr in (site, loader, stack):
            arm.mem_map(addr & ~0xFFF, 0x1000)
        arm.mem_write(site, release_134.mart_sell_call(code))
        arm.reg_write(UC_ARM_REG_SP, stack)
        arm.mem_write(stack, struct.pack('<I', 6))
        args = []

        def reached_loader(uc, _address, _size, _data):
            args.extend(uc.reg_read(reg) for reg in (UC_ARM_REG_R0, UC_ARM_REG_R1,
                                                    UC_ARM_REG_R2, UC_ARM_REG_R3))
            uc.emu_stop()

        arm.hook_add(UC_HOOK_CODE, reached_loader, begin=loader, end=loader)
        arm.emu_start(site | 1, site + len(code), count=8)
        self.assertEqual(args, [15, 53, 0, stack + 4])
        self.assertLess(args[1], 95)  # Final ROM archive a/0/1/5 has 95 members.
        self.assertEqual(arm.mem_read(stack, 4), struct.pack('<I', 6))


class VersionSurfaces(unittest.TestCase):
    def test_title_tiles_spell_new_version(self):
        tiles = release_134.title_pixels()
        self.assertEqual(len(tiles), 384)

        def pixel(image, x, y):
            tile = y // 8 * 6 + x // 8
            offset = tile * 32 + y % 8 * 4 + x % 8 // 2
            return (image[offset] >> (4 * (x % 2))) & 15

        last_digit = [''.join('#' if pixel(tiles, x, y) == 14 else '.'
                              for x in range(30, 35)) for y in range(5, 12)]
        self.assertEqual(last_digit, ['...#.', '..##.', '.#.#.', '#..#.',
                                      '#####', '...#.', '...#.'])
        old = identity.pixels()
        self.assertEqual([pixel(tiles, x, y) for y in range(16) for x in range(30)],
                         [pixel(old, x, y) for y in range(16) for x in range(30)])

    def test_continue_updates_only_its_title(self):
        original = struct.pack('<24H', *GAME_NAME, *OLD_VERSION)
        other = b'\x23\x01\xff\xff'
        values = [other] * 29
        values[20] = original
        values[21] = original  # Preserve another string even if it shares storage.
        bank = onboarding_version.pack(values)
        values[20] = struct.pack('<24H', *GAME_NAME, *NEW_VERSION)
        self.assertEqual(onboarding_version.parse(release_134.onboarding_bank(bank)), values)

    def test_settings_updates_only_version_key(self):
        assets = bytes(ui_resource.ASSET_BYTES)
        species = {key: (0x12B, 0xFFFF) for key in range(1, 494)}
        old = ui_resource._pack_member('DE', assets, species, {2: OLD_VERSION, 3: OLD_VERSION}, 5)
        expected = ui_resource._pack_member('DE', assets, species, {2: NEW_VERSION, 3: OLD_VERSION}, 5)
        self.assertEqual(release_134.settings_member(old), expected)


if __name__ == '__main__':
    unittest.main()
