"""Synthetic NARC and Thumb checks for the optional timing comparison."""
from pathlib import Path
import struct
import tempfile
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1, UC_ARM_REG_R2 as R2,
                               UC_ARM_REG_R3 as R3, UC_ARM_REG_R4 as R4, UC_ARM_REG_R5 as R5,
                               UC_ARM_REG_R6 as R6, UC_ARM_REG_R7 as R7, UC_ARM_REG_PC as PC,
                               UC_ARM_REG_SP as SP, UC_ARM_REG_LR as LR)

from . import menu_reads as m


def archive(count, padding=16):
    size = 12 + count*8
    gmif = 16 + size + padding
    raw = bytearray(gmif+8+count*24)
    struct.pack_into('<4sHHIHH4sIHH', raw, 0, b'NARC', 0xfffe, 0x100, len(raw),
                     16, 3, b'BTAF', size, count, 0)
    for i in range(count):
        struct.pack_into('<II', raw, 28+8*i, 24*i, 24*(i+1))
    struct.pack_into('<4sI', raw, 16+size, b'BTNF', padding)
    struct.pack_into('<4sI', raw, gmif, b'GMIF', len(raw)-gmif)
    return raw


class DirectoryTests(unittest.TestCase):
    def test_localized_header_padding_is_not_a_global_constant(self):
        for size in (16,20):
            gmif, pairs = m.directory(archive(169,size))
            self.assertEqual((gmif-44)//8, 169)
            self.assertEqual(gmif, 28+169*8+size)
            self.assertEqual(m.boundaries(pairs), struct.pack('<170H', *range(0,1020,6)))

    def test_unknown_header_or_impossible_member_is_rejected(self):
        for where in (0,8,12,16,20,24,32,28+169*8):
            raw = archive(169)
            raw[where] ^= 0x80
            # A member ending at 152 is still in the file but overlaps the next one.
            with self.subTest(where=where), self.assertRaises(ValueError):
                m.directory(raw)
        for pairs in ([(0,1)],[(0,4),(8,12)],[(0,262144)],[(4,8)]):
            with self.assertRaises(ValueError):
                m.boundaries(pairs)


FILE, DEST, STACK, STOP = 0x02200000, 0x02210000, 0x02220000, 0x02230000
TOP = 0x0114d600
SEEK, READ, NATIVE_GLYPH, NATIVE_PAIR = 0x020d83dc, 0x020d83cc, 0x0200787c, 0x020074a0


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.code, cls.entries = m.compile_readers(Path(d))

    def setUp(self):
        self.cpu = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.mem_map(0x02000000,0x400000)
        u.mem_write(m.START,self.code)
        u.mem_write(m.FONTS,struct.pack('<II',TOP,TOP+0x32000))
        self.handle(145)
        self.log = []
        self.failure = None
        self.cursor = 0

        def io(cpu, pc, width, user):
            if pc not in (SEEK,READ,NATIVE_GLYPH,NATIVE_PAIR):
                return
            a,b,n = [cpu.reg_read(r) for r in (R0,R1,R2)]
            self.assertEqual(a,FILE)
            self.log.append(pc)
            if pc in (NATIVE_GLYPH,NATIVE_PAIR):
                cpu.emu_stop()
                return
            fail = self.failure==pc
            if fail:
                self.failure=None
            if pc==SEEK:
                self.assertEqual(n,0)
                if not fail:
                    self.cursor=b
                value=int(not fail)
            else:
                value=n-1 if fail else n
                cpu.mem_write(b,self.pixels(self.cursor)[:value])
                self.cursor+=value
            cpu.reg_write(R0,value)
            for reg in (R1,R2,R3):
                cpu.reg_write(reg,0xdeadbeef)
            cpu.reg_write(PC,cpu.reg_read(LR))
        u.hook_add(UC_HOOK_CODE,io)

    def handle(self, file_id):
        self.cpu.mem_write(FILE+32,struct.pack('<4I',file_id,TOP,TOP+0x32000,TOP))

    @staticmethod
    def pixels(pos):
        return struct.pack('<I',pos)*16

    def call(self,key,regs,stop=STOP):
        u=self.cpu
        u.reg_write(SP,STACK)
        u.reg_write(LR,STOP|1)
        for k,v in regs.items():
            u.reg_write(k,v)
        u.emu_start(self.entries[key]|1,stop,count=500)
        self.assertEqual(u.reg_read(SP),STACK)
        return u.reg_read(PC)

    def glyph(self, pos, size=64, dest=DEST):
        u=self.cpu
        u.mem_write(DEST-4,b'G'*72)
        regs={R0:FILE,R1:pos,R2:size,R3:dest,R4:4,R5:5,R6:6,R7:7}
        pc=self.call('glyph',regs)
        self.assertEqual([u.reg_read(k)for k in (R4,R5,R6,R7)],[4,5,6,7])
        if pc==STOP:
            self.assertEqual(self.cursor,pos+64)
            self.assertEqual(bytes(u.mem_read(DEST-4,72)),b'G'*4+self.pixels(pos)+b'G'*4)
        else:
            self.assertEqual(pc,NATIVE_GLYPH)
            self.assertEqual([u.reg_read(k)for k in (R0,R1,R2,R3)],[FILE,pos,size,dest])
        return pc

    def test_hit_keeps_the_file_position_and_uses_the_caller_buffer(self):
        self.assertEqual(self.glyph(160),STOP)
        self.cursor=4096
        self.assertEqual(self.glyph(160),STOP)
        self.assertEqual(self.log,[SEEK,READ,SEEK])
        self.assertEqual(self.glyph(160+0x8150),STOP)
        self.assertEqual(self.log.count(READ),2)

    def test_collisions_never_substitute_another_character(self):
        for i in range(32):
            self.assertEqual(self.glyph(160+64*i),STOP)
        for i in reversed(range(32)):
            self.assertEqual(self.glyph(160+64*i),STOP)

    def test_busy_line_is_local_and_cached_bytes_require_original_file_span(self):
        u = self.cpu
        # At offsets 160 and 160+17*64 the direct-mapped index is 2.
        # Simulate another reader in the middle of copying this line.
        pos = 160
        conflict = pos+17*64
        line = m.CACHE+2*68
        busy = b'\xff'*4+b'?'*64
        u.mem_write(line, busy)
        for request in (pos, conflict):
            self.assertEqual(self.glyph(request), NATIVE_GLYPH)
            self.assertEqual(self.glyph(pos+64), STOP)
            self.assertEqual(u.mem_read(line, 68), busy)
        self.assertEqual(self.log, [NATIVE_GLYPH, SEEK, READ, NATIVE_GLYPH, SEEK])

        u.mem_write(line, struct.pack('<I', pos)+self.pixels(pos))
        self.assertEqual(self.glyph(pos), STOP)
        for field in (36, 40):
            self.handle(145)
            u.mem_write(FILE+field, struct.pack('<I', TOP+8))
            self.assertEqual(self.glyph(pos), NATIVE_GLYPH)
        self.handle(145)
        self.assertEqual(self.glyph(conflict), STOP)
        self.assertEqual(self.glyph(pos), STOP)
        self.assertEqual(self.log[-7:], [SEEK, NATIVE_GLYPH, NATIVE_GLYPH, SEEK, READ, SEEK, READ])

    def test_no_partial_or_reentrant_publication(self):
        for error in (SEEK,READ):
            self.failure=error
            pos=160 if error==SEEK else 224
            self.assertEqual(self.glyph(pos),NATIVE_GLYPH)
            self.assertEqual(self.glyph(pos),STOP)
            self.assertEqual(self.log[-2:],[SEEK,READ])
        self.failure=SEEK
        self.assertEqual(self.glyph(160),NATIVE_GLYPH)
        self.assertEqual(self.glyph(160),STOP)
        self.assertEqual(self.log[-2:],[SEEK,READ])
        u=self.cpu
        u.mem_write(m.CACHE,b'\xff'*m.CACHE_BYTES)
        self.assertEqual(self.glyph(160),NATIVE_GLYPH)
        self.assertEqual(bytes(u.mem_read(m.CACHE,m.CACHE_BYTES)),b'\xff'*m.CACHE_BYTES)

    def test_foreign_font_handle_alignment_and_width_use_original(self):
        for pos,size,dest in [(0,64,DEST),(0x31fc1,64,DEST),(160,32,DEST),(160,64,DEST+1)]:
            self.assertEqual(self.glyph(pos,size,dest),NATIVE_GLYPH)
        self.handle(146)
        self.assertEqual(self.glyph(160),NATIVE_GLYPH)
        self.assertNotIn(READ,self.log)

    def prepare(self,arc,count,pad):
        gmif,pairs=m.directory(archive(count,pad))
        u=self.cpu
        u.mem_write(m.TABLE+2*arc,struct.pack('<H',gmif))
        if arc==103:
            u.mem_write(m.PAIRS,m.boundaries(pairs))
        self.handle(129+arc)
        u.mem_write(FILE+72,struct.pack('<IIH',16,gmif,count))
        return gmif

    def test_directory_keeps_end_first_on_stack_and_preserves_bounds_check(self):
        for arc,count,pad in [(103,169,16),(108,222,16),(68,124,20)]:
            gmif=self.prepare(arc,count,pad)
            self.cpu.mem_write(STACK+56,struct.pack('<I',129+arc))
            regs={R4:0x0210f1f0-8*arc,R5:count-1,R7:STOP|1}
            expected=STOP if arc!=68 else 0x02007378
            self.assertEqual(self.call('lookup',regs,expected),expected)
            self.assertEqual(self.cpu.reg_read(R6),gmif)
            if expected==STOP:
                self.assertEqual(self.cpu.reg_read(R2),gmif)
                self.assertEqual(bytes(self.cpu.mem_read(STACK+12,8)),struct.pack('<II',24*count,24*(count-1)))
            for invalid in (count,0xffffffff):
                regs[R5]=invalid
                self.assertEqual(self.call('lookup',regs,0x02007438),0x02007438)
            regs.update({R4:0x0210f1f1-8*arc,R5:0})
            self.assertEqual(self.call('lookup',regs,0x02007438),0x02007438)

    def test_new_handle_keeps_header_fields_and_native_final_seek(self):
        u=self.cpu
        for pad in (16,20):
            gmif=self.prepare(15,95,pad)
            u.mem_write(FILE+72,b'G'*12)
            self.assertEqual(self.call('opened',{R0:1,R4:FILE,R5:15},0x02007704),0x02007704)
            self.assertEqual(self.cursor,36+95*8)
            self.assertEqual(bytes(u.mem_read(FILE+72,12)),struct.pack('<IIH',16,gmif,95)+b'GG')
        for status,number,error in [(1,15,SEEK),(0,15,None),(1,164,None),(1,0,None)]:
            self.failure=error
            self.assertEqual(self.call('opened',{R0:status,R4:FILE,R5:number},0x020076b0),0x020076b0)
            self.assertEqual((u.reg_read(R0),u.reg_read(R1)),(FILE,12))

    def test_open_member_uses_original_order_and_seeks_past_pair(self):
        for arc,n in [(103,169),(108,222)]:
            self.prepare(arc,n,16)
            for member in (0,n//2,n-1):
                regs={R0:FILE,R1:STACK,R2:8,R4:member,R5:FILE}
                self.cpu.mem_write(FILE+44,struct.pack('<I',TOP+28+member*8))
                self.assertEqual(self.call('pair',regs),STOP)
                self.assertEqual(self.cursor,36+member*8)
                self.assertEqual(bytes(self.cpu.mem_read(STACK,8)),struct.pack('<II',24*member,24*(member+1)))
                self.failure=SEEK
                self.assertEqual(self.call('pair',regs),NATIVE_PAIR)
                self.assertEqual([self.cpu.reg_read(k)for k in (R0,R1,R2)],[FILE,STACK,8])
                self.cpu.mem_write(FILE+44,struct.pack('<I',TOP))
                self.assertEqual(self.call('pair',regs),NATIVE_PAIR)
            regs[R4]=n
            self.assertEqual(self.call('pair',regs),NATIVE_PAIR)
