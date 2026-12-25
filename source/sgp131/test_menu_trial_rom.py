"""Class B. Compare native 1.3.5 callers and the composed trial in memory.

Use the actual ARM9 seek routine and real directory entries. Simulate only
opening, reading and allocating. No save, persistent ROM or DS runtime.
"""
import os
from pathlib import Path
import struct
import tempfile
import unittest

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1, UC_ARM_REG_R2 as R2,
                               UC_ARM_REG_R3 as R3, UC_ARM_REG_LR as LR, UC_ARM_REG_PC as PC,
                               UC_ARM_REG_SP as SP)

from . import field_atmosphere, menu_reads, menu_trial, release_134, ui_verify, update
from .test_bag_battle import Machine, SOURCE, STACK


INPUTS = os.environ.get('SGP_TRIAL_ROM_DIR')
CURRENT = os.environ.get('SGP_SUCCESSOR_ROM_DIR')
INIT, OPEN, READ, ALLOC = 0x020D7F98, 0x020D8278, 0x020D83CC, 0x0201AA8C
HANDLE, OUTPUT = 0x02200000, 0x02210000


@unittest.skipUnless(INPUTS, 'set SGP_TRIAL_ROM_DIR for the measured 1.3.5 inputs')
class ReaderComparison(Machine):
    def service(self, cpu, pc, width, user):
        a,b,n = (cpu.reg_read(reg) for reg in (R0,R1,R2))
        if pc == INIT:
            cpu.mem_write(a, bytes(72))
            result = 0
        elif pc == OPEN:
            self.assertEqual(b, 0x0210F1F0 - self.arc*8)
            self.put(a+32, self.arc+129, self.lo, self.hi, self.lo)
            result = 1
        elif pc == ALLOC:
            self.assertEqual(b, 84)
            result = HANDLE
        else:
            pos = self.word(a+44)
            self.assertTrue(self.lo <= pos < pos+n <= self.hi)
            cpu.mem_write(b, self.view.chunk(pos,n))
            self.put(a+44, pos+n)
            self.reads.append((pos,n))
            result = n
        cpu.reg_write(R0,result)
        for reg in (R1,R2,R3):
            cpu.reg_write(reg,0xdeadbeef)
        cpu.reg_write(PC,cpu.reg_read(LR))

    def word(self, address):
        return int.from_bytes(self.m.mem_read(address,4),'little')

    def observe(self, data, accelerated):
        # A fresh CPU also discards any previously translated Thumb blocks.
        self.setUp()
        view = self.view = ui_verify.Image(data)
        for base, at, size in view.mapped:
            if 0x02000000 <= base < 0x02400000:
                self.m.mem_write(base, view.chunk(at, size))
        for service in (INIT,OPEN,READ,ALLOC):
            self.m.hook_add(UC_HOOK_CODE,self.service,begin=service,end=service)
        results = []
        for arc in menu_reads.ARCHIVES:
            self.arc = arc
            self.lo,self.hi = view.files[129+arc]
            gmif,pairs = menu_reads.directory(view.file(129+arc))
            self.reads = []
            self.assertEqual(self.call(0x02007688,arc,1),HANDLE)
            self.assertEqual(len(self.reads),0 if accelerated else 4)
            self.assertEqual(self.word(HANDLE+44),self.lo+36+8*len(pairs))
            self.assertEqual(self.m.mem_read(HANDLE+72,10),struct.pack('<IIH',16,gmif,len(pairs)))
            for index in (0,len(pairs)//2,len(pairs)-1):
                start, end = pairs[index]
                if not end-start:
                    continue
                self.reads.clear()
                size = self.call(0x020075BC,arc,index)
                self.assertEqual(size,end-start)
                self.assertEqual(self.call(0x020077E8,HANDLE,index),size)
                self.assertEqual(self.word(HANDLE+44),self.lo+36+8*index)
                self.call(0x0200778C,HANDLE,index,OUTPUT)
                pos = self.lo+gmif+8+start
                self.assertEqual(self.word(HANDLE+44),pos+size)
                self.assertEqual(self.m.mem_read(OUTPUT,size),view.chunk(pos,size))
                if accelerated and arc in (103,108):
                    self.assertEqual(self.reads,[(pos,size)])
                results.append((arc,index,size,self.word(HANDLE+44)))
            if arc == 16:
                self.reads.clear()
                glyph = gmif + 8 + pairs[0][0] + 16
                for index in (1,1,2,1):
                    pos = glyph+64*index
                    self.m.mem_write(OUTPUT,b'?'*64)
                    for reg,value in ((R0,HANDLE),(R1,pos),(R2,64),(R3,OUTPUT),(SP,STACK)):
                        self.m.reg_write(reg,value)
                    self.m.emu_start(0x0202612D,0x02026130,count=500)
                    self.assertEqual((self.m.reg_read(PC),self.m.reg_read(SP)),(0x02026130,STACK))
                    self.assertEqual(self.m.mem_read(OUTPUT,64),view.chunk(self.lo+pos,64))
                    self.assertEqual(self.word(HANDLE+44),self.lo+pos+64)
                self.assertEqual(len(self.reads),2 if accelerated else 4)
        del self.view
        return results

    def rearrange(self, accelerated, *, insertion=False):
        # Compare actual before/after bytes, including stale zero-quantity IDs.
        outputs = []
        comparisons = 0

        def compare(cpu,pc,width,user):
            nonlocal comparisons
            comparisons += 1

        # Count entries to each native inner loop, independently of timing.
        for pc in (0x020785C2,0x0207860E):
            self.m.hook_add(UC_HOOK_CODE,compare,begin=pc,end=pc)
        for site,count in ((0x02078474,252),(0x020784A8,42),(0x020783D6,66),(0x020783D6,102)):
            full = count*(count-1)//2
            sorting = site == 0x020783D6
            cases = [([(35,2),(17,1),(17,3)],3 if sorting else 0),
                     ([(35,2),(0,0),(17,1)],full if sorting else 0),
                     # The new compact path preserves one residual ID at the end.
                     ([(1,0),(4,2),(7,1)],0 if insertion and not sorting else full),
                     # Two residual IDs still need the native sequence of swaps.
                     ([(1,0),(4,2),(7,0)],full)]
            if sorting:
                # Last stack belongs at the front. Observe the original inner loop.
                cases.append(([(i, 1) for i in range(2, count+1)]+[(1, 37)],
                              0 if insertion else full))
            for stub,fast in cases:
                data = b''.join(struct.pack('<HH',*s) for s in stub).ljust(count*4,b'\0')
                self.m.mem_write(OUTPUT-4,b'LEFT'+data+b'RITE')
                for reg,value in ((R0,OUTPUT),(R1,count),(SP,STACK)):
                    self.m.reg_write(reg,value)
                comparisons = 0
                self.m.emu_start(site|1,site+4,count=2000000)
                self.assertEqual((self.m.reg_read(PC),self.m.reg_read(SP)),(site+4,STACK))
                self.assertEqual(comparisons, fast if accelerated else full)
                result = bytes(self.m.mem_read(OUTPUT-4,len(data)+8))
                self.assertEqual((result[:4],result[-4:]),(b'LEFT',b'RITE'))
                outputs.append(result)
        return outputs

    def test_composed_callers_in_each_language(self):
        for language in menu_trial.references():
            with self.subTest(language=language), tempfile.TemporaryDirectory() as work:
                source = (SOURCE.parent / INPUTS / (language+'.nds')).read_bytes()
                trial, receipt = menu_trial.compose(source,language,menu_trial.FEATURES,Path(work))
                self.assertEqual(len(receipt['edits']),18)
                original = self.observe(source,False), self.rearrange(False)
                self.assertEqual(original,(self.observe(trial,True),self.rearrange(True)))
                del source, trial

    @unittest.skipUnless(CURRENT, 'set SGP_SUCCESSOR_ROM_DIR for the normal build')
    def test_normal_build_preserves_results_and_skips_quadratic_insertion(self):
        for language, target in menu_trial.references().items():
            with self.subTest(language=language):
                name = language+'.nds'
                before = (SOURCE.parent / INPUTS / name).read_bytes()
                menu_trial.authenticate(before, target)
                expected = self.observe(before, False), self.rearrange(False)
                del before
                after = (SOURCE.parent / CURRENT / name).read_bytes()
                pin = release_134._authenticate(after, language, update.VERSION)
                self.assertNotEqual(pin, target['sha256'])
                field_atmosphere.verify(ui_verify.Image(after))
                self.assertEqual(expected, (self.observe(after, True),
                                            self.rearrange(True, insertion=True)))
                del after
