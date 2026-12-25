"""Scoped routing ABI tests; producer and constructor are declared seams here."""
from test_native_owner import OwnerTests
import struct
import unittest
from unittest.mock import patch
from unicorn.arm_const import *
from sgp12.rom import bl_thumb, sha
from sgp131 import shiny_pending as pending

class RouteTests(OwnerTests):
    def setUp(self):
        self.constructed=[];self.producers=0;self.final_pid=0x12345678;self.ot=0xABCD1234;self.forced=False;self.corrupt_setup=False
        super().setUp()
        self.setup=0x022D0000;self.gen=0x022D1000
        self.put(self.setup+0x1C0,self.save);self.put(self.gen,self.ot)
    def nested_construct(self,species,level):
        context=self.u.context_save()
        for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),(0x022D2000,species,level,32)):self.u.reg_write(reg,value)
        self.u.reg_write(UC_ARM_REG_SP,0x023FD000);self.u.reg_write(UC_ARM_REG_LR,0x023EF001)
        self.u.mem_write(0x023FD000,struct.pack('<4I',1,self.final_pid,0,0))
        self.u.emu_start(self.sym['sgp_shiny_create']|1,0x023EF000,count=100000)
        self.assertEqual(self.u.reg_read(UC_ARM_REG_SP),0x023FD000)
        self.u.context_restore(context)
    def hook(self,u,a,size,_):
        x,y,z,w=[u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        if a==0x023EE100:self.ret(0)
        elif a==0x02247A18:
            self.producers+=1
            if self.corrupt_setup:self.put(self.setup+0x1C0,self.save+4)
            self.nested_construct(x,y);self.ret(0xFFFFFFFF)
        elif a==0x0206DE38:
            self.constructed.append((x,y,z,w,*struct.unpack('<4I',u.mem_read(u.reg_read(UC_ARM_REG_SP),16))));self.ret()
        elif a==0x02028E9C:self.ret(self.save+0x100)
        elif a==0x02028F84:self.ret(self.ot)
        elif a==0x0201FD2C:self.ret(0xCAFEBABE)
        elif a==0x02050724:self.ret(99)
        elif a==0x02247F30:
            self.producers+=1
            if not w:self.nested_construct(y,z)
            self.ret()
        else:super().hook(u,a,size,_)
    def generate(self,method=0,battler=1,perfect=0):
        self.assertIn('sgp_shiny_regular_impl',self.sym,'Scoped native producer hook is not implemented')
        return self.call('sgp_shiny_regular_impl',25,10,battler,perfect,self.gen,0x022D3000,self.setup,method)
    def test_regular_draw_exactly_once_final_ot_and_lowbyte(self):
        self.assertEqual(self.generate(),1);self.assertEqual(self.writes,1)
        args=self.constructed[-1];self.assertEqual(args[6:],(1,self.ot))
        self.assertEqual(args[5]&255,self.final_pid&255);self.assertEqual(args[5]%25,self.final_pid%25)
        self.assertEqual(self.call('sgp_shiny_create',0x022D2000,25,10,32,1,self.final_pid,0,0),0)
        self.assertEqual(self.constructed[-1][5:],(self.final_pid,0,0));self.assertEqual(self.writes,1)
    def test_core_failure_aborts_without_committing_lottery_or_outcome(self):
        self.put(0x023CB100+40,0x023EE101)
        self.assertEqual(self.generate(),0);self.assertEqual(self.writes,0)
        self.assertEqual(len(self.constructed),1)  # disposable native setup content
        self.put(self.setup+0x14,1);self.call('sgp_shiny_outcome',self.setup,self.fs)
        self.assertEqual(self.writes,0)
    def test_outer_abort_adapters_are_required(self):
        for name in ('sgp_shiny_static','sgp_shiny_scent_abort','sgp_shiny_scent_cleanup','sgp_shiny_script'):
            self.assertIn(name,self.sym)
    def test_gen_range_accepts_bounded_dtcm_without_widening_heap_owner(self):
        self.u.mem_map(0x027E0000,0x4000)
        for address,admitted in ((0x027E0000,True),(0x027E3FE4,True),(0x023FFFE4,True),
                                 (0x027E0001,False),(0x027E3FE8,False),(0x023FFFE8,False),
                                 (0x027DFFFC,False),(0x027E4000,False)):
            with self.subTest(gen=hex(address)):
                if 0x027E0000<=address<0x027E4000 or 0x02000000<=address<0x02400000:self.put(address,self.ot)
                old=self.writes;self.gen=address
                self.assertEqual(self.generate(),1)
                self.assertEqual(self.writes-old,int(admitted))
        self.gen=0x027E0100;self.put(self.gen,self.ot)
        self.setup=0x027E1000;self.put(self.setup+0x1C0,self.save)
        old=self.writes;self.assertEqual(self.generate(),1);self.assertEqual(self.writes,old)

    def test_final_constructor_rechecks_setup_owner_before_drawing(self):
        self.corrupt_setup=True
        self.assertEqual(self.generate(),0);self.assertEqual(self.writes,0)
    def test_excluded_scopes_are_exact_pass_through(self):
        for method,battler,perfect,btype in [(5,1,0,0),(0,0,0,0),(0,1,1,0),(0,1,0,2)]:
            self.put(self.setup,btype);self.assertEqual(self.generate(method,battler,perfect),1)
            self.assertEqual(self.constructed[-1][5:],(self.final_pid,0,0))
        self.assertEqual(self.writes,0)
    def test_outcome_consumed_once_and_flee_breaks_without_charge_reset(self):
        self.data=struct.pack('<IHBBB7x',1,25,9,1,1)
        self.assertEqual(self.generate(),1)
        for _ in range(40):self.call('sgp_shiny_step_impl',0,0,self.fs)
        self.put(self.setup+0x14,1)
        self.call('sgp_shiny_outcome',self.setup,self.fs);self.assertEqual(self.data[6],10)
        before=self.writes;self.call('sgp_shiny_outcome',self.setup,self.fs);self.assertEqual(self.writes,before)
        self.generate();self.put(self.setup+0x14,5);self.call('sgp_shiny_outcome',self.setup,self.fs)
        self.assertEqual(self.data[6],0);self.assertEqual(self.snapshot()[1][19],40)
    def test_static_forced_bypasses_and_regular_static_pauses_chain(self):
        self.assertIn('sgp_shiny_static_impl',self.sym,'Static scope is not implemented')
        self.data=struct.pack('<IHBBB7x',1,25,20,1,1)
        self.assertEqual(self.call('sgp_shiny_static_impl',self.fs,25,10,1,self.setup),1)
        self.assertEqual(self.writes,0)
        self.assertEqual(self.call('sgp_shiny_static_impl',self.fs,25,10,0,self.setup),1)
        self.assertEqual(self.writes,1);self.put(self.setup+0x14,1)
        self.call('sgp_shiny_outcome',self.setup,self.fs);self.assertEqual(self.data[6],20)

    def release(self, address):
        # Enter after the original PUSH {r3-r7,lr}. Stop on the first untouched
        # instruction, before the native destructor accesses any party data.
        pc = pending.DELETE + 2
        self.u.mem_write(pc, pending.BRANCH)
        self.u.mem_write(pending.SLOT, pending.CODE)
        stack = 0x023FF000 - 24
        self.u.reg_write(UC_ARM_REG_SP, stack)
        regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7)
        initial = [address, 1, 2, 3, 4, 5, 6, 7]
        for reg, value in zip(regs, initial):
            self.u.reg_write(reg, value)
        self.u.emu_start(pc | 1, pc + 4, count=24)
        self.assertEqual(self.u.reg_read(UC_ARM_REG_PC), pc + 4)
        self.assertEqual(self.u.reg_read(UC_ARM_REG_LR), (pc + 4) | 1)
        self.assertEqual(self.u.reg_read(UC_ARM_REG_SP), stack)
        self.assertEqual([self.u.reg_read(r) for r in regs], [address, 1, 2, 3, 0, 5, address, 7])

    def test_missed_bite_discards_only_its_pending_result(self):
        self.data = struct.pack('<IHBBB7x', 1973, 25, 19, 1, 1)
        for _ in range(40):
            self.call('sgp_shiny_step_impl', 0, 0, self.fs)
        self.assertEqual(self.generate(method=2), 1)
        _, opened = self.snapshot()
        self.u.mem_write(self.draft, opened[:12] + struct.pack('<HBB4B', 25, 1, 0, 0, 0, 0, 0))
        self.assertEqual(self.call('sgp_shiny_apply', self.app, self.draft), 6)  # busy
        after_draw = self.data
        runtime = 0x023CB200
        before = self.u.mem_read(runtime, 768)
        self.assertEqual(struct.unpack_from('<I', before, 680)[0], 1)
        self.assertEqual(struct.unpack_from('<I', before, 700)[0], self.setup)
        self.release(self.setup + 0x400)
        self.assertEqual(self.u.mem_read(runtime, 768), before)
        self.release(self.setup)
        before[680:684] = before[700:704] = bytes(4)
        self.assertEqual(self.u.mem_read(runtime, 768), before)
        # A reused address (e.g. a roamer) cannot settle the abandoned catch.
        self.put(self.setup + 0x14, 4)
        self.call('sgp_shiny_outcome', self.setup, self.fs)
        self.assertEqual(self.call('sgp_shiny_apply', self.app, self.draft), 0)
        self.assertEqual((self.data, self.writes, self.snapshot()[1][19]), (after_draw, 1, 40))
        # A fresh cast at exactly the same address still settles normally.
        self.assertEqual(self.generate(method=2), 1)
        self.call('sgp_shiny_outcome', self.setup, self.fs)
        self.release(self.setup)
        self.assertEqual((self.data[6], self.writes), (20, 3))

    def test_catch_is_an_exact_outcome_not_a_bit_in_either_escape(self):
        for method in range(5):
            for result, chain in ((1, 10), (2, 0), (3, 0), (4, 10), (5, 0), (6, 0)):
                with self.subTest(method=method, result=result):
                    self.data = struct.pack('<IHBBB7x', 1973, 25, 9, 1, 1)
                    self.assertEqual(self.generate(method), 1)
                    self.put(self.setup + 0x14, result)
                    self.assertEqual(self.call('sgp_shiny_outcome', self.setup, self.fs), 99)
                    self.assertEqual(self.data[6], chain)
                    settled = self.data, self.writes
                    self.release(self.setup)
                    self.call('sgp_shiny_outcome', self.setup, self.fs)
                    self.assertEqual((self.data, self.writes), settled)

    def test_static_uses_base_odds_even_for_target_and_forced_event_keeps_its_draw(self):
        # State 1973 produces upper word 46. Pro uses 16 for a static, 64
        # for the same species in an ordinary battle after 20 successes.
        saved = struct.pack('<IHBBB7x', 1973, 25, 20, 1, 1)
        self.data = saved
        self.assertEqual(self.call('sgp_shiny_static_impl', self.fs, 25, 10, 1, self.setup), 1)
        self.assertEqual((self.data, self.writes), (saved, 0))
        for scripted in (True, False):
            self.data = saved
            if scripted:
                self.assertEqual(self.call('sgp_shiny_static_impl', self.fs, 25, 10, 0, self.setup), 1)
            else:
                self.assertEqual(self.generate(), 1)
            self.assertEqual(struct.unpack_from('<I', self.data)[0], 3044752)
            pid = self.constructed[-1][5]
            xor = (pid >> 16) ^ (pid & 65535) ^ (self.ot >> 16) ^ (self.ot & 65535)
            self.assertTrue(xor >= 255 if scripted else xor < 8)
            self.put(self.setup + 0x14, 4)
            self.call('sgp_shiny_outcome', self.setup, self.fs)
            self.assertEqual(self.data[6], 20 if scripted else 21)


class PendingInstallTests(unittest.TestCase):
    def test_guarded_roundtrip_rejects_foreign_and_already_installed_bytes(self):
        class Image:
            data = bytearray(0x400000)

            def offset(self, address, size):
                return address - 0x02000000

            def arm(self, address, size):
                i = self.offset(address, size)
                return bytes(self.data[i:i+size])

            def put(self, address, data):
                i = self.offset(address, len(data))
                self.data[i:i+len(data)] = data

        image = Image()
        image.put(pending.DELETE, bytes.fromhex('f8b5 061c 0024 351c'))
        image.put(0x02050C8E, bl_thumb(0x02050C8E, 0x023C9BB8))
        image.put(0x023C97C4, bl_thumb(0x023C97C4, 0x023C9508))
        native = sha(image.arm(0x023C9100, 8192))
        image.put(0x023C97C4, bl_thumb(0x023C97C4, 0x023D2E54))
        with patch.object(pending, 'DELETE_SHA', sha(image.arm(pending.DELETE, 32))), \
                patch.object(pending, 'NATIVE_SHA', native):
            for address in (pending.DELETE, pending.DELETE+31, pending.SLOT, 0x023C97C4, 0x02050C8E):
                i = image.offset(address, 1)
                image.data[i] ^= 1
                with self.assertRaises(ValueError):
                    pending.edits(image)
                image.data[i] ^= 1
            edits = pending.edits(image)
            self.assertEqual([(i, len(blob)) for _, i, blob in edits], [(0x51BFA, 4), (0x3CB0E0, 32)])
            for _, i, blob in edits:
                image.data[i:i+len(blob)] = blob
            pending.verify(image)
            with self.assertRaises(ValueError):
                pending.edits(image)
            for _, i, blob in edits:
                for j in range(i, i + len(blob)):
                    image.data[j] ^= 1
                    with self.assertRaises(ValueError):
                        pending.verify(image)
                    image.data[j] ^= 1

if __name__=='__main__':
    unittest.main()
