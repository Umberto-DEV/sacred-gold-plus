"""Call the installed Thumb modules on an isolated ARM946 with synthetic data.

The Summary manager, IRQ functions, heap, font glyphs, map transfer, audio
and NARC member are test doubles. No game or saved data is loaded.
"""
from pathlib import Path
import struct
import unittest
import zlib

from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (UC_CPU_ARM_946, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_SP)

from . import (CHECKS, HOOK, HOST, PAINT, STATE, TEXT, apply, bl_thumb,
               first_palette, hooks, modules, ui_verify)

SYS, HEAP_INFO, FONT_PTR = 0x021D110C, 0x021D1584, 0x0211188C
SAVE, OWNER = 0x02200000, 0x021D2228
OPTIONS, CONTEXT, ARGS = SAVE+0x110, 0x02240000, 0x02242000
STEP, BG, GRID = 0x02243000, 0x02244000, 0x02245000
FONT, GLYPH, DESC = 0x02246000, 0x02247000, 0x02248000
HEAP, BUFFER, SP, STOP = 0x02280000, 0x02281000, 0x023F8000, 0x023FFFF0
PAL, VRAM, GPU, DISP = 0x05000400, 0x06210000, 0x0620F800, 0x04001000
FRAMES = [bytes((i*3+j*5) % 251 for j in range(608)) for i in range(20)]
CRC = struct.pack('<20I', *(zlib.crc32(f) for f in FRAMES))
THEME = struct.pack('<31Hxx', *sum(first_palette.THEMES, ()), *first_palette.COLORS)


def bank():
    return (struct.pack('<24H', *range(96,192,4)) + struct.pack('<24H', *([6]*24)) +
            b''.join(struct.pack('<HH', i+1, 0xffff) for i in range(24)))


class Machine:
    def __init__(self, linked, frame=19, theme=4):
        body, self.entries, draw = linked
        self.cpu = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.ctl_set_cpu_model(UC_CPU_ARM_946)
        for start, n in ((0x01ff8000,0x8000),(0x02000000,0x400000),(0x04000000,0x2000),
                         (0x05000000,0x1000),(0x06200000,0x20000)):
            u.mem_map(start,n)
        u.hook_add(UC_HOOK_CODE, self.native, begin=0x02000000, end=0x02100000)
        for start, data in ((HOST,body),(PAINT,draw),(CHECKS,CRC),(TEXT,bank()),(0x023d7ac0,THEME)):
            u.mem_write(start,data)
        for addr, value in ((OWNER,SAVE),(SAVE+0x2305c,0xde4),(SAVE+0x2302c,0x100),
                            (SYS,0x020885dd),(SYS+4,CONTEXT),(STEP,2),(CONTEXT,BG),
                            (CONTEXT+0x22c,ARGS),(ARGS+4,OPTIONS),(FONT_PTR,FONT),
                            (FONT+0x9c,DESC),(DESC+4,0x02026069),(DISP,0x11f00),
                            (0x04000240,0x82848381),(0x04000244,0x008b8382),
                            (0x04000248,0x8280),(DISP+8,0x1f10),(BG,19),(BG+0xb8,GRID),
                            (BG+0xbc,2048),(BG+0xcc,0x20000100),(HEAP_INFO,HEAP-0x100),
                            (HEAP_INFO+16,HEAP-0x200),(HEAP_INFO+20,20),(HEAP_INFO+24,0x00010002),
                            (HEAP-0x100,HEAP),(HEAP,0x45585048),(HEAP+0x18,HEAP+0x1000),
                            (HEAP+0x1c,HEAP+0x20000),(BUFFER-4,0xc001cafe),(BUFFER+22528,0x1a2b3c4d)):
            self.put(addr,value)
        self.put(CONTEXT+0x7bc,1,1)
        self.put(OPTIONS,(frame<<10)|0x103,2)
        self.put(OPTIONS+2,0xc960+theme if theme else 0,2)
        for address,n in ((PAL,512),(VRAM,16384),(FONT,132),(DESC+20,64),
                          (0x021d1f6e,6),(0x021d1f94,512),(GRID,512),(GPU,512)):
            u.mem_write(address,bytes((i+73) % 256 for i in range(n)))
        self.events = []
        self.sounds = []
        self.lines = []
        self.frames = []
        self.no_heap = self.damage = self.irq = False
        self.buffers = 0
        self.saved = self.snapshot()

    def get(self,address,n=4):
        return int.from_bytes(self.cpu.mem_read(address,n),'little')

    def put(self,address,value,n=4):
        self.cpu.mem_write(address,value.to_bytes(n,'little'))

    def snapshot(self):
        return tuple(bytes(self.cpu.mem_read(address,n)) for address,n in
                     ((GRID,2048),(GPU,2048),(PAL,512),(VRAM,16384),
                      (FONT,188),(DESC,128),(0x021d1f6e,6),(0x021d1f94,512),(OPTIONS,4)))

    def native(self,u,pc,size,_):
        a,b,c,d,sp = (u.reg_read(r) for r in
                      (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP))
        result = 0
        if pc == 0x020d3a38:
            assert not self.irq
            self.irq = True
            result = 5
        elif pc == 0x020d3a4c:
            assert self.irq and a == 5
            self.irq = False
        elif pc == 0x020b53a0:
            assert self.irq and (a,b,c) == (HEAP,22528,4) and not self.buffers
            if not self.no_heap:
                result = BUFFER
                self.buffers += 1
        elif pc == 0x020b5530:
            assert self.irq and (a,b) == (HEAP,BUFFER) and self.buffers == 1
            self.buffers -= 1
        elif pc == 0x02007560:
            assert not self.irq and (b,c,self.get(sp)) == (38,51,608)
            index, rem = divmod(d-128,608)
            assert rem == 0 and index in range(20)
            u.mem_write(a,FRAMES[index])
            if self.damage:
                self.put(a+576,self.get(a+576)^1)
            self.frames.append(index)
        elif pc == 0x0200604c:
            assert not self.irq and self.buffers == 1
            self.sounds.append(a)
        elif pc == 0x0202036c:
            assert max(a,b,c) < 16
            u.mem_write(0x021d1f94,b'\xa7'*512)
            u.mem_write(0x021d1f6e,b'\xa7'*6)
        elif pc == 0x02002e7c:
            assert a == 0 and 1 <= b <= 24
            self.lines.append(b-1)
            u.mem_write(FONT,b'\xa6'*132)
            u.mem_write(DESC+20,b'\xa5'*64)
            self.put(GLYPH+128,0x1006,2)
            result = GLYPH
        elif pc == 0x0201dacc:
            assert self.get(a) == BG and self.get(a+4,1) == 4 and self.get(a+9,1) == 13
            assert (b,c,d) == (GLYPH,6,16)
            assert self.get(sp)+c <= self.get(a+7,1)*8
            assert self.get(sp+4)+d <= self.get(a+8,1)*8 and not self.get(sp+8)
        elif pc == 0x0200e948:
            assert self.get(a) == BG and (b,c) == (290,15)
            assert u.mem_read(a+4,6) == bytes([4,2,8,27,8,13])
            self.events.append(tuple(self.lines))
            self.lines.clear()
        else:
            raise AssertionError(f'Unexpected call to {pc:x}')
        u.reg_write(UC_ARM_REG_R0,result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    def call(self,key=0,touch=None,*,exit=False,transfer=True,held=0):
        self.put(SYS+0x3c,key)
        self.put(SYS+0x38,key|held)
        self.put(SYS+0x48,key)
        self.put(SYS+0x64,0x10001 if touch else 0)
        if touch:
            self.put(SYS+0x60,touch[0] | touch[1]<<16)
        if self.get(BG+6,2)&16 and transfer:
            self.cpu.mem_write(GPU,bytes(self.cpu.mem_read(GRID,2048)))
            self.put(BG+6,0,2)
        for r,v in ((UC_ARM_REG_SP,SP),(UC_ARM_REG_LR,STOP|1),
                    (UC_ARM_REG_R0,CONTEXT),(UC_ARM_REG_R1,STEP)):
            self.cpu.reg_write(r,v)
        self.lines.clear()
        self.cpu.emu_start(self.entries['guide_cleanup' if exit else 'guide_main'], STOP,count=400000)
        assert self.cpu.reg_read(UC_ARM_REG_SP) == SP
        assert self.cpu.reg_read(UC_ARM_REG_PC) == STOP
        assert (self.get(BUFFER-4),self.get(BUFFER+22528)) == (0xc001cafe,0x1a2b3c4d)
        assert not self.irq and self.get(STATE+56) == 0
        assert self.get(PAL,2) == int.from_bytes(self.saved[2][:2],'little')
        return self.cpu.reg_read(UC_ARM_REG_R0)

    def opened(self,tap=False):
        assert self.call() == 0 and self.snapshot() == self.saved
        assert self.call(**({'touch':(168,144)} if tap else {'key':8})) == 2
        assert self.phase == 1 and self.get(DISP)&0x1f00 == 0
        assert self.call() == 2 and self.phase == 3
        assert self.call(transfer=False) == 2 and self.phase == 3
        assert self.call() == 2 and self.phase == 4 and self.get(DISP)&0x1f00 == 0x100
        assert self.call() == 2 and not self.get(STATE+24)

    @property
    def phase(self):
        return self.get(STATE+16)

    @property
    def panel(self):
        return self.get(STATE+20)

    def closed(self):
        assert self.phase == 5
        for expected in (6,7,0):
            assert self.call() == 2 and self.phase == expected
        assert self.snapshot() == self.saved and self.get(DISP) == 0x11f00
        assert self.get(STATE+4) == self.buffers == 0


class SummaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = modules()

    def test_native_frames_and_colors(self):
        for frame in range(20):
            with self.subTest(frame=frame):
                color = frame % 5
                m = Machine(self.parts,frame,color)
                m.opened(frame%2)
                self.assertEqual(m.frames,[frame])
                self.assertEqual(m.cpu.mem_read(VRAM+290*32,576),FRAMES[frame][:576])
                self.assertEqual(m.cpu.mem_read(PAL+480,32),FRAMES[frame][576:])
                colors=list(first_palette.COLORS)
                colors[4:7]=first_palette.THEMES[color]
                self.assertEqual(m.cpu.mem_read(PAL+416,32),struct.pack('<16H',*colors))
                self.assertEqual(m.call(2),2)
                m.closed()
                self.assertEqual(m.sounds,[1501,2368])

    def test_turn_and_release(self):
        for alternate in (False,True):
            m = Machine(self.parts)
            if alternate:
                m.put(SYS+0x34,3)
            m.opened()
            self.assertEqual(m.events, [(15,21,0,1,2,3)])
            self.assertEqual(m.call(32),2)  # disabled Back
            self.assertEqual(m.call(),2)
            self.assertEqual(m.sounds,[1501])
            for key, page in ((1,1),(32,0),(16,1),(16,2)):
                self.assertEqual(m.call(key),2)
                self.assertEqual((m.phase,m.panel),(2,page))
                for phase in (3,4,4):
                    self.assertEqual(m.call(held=key),2)
                    self.assertEqual((m.phase,m.panel),(phase,page))
                    if phase==3:
                        self.assertEqual(m.lines,[16,18 if page==2 else 17,19])
                self.assertEqual(m.call(held=key),2)
                self.assertEqual(m.get(STATE+24),1)
                self.assertEqual(m.call(),2)
                self.assertEqual(m.get(STATE+24),0)
            self.assertEqual(m.events[-1],(15,23,8,12,13,14) if alternate else (15,23,8,9,10,11))
            self.assertEqual(m.call(1),2)
            m.closed()
            self.assertEqual(m.sounds,[1501,1505,1505,1505,1505,2368])
            self.assertEqual(m.frames,[19])
            self.assertEqual(m.get(STATE+36),1)

    def test_touch_edges(self):
        for x,w,kind in ((16,72,'back'),(96,64,'next'),(176,64,'close')):
            for tap in ((x,156),(x+w-1,179)):
                m = Machine(self.parts)
                m.opened(tap=True)
                if kind=='back':
                    self.assertEqual(m.call(16),2)
                    for phase in (3,4,4):
                        self.assertEqual(m.call(),2)
                        self.assertEqual(m.phase,phase)
                for outside in ((x,155),(x,180),(x-1,160),(x+w,160)):
                    self.assertEqual(m.call(touch=outside),2)
                    self.assertEqual((m.phase,m.panel,m.get(STATE+24)),(4,int(kind=='back'),0))
                self.assertEqual(m.call(touch=tap),2)
                self.assertEqual((m.phase,m.panel),(5 if kind=='close' else 2,int(kind=='next')))
                m.call(exit=True)
                self.assertEqual(m.snapshot(),m.saved)
                self.assertEqual((m.buffers,m.phase),(0,0))

    def test_exit_while_borrowing_tiles(self):
        for turns in (0,1,2,3):
            m=Machine(self.parts)
            m.opened()
            for key in (1,0,0,0)[:turns]:
                self.assertEqual(m.call(key),2)
            m.call(exit=True,transfer=False)
            self.assertEqual(m.snapshot(),m.saved)
            self.assertEqual(m.get(DISP),0x11f00)
            self.assertEqual((m.get(STATE+4),m.get(STATE+8),m.phase,m.buffers),(0,0,0,0))

    def test_acquisition_failure(self):
        for name in ('heap','damaged','map','resource','args'):
            with self.subTest(name=name):
                m=Machine(self.parts)
                self.assertEqual(m.call(),0)
                self.assertEqual(m.call(8),2)
                if name=='heap':
                    m.no_heap=True
                elif name=='damaged':
                    m.damage=True
                elif name=='map':
                    m.put(GPU,1)
                elif name=='resource':
                    m.put(SYS+4,0)
                else:
                    m.put(CONTEXT+0x22c,0xdeadbeef)
                previous=m.snapshot()
                self.assertEqual(m.call(),2)
                self.assertEqual((m.phase,m.buffers,m.get(STATE+40)),(7,0,1))
                self.assertEqual(m.snapshot(),previous)
                self.assertEqual(m.get(DISP),0x11f00)
                self.assertEqual(m.sounds,[])
                self.assertEqual(m.frames,[19] if name=='damaged' else [])
                self.assertEqual(m.call(),2)
                self.assertEqual(m.phase,0)

    def test_silent_ineligible(self):
        for ptr,val,n in ((STEP,4,4),(ARGS+0x12,1,1),(CONTEXT+0x7bc,0,1),
                          (CONTEXT+0x7bf,16,1),(CONTEXT+0x22c,0,4),
                          (CONTEXT+0x22c,ARGS+1,4),(BG,0,4),(SYS,1,4),
                          (DISP+8,0,2),(FONT_PTR,0,4),(GRID+1194,1,2)):
            m=Machine(self.parts)
            m.put(ptr,val,n)
            self.assertEqual(m.call(),0)
            self.assertEqual(m.call(8),0,(hex(ptr),val))
            self.assertEqual(m.call(touch=(247,159)),0)
            self.assertEqual((m.phase,m.sounds,m.frames),(0,[],[]))

    def test_private_or_out_of_range_options(self):
        for a,b,n,expected in ((OPTIONS,0x7c00,2,(0,4)),(OPTIONS+2,0xffff,2,(19,0)),
                               (OWNER,0,4,(19,0)),(ARGS+4,0,4,(0,0)),
                               (SAVE+0x2302c,1,4,(19,0)),(SAVE+0x2305c,0,4,(19,0))):
            m=Machine(self.parts)
            m.put(a,b,n)
            m.saved=m.snapshot()
            m.opened()
            self.assertEqual(m.frames,[expected[0]])
            self.assertEqual(m.cpu.mem_read(PAL+424,6),struct.pack('<3H',*first_palette.THEMES[expected[1]]))
            m.call(2)
            m.closed()

    def test_builder_hooks(self):
        old=bytearray(80)
        for pos in (12,62):
            old[pos:pos+4]=bl_thumb(HOOK+pos,HOST+8)
        out=hooks(old,self.parts[1])
        for pos,name in ((12,'guide_main'),(62,'guide_cleanup')):
            self.assertEqual(ui_verify._branch(HOOK+pos,out[pos:pos+4]),self.parts[1][name]-1)
            bad=bytearray(old)
            bad[pos:pos+4]=bl_thumb(HOOK+pos,PAINT)
            with self.assertRaises(ValueError):
                hooks(bad,self.parts[1])
        self.assertEqual(out[:12]+out[16:62]+out[66:],bytes(72))
        for bad in (old[1:],bytes(80)):
            with self.assertRaises(ValueError):
                hooks(bad,self.parts[1])
        for lang in ('XX','IT'):
            with self.assertRaises(ValueError):
                apply(b'not an approved input',lang,Path('.'))

    def test_title_and_touch_limits(self):
        from . import tips
        for lang in tips.PAGES:
            self.assertEqual(len(tips.lines(lang)),24)
        self.assertEqual(tips.LIMITS[15],8*8-2*5)
        words=list(tips.lines('IT'))
        table={ch:1 for word in words for ch in word}
        words[15]='A'*54
        tips._encode(words,table,bytes([1])*509)
        words[15]+='A'
        with self.assertRaisesRegex(ValueError,'line 15|15 uses'):
            tips._encode(words,table,bytes([1])*509)

    def test_frame_member_rejection(self):
        from . import frames
        files = [b''] * 52
        files[51] = member = bytearray(48448)
        member[:4] = b'UIR2'
        struct.pack_into('<5I', member, 20,20,128,608,576,32)
        for i, raw in enumerate(FRAMES):
            files[i+2] = b'RGCN'+bytes(44)+raw[:576]+bytes(16)
            files[i+26] = b'RLCN'+bytes(36)+raw[576:]+bytes(480)
            at = 128+608*i
            member[at:at+608] = raw
        # The synthetic directory is consistent but has no real asset pin.
        with self.assertRaisesRegex(ValueError,'resources'):
            frames(files)
        for i in range(20):
            for column in (0,575,576,607):
                at = 128+608*i+column
                member[at] ^= 1
                with self.assertRaisesRegex(ValueError,f'frame or palette {i}$'):
                    frames(files)
                member[at] ^= 1
