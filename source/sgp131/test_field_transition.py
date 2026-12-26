"""Thumb field routines, deterministic compression and bounds. No game data."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sgp12.rom import bl_thumb
from . import field_transition as field


class FieldTransition(unittest.TestCase):
    def test_pose_lookup_preserves_every_other_id_and_the_calling_convention(self):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
        import unicorn.arm_const as arm
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x021F8000, 0x3000)
        cpu.mem_write(field.POSE_CALL, bl_thumb(field.POSE_CALL, field.POSE))
        cpu.mem_write(field.POSE, field.assemble_pose(None))
        # A returning stub models the existing category thunk. No stack,
        # object manager or other data memory is mapped for the shortcut.
        cpu.mem_write(field.CATEGORY, b'\x70\x47')
        native = []
        cpu.hook_add(UC_HOOK_CODE, lambda u, *_: native.append(u.reg_read(arm.UC_ARM_REG_R0)),
                     begin=field.CATEGORY, end=field.CATEGORY)
        saved = [arm.UC_ARM_REG_R0 + i for i in range(4, 12)] + [arm.UC_ARM_REG_SP]
        for reg in saved:
            cpu.reg_write(reg, reg * 32)
        for sprite in (*range(65536), 0x10207, 0xFFFF0208, 0xFFFFFFFF):
            native.clear()
            cpu.reg_write(arm.UC_ARM_REG_R0, sprite)
            cpu.emu_start(field.POSE_CALL + 1, field.POSE_CALL + 4, count=10)
            shortcut = sprite in (519, 520)
            self.assertEqual(native, [] if shortcut else [sprite], sprite)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_R0), 0 if shortcut else sprite)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_PC), field.POSE_CALL + 4)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_LR), field.POSE_CALL + 5)
        for reg in saved:
            self.assertEqual(cpu.reg_read(reg), reg * 32)

    def test_pose_requires_unique_descriptors_and_the_same_return_byte(self):
        import struct
        rows = [(1000 + i, 0, 0) for i in range(901)] + [(65535, 0, 0)]
        rows[304:306] = [(519, 0, 19 << 10), (520, 0, (19 << 10) | 1023)]

        def verify(records, category=b'\0'):
            data = b''.join(struct.pack('<3H', *row) for row in records)
            with patch.object(field.consultant, 'TABLE_SHA', field.sha(data)):
                field.check_pose_table(data, category)

        verify(rows)
        for index, row in ((17, rows[304]), (1, (194, 0, 0)), (-1, (0, 0, 0)),
                           (304, (518, 0, 19 << 10)), (305, (520, 0, 18 << 10))):
            changed = rows.copy()
            changed[index] = row
            with self.assertRaises(ValueError):
                verify(changed)
        for table, value in ((rows[:-1], b'\0'), (rows, b'\1')):
            with self.assertRaises(ValueError):
                verify(table, value)
        with self.assertRaises(ValueError):
            field.check_pose_table(bytes(field.consultant.TABLE_SIZE), b'\0')

    def test_loading_sites_are_guarded_and_leave_the_sync_reader_alone(self):
        window = field.assemble_window(None)
        code = field.assemble_collision(None)
        self.assertEqual(len(code), 156)
        self.assertEqual(field.TRANSFER + len(code), field.START)
        self.assertEqual(field.TRANSFER, field.PASSAGE_END + 100)
        self.assertEqual(len(window), 0x3f8)
        self.assertEqual(window[84:0x3c4], bytes(0x3c4 - 84))
        image = bytearray(b'X' * field.LENGTH)
        for pc, before, _ in field.TASK_SITES:
            offset = pc - field.BASE
            image[offset:offset+4] = before
        expected = image.copy()
        for pc, old, target in field.TASK_SITES:
            offset = pc - field.BASE
            expected[offset:offset+4] = bl_thumb(pc, target)
            bad = image.copy()
            bad[offset] ^= 1
            with self.assertRaises(ValueError):
                field.install_tasks(bad)
        field.install_tasks(image)
        self.assertEqual(image, expected)
        for data in (code[1:], code+b'!', bytes(len(code))):
            with self.assertRaises(ValueError):
                field.check_transfer(data)
        for data in (window[1:], window+b'!', bytes(len(window))):
            with self.assertRaises(ValueError):
                field.install_window(image.copy(), data)

    def test_window_replaces_only_the_two_bodies_and_two_call_sites(self):
        code = field.assemble_window(None)
        data = bytearray(field.LENGTH)
        expected = data.copy()
        for pc, old, new in ((0x021F6136, field.POSITION, field.INITIAL),
                             (0x021F6172, field.QUADRANT, field.PREVIEW)):
            i = pc-field.BASE
            data[i:i+4] = bl_thumb(pc, old)
            expected[i:i+4] = bl_thumb(pc, new)
        for pc, size in ((field.POSITION, 84), (field.QUADRANT, 52)):
            i, j = pc-field.BASE, pc-field.POSITION
            expected[i:i+size] = code[j:j+size]
        with self.assertRaises(ValueError):
            field.install_window(data.copy(), code)
        with patch.object(field, 'POSITION_BEFORE', field.sha(bytes(84))), \
                patch.object(field, 'QUADRANT_BEFORE', field.sha(bytes(52))):
            for pc in (field.POSITION, field.QUADRANT, 0x021F6136, 0x021F6172):
                bad = data.copy()
                bad[pc-field.BASE] ^= 1
                with self.assertRaises(ValueError):
                    field.install_window(bad, code)
            field.install_window(data, code)
            self.assertEqual(data, expected)

    def test_window_uses_the_resident_row_across_turns_and_column_edges(self):
        import struct
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
        from unicorn import arm_const as a

        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_write(field.POSITION, field.assemble_window(None))
        state, stack, stop = 0x022A0000, 0x02300000, 0x02310000
        reg = [getattr(a, f'UC_ARM_REG_R{i}') for i in range(8)]
        stride = 47 * 32
        cpu.mem_write(state+0xc4, struct.pack('<3I', 47, 17, stride))

        def dependency(machine, pc, width, context):
            x, z = [machine.reg_read(t) for t in reg[:2]]
            if pc == 0x021F5A28:
                value = x + z * stride
            elif pc == 0x020F2BA4:
                value = x // z
                machine.reg_write(reg[1], x % z)
            elif pc == 0x021F5A54:
                value = 3-x
            elif pc == 0x021F5A30:
                value = x // stride // 32 * 47 + x % stride // 32
            else:
                return
            machine.reg_write(reg[0], value)
            machine.reg_write(a.UC_ARM_REG_PC, machine.reg_read(a.UC_ARM_REG_LR))

        for pc in (0x021F5A28, 0x020F2BA4, 0x021F5A54, 0x021F5A30):
            cpu.hook_add(UC_HOOK_CODE, dependency, begin=pc, end=pc)

        def call(pc, *args):
            for r, val in zip(reg, args):
                cpu.reg_write(r, val)
            cpu.reg_write(a.UC_ARM_REG_SP, stack)
            cpu.reg_write(a.UC_ARM_REG_LR, stop+1)
            saved = [cpu.reg_read(r) for r in reg[4:]]
            cpu.emu_start(pc | 1, stop, count=150)
            self.assertEqual(cpu.reg_read(a.UC_ARM_REG_PC), stop)
            self.assertEqual(cpu.reg_read(a.UC_ARM_REG_SP), stack)
            self.assertEqual([cpu.reg_read(r) for r in reg[4:]], saved)
            return cpu.reg_read(reg[0])

        for x in (47, 48, 63, 64):
            for z in range(46, 52):
                init = int(x % 32 >= 16) + 2 * int(z % 32 >= 16)
                self.assertEqual(call(field.QUADRANT, x+z*stride, stride), init)
                cpu.mem_write(state+0xac, b'\xff\xff')
                call(field.INITIAL, x, z, state)
                self.assertEqual(cpu.mem_read(state+0xac, 2), bytes((3-init, init)))
                for q in ({init, init ^ 2} if z in (48, 49) else {init}):
                    for direction, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1)), 1):
                        nx, nz = x+dx, z+dz
                        cpu.mem_write(state+0xac, bytes((3-q, q)))
                        row = q & 2 if z in (48, 49) and nz in (48, 49) else 2 * int(nz >= 48)
                        if z == 50 and nz == 49:
                            row = 0
                        target = row + int(nx % 32 >= 16)
                        self.assertEqual(call(field.PREVIEW, nx+nz*stride, stride, 0, 0, 0,
                                              state, direction), target)
                        slot = 3 - (target if x//32 == nx//32 else q)
                        cpu.mem_write(state+0xac, bytes((slot, q)))
                        call(field.POSITION, nx, nz, state)
                        self.assertEqual(cpu.mem_read(state+0xac, 2), bytes((3-target, target)))

    def test_only_a_northbound_slot_shares_dispatches(self):
        import struct
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
        from unicorn import arm_const as a

        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_write(field.TRANSFER, field.assemble_collision(None))
        task, slot, stack = 0x02200000, 0x02201000, 0x02300000
        stop, caller, file = 0x02310000, 0x02311000, 0x02210000
        cpu.mem_write(task+36, struct.pack('<I', slot+16))
        cpu.mem_write(task+120, struct.pack('<II', slot+20, file))
        cpu.mem_write(stack, struct.pack('<4I', 4, 5, 6, caller+1))

        def run(pc, end=stop):
            cpu.reg_write(a.UC_ARM_REG_SP, stack)
            cpu.reg_write(a.UC_ARM_REG_R4, task)
            cpu.reg_write(a.UC_ARM_REG_LR, stop+1)
            cpu.emu_start(pc | 1, end, count=40)
            self.assertEqual(cpu.reg_read(a.UC_ARM_REG_PC), end)
            self.assertEqual(cpu.reg_read(a.UC_ARM_REG_SP), stack + (16 if end == caller else 0))

        for direction in (1, 2, 3, 4):
            cpu.mem_write(slot+44, bytes([direction]))
            run(field.TRANSFER)
            self.assertEqual(cpu.reg_read(a.UC_ARM_REG_R0), 10752 if direction == 4 else 8192)
            cpu.mem_write(task+24, bytes([2]))
            cpu.reg_write(a.UC_ARM_REG_R0, 3)
            run(field.AFTER_BIND, stop if direction == 4 else caller)
            self.assertEqual(cpu.mem_read(task+24, 1), bytes([3]))
            if direction != 4:
                run(field.HEADER, 0x021FB04C)
                run(field.AFTER_OFFSETS, 0x021FB22E)
                self.assertEqual(cpu.reg_read(a.UC_ARM_REG_R2), 1)
                run(field.BODY)
                self.assertEqual(cpu.reg_read(a.UC_ARM_REG_R0), file)
                self.assertEqual(cpu.reg_read(a.UC_ARM_REG_R2), task)

    def test_collision_header_and_body_use_only_their_own_buffers(self):
        import struct
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
        from unicorn import arm_const as arm

        with tempfile.TemporaryDirectory() as work:
            code = field.assemble_collision(Path(work))
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_write(field.TRANSFER, code)
        task, obj, data, stack = 0x02200000, 0x02201000, 0x02202000, 0x02300000
        file, stop, advance, release = 0x02210000, 0x02310000, 0x021FB22E, 0x021FB21A
        regs = [arm.UC_ARM_REG_R0, arm.UC_ARM_REG_R1, arm.UC_ARM_REG_R2, arm.UC_ARM_REG_R3]
        saved = [arm.UC_ARM_REG_R4, arm.UC_ARM_REG_R5, arm.UC_ARM_REG_R6, arm.UC_ARM_REG_SP]
        word = lambda p, x: cpu.mem_write(p, struct.pack('<I', x))

        def intercept(machine, pc, width, context):
            if pc in (advance, release):
                machine.emu_stop()
            elif pc == 0x020078D8:
                src, count, dest = (machine.reg_read(reg) for reg in regs[:3])
                self.assertEqual(src, file)
                expected, block = requests.pop(0)
                self.assertEqual((count, dest), (len(block), expected))
                machine.mem_write(dest, block)
                for reg in regs:
                    machine.reg_write(reg, 0xBAD)
                machine.reg_write(arm.UC_ARM_REG_PC, machine.reg_read(arm.UC_ARM_REG_LR))

        def run(start, end):
            for reg, value in zip(saved, (task, 55, 66, stack)):
                cpu.reg_write(reg, value)
            cpu.reg_write(arm.UC_ARM_REG_LR, stop+1)
            cpu.emu_start(start | 1, stop, count=100)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_PC), end)
            self.assertEqual([cpu.reg_read(reg) for reg in saved], [task, 55, 66, stack])

        cpu.hook_add(UC_HOOK_CODE, intercept)
        for size in (58, 1022, 1024, 1026, 36880):
            with self.subTest(bytes=size):
                counts = (1, 1, 1, 1, 1, (size-56)//2)
                body = bytes(i % 251 for i in range(size-16))
                requests = [(stack-32, struct.pack('<4s6H', b'BDHC', *counts)), (data, body)]
                cpu.mem_write(task, bytes(144))
                cpu.mem_write(data-4, b'Z'*(len(body)+8))
                word(stack-36, 0x1234)
                cpu.reg_write(regs[0], file)
                cpu.reg_write(regs[1], task+76)
                word(task+120, obj+256)
                word(obj+280, 4)
                run(field.HEADER, stop)
                self.assertEqual(cpu.mem_read(task+76, 24), struct.pack('<6I', *counts))
                self.assertEqual(cpu.mem_read(stack-36, 4), struct.pack('<I', 0x1234))
                # The game's original setup assigns the buffers between these two hooks.
                for pos, value in ((task+112, obj), (task+124, file), (task+128, size),
                                   (obj+16, data), (obj+12, data+40), (obj+24, 0)):
                    word(pos, value)
                run(field.AFTER_OFFSETS, release if size < 1024 else advance)
                if size >= 1024:
                    self.assertEqual(len(requests), 1)
                    word(task+104, 1)
                    run(field.BODY, advance)
                self.assertFalse(requests)
                self.assertEqual(cpu.reg_read(regs[2]), 1)
                self.assertEqual(cpu.mem_read(obj+24, 4), struct.pack('<I', size < 1024))
                self.assertEqual(cpu.mem_read(data-4, len(body)+8), b'ZZZZ'+body+b'ZZZZ')

    def test_surf_branch_is_exclusive(self):
        with tempfile.TemporaryDirectory() as work:
            code, entries = field.assemble(Path(work))
        self.assertEqual(len(code), 500)
        self.assertEqual(entries['ride'] & ~1, field.START)
        self.assertLess(entries['draw'], field.END)
        self.assertEqual(code[16:20], bl_thumb(field.START+16, 0x02206268))
        with self.assertRaises(ValueError):
            field.stream_scene(bytes(field.LENGTH), entries, field.assemble_window(None),
                               field.assemble_pose(None))

    def test_surf_branch_and_tables_stay_in_their_reservations(self):
        from . import field_landing as landing
        raw, _ = field.assemble(None)
        code = field.connect_passage(raw)
        path = field.assemble_passage(None)
        self.assertEqual(len(path), 268 + 2 * 36 * 4)
        self.assertEqual(landing.START - (field.PASSAGE + len(path)), 20)
        i = field.DISPATCH - field.START
        self.assertEqual(code[:i] + raw[i:i+2] + code[i+2:], raw)
        branch = int.from_bytes(code[i:i+2], 'little')
        self.assertEqual(branch >> 11, 0b11100)
        self.assertEqual(field.DISPATCH + 4 + 2 * ((branch & 2047) - 2048), field.PASSAGE)
        with self.assertRaisesRegex(ValueError, 'Surf preimage'):
            field.connect_passage(code)
        for bad in (path[:-1], path + bytes(21), bytes(len(path)),
                    path[:268] + b'\x80' + path[269:], path[:-1] + b'\x00'):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                field.check_passage(bad)
        with patch.object(field, 'DISPATCH', field.START + 2), self.assertRaises(ValueError):
            field.connect_passage(raw)
        with patch.object(field, 'PASSAGE', field.START - 4096), self.assertRaises(ValueError):
            field.connect_passage(raw)

    def test_draw_changes_only_the_active_followers_temporary_vector(self):
        import struct
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_WRITE
        from unicorn import arm_const as arm

        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        raw, entries = field.assemble(None)
        path = field.assemble_passage(None)
        cpu.mem_write(field.START, field.connect_passage(raw))
        cpu.mem_write(field.PASSAGE, path)
        cpu.mem_write(0x0205F52C, b'\xc0\x68\x70\x47')  # Test field pointer at object +12.
        regs = [getattr(arm, 'UC_ARM_REG_R%d' % n) for n in range(8)]
        fs, avatar, player, obj, parent, child, counter, out, stack, stop = (
            0x02300000 + i * 0x1000 for i in range(10))
        unit = 4096
        center = 80 * 16 * unit
        axis = (2, 2, 0, 0)  # north/south change Z, west/east change X
        writes = []
        cpu.hook_add(UC_HOOK_MEM_WRITE,
                     lambda uc, mode, p, n, val, arg: writes.append((p, n)))

        def draw(direction, side, t, lateral=False, override=None):
            step = min(t - 16, 0) if t <= 27 else (t - 27) * 2
            state = 2 if t <= 16 else 3 if t < 27 else 4 if t == 27 else 5
            initial = [center, center, center]
            initial[axis[side if lateral else direction]] += (
                (-step if lateral else step) * (1 if (side if lateral else direction) & 1 else -1) * unit)
            jump = 7 * unit if state == 5 else 0
            pairs = [(fs+16, child), (fs+64, avatar), (avatar+48, player), (fs+228, obj),
                     (obj+8, 253), (obj+12, fs), (parent+4, 0x021F2119), (child, parent),
                     (child+4, 0x02205F01), (child+8, state), (child+12, counter),
                     (child+16, side+4), (counter, max(0, t-16)), (player+40, direction),
                     (obj+128, jump), (out, initial[0]), (out+4, initial[1]+jump)]
            if override:
                pairs.append(override)
            for p, word in pairs:
                cpu.mem_write(p, struct.pack('<I', word))
            cpu.mem_write(player+112, struct.pack('<III', center, center, center))
            cpu.mem_write(obj+112, struct.pack('<III', *initial))
            saved = [initial[2]-16, 1, 2, 16, out, obj, 6, 7]
            for reg, value in zip(regs, saved):
                cpu.reg_write(reg, value)
            cpu.reg_write(arm.UC_ARM_REG_SP, stack)
            cpu.reg_write(arm.UC_ARM_REG_LR, stop+1)
            writes.clear()
            cpu.emu_start(entries['draw'], stop, count=240)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_PC), stop)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_SP), stack)
            self.assertEqual(cpu.reg_read(arm.UC_ARM_REG_LR), 0x021F93D3)
            self.assertEqual([cpu.reg_read(reg) for reg in regs], [initial[2], *saved[1:]])
            self.assertTrue(all(stack-48 <= p <= stack-n or out <= p <= out+12-n for p, n in writes))
            result = struct.unpack('<III', cpu.mem_read(out, 12))
            if override or t in (0, 35):
                self.assertEqual(result, (initial[0], center+jump, initial[2]))
            return tuple((v-center)//unit for v in result)

        for d in range(4):
            for side in range(4):
                if not (side ^ d) & 2:
                    continue
                route = [draw(d, side, t) for t in range(36)]
                for x, y, z in route:
                    self.assertLessEqual(max(abs(x), abs(z)), 23)
                    self.assertTrue(-11 <= y <= 15)
                    if side == 1:
                        self.assertGreaterEqual(y, -8)
                self.assertEqual(route[16][axis[side]], 23 if side & 1 else -23)
                self.assertEqual(route[16][axis[d]], 0)
                self.assertEqual(route[16], draw(d, side, 16, lateral=True))
                first = [draw(d, side, t, lateral=True)[axis[side]] for t in range(17)]
                self.assertEqual(sorted(map(abs, first)), list(map(abs, first)))
                self.assertEqual((abs(first[0]), abs(first[-1])), (16, 23))
        for guard in ((obj+8, 1), (fs+16, 0), (fs+228, player), (child, 0), (child+4, 1),
                      (parent+4, 0x021F2629), (child+16, 3), (child+16, 8), (child+16, 6),
                      (child+8, 1), (child+8, 6), (child+12, 0), (counter, 12), (player+40, 4)):
            draw(2, 0, 20, override=guard)

    def test_alignment_and_overlap(self):
        data = bytearray(b'abcdefgh')
        field.replace(data, 0x1000, 0x1002, b'cd', b'12')
        self.assertEqual(data, b'ab12efgh')
        for where, old, new in ((0x1002, b'cd', b'99'), (0x1001, b'b1', b'99'),
                                (0xffe, b'gh', b'99'), (0x1006, b'gh', b'9')):
            with self.assertRaises(ValueError):
                field.replace(data, 0x1000, where, old, new)

    def test_no_storage_or_model_growth(self):
        self.assertEqual(field.END-field.START, 512)
        with self.assertRaises(ValueError):
            field.pack_scene(bytes(148063), 109672)
        with patch.object(field, 'blz_comprimi_ottimo', return_value=bytes(109672+412)):
            with self.assertRaises(ValueError):
                field.pack_scene(bytes(148064), 109672)

    def test_only_verified_interiors_with_the_plus_preset(self):
        import struct
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC,
                                       UC_ARM_REG_LR, UC_ARM_REG_SP)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        code, entries = field.assemble(None)
        cpu.mem_write(field.START, code)
        pos, stack, stop = 0x02200000, 0x02300000, 0x02310000
        for room in range(540):
            for view in (0, 4, 11, 12):
                block = struct.pack('<I102xB', room, view)
                cpu.mem_write(pos, block)
                for reg, value in ((UC_ARM_REG_R0, pos), (UC_ARM_REG_R1, 23),
                                   (UC_ARM_REG_SP, stack), (UC_ARM_REG_LR, stop+1)):
                    cpu.reg_write(reg, value)
                cpu.emu_start(entries['indoor'], stop, count=20)
                expected = 4 if view == 11 and room in (200, 202) else view
                if view == 11 and room in (222, 223):
                    expected = 0
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), expected, (room, view))
                self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), stop)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R1), 23)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_SP), stack)
                self.assertEqual(cpu.mem_read(pos, len(block)), block)
