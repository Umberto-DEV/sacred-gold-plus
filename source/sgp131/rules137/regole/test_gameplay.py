"""Exercise the actual rule handlers with synthetic native callbacks."""
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from sgp12.rom import bl_thumb, bl_decode, sha
from sgp131 import reusable_tm, ui_compile, ui_verify
from ..mn import field_machines as hm
from ..volo import fly
from . import runtime

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ui_compile.SOURCE / 'features'


def host(name, *args):
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / 'test'
        subprocess.run(['clang', '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        ROOT / name, *args, '-o', exe], cwd=work, check=True)
        subprocess.run([exe], cwd=work, check=True)


class Handlers(unittest.TestCase):
    def test_acquisition_stats_and_training(self):
        host('regole/test_game_rules.c', '-I', FEATURES / 'training-native')

    def test_pending_courses_and_tm_count(self):
        training = FEATURES / 'training/sorgenti'
        host('regole/test_runtime.c', '-I', FEATURES / 'training-native',
             training / 'core.c', training / 'clock.c', training / 'journal.c')

    def test_hm_pocket(self):
        bag = FEATURES / 'capacita-borsa/sorgenti'
        host('mn/test_disk.c', '-I', bag, bag / 'core.c')

    def test_permission_helpers_and_revocation(self):
        host('mn/test_host.c')

    def test_bag_and_party_fly(self):
        host('volo/test_host.c')


LEARN, SKIP, SITE, TAKE = 0x0208254C, 0x020825A6, 0x020825B4, 0x02078434
ENTRY = 0x023C8F6D


class Fixture:
    """Synthetic instruction and literal windows, addressed directly."""
    def __init__(self):
        self.raw = bytearray(SITE + 0x24 - TAKE)
        self.write(SKIP, bytes.fromhex('07d1'))
        self.write(SITE, bl_thumb(SITE, TAKE))
        self.write(LEARN + 0x88, (0x654).to_bytes(4, 'little'))

    def write(self, site, data):
        self.raw[site-TAKE:site-TAKE+len(data)] = data

    def arm(self, site, size):
        return bytes(self.raw[site-TAKE:site-TAKE+size])

    def offset(self, site, size):
        return site - TAKE


class LocalEdits(unittest.TestCase):
    def setUp(self):
        self.image = Fixture()
        for guard in (patch.object(reusable_tm, 'PREIMAGE', sha(self.image.arm(LEARN, 0x88))),
                      patch.object(runtime, 'TAKE_HASH', sha(self.image.arm(TAKE, 144)))):
            guard.start()
            self.addCleanup(guard.stop)

    def test_native_hm_branch_and_only_one_call_changed(self):
        image = self.image
        before = bytes(image.raw)
        _, pos, data = runtime.tm_edit(image, ENTRY)
        image.raw[pos:pos+len(data)] = data
        self.assertEqual(image.arm(SKIP, 2), bytes.fromhex('07d1'))
        self.assertEqual(ui_verify._branch(SITE, image.arm(SITE, 4)), ENTRY - 1)
        runtime.verify_tm(image, ENTRY)
        image.write(SITE, bl_thumb(SITE, TAKE))
        self.assertEqual(image.raw, before)

    def test_reject_drift_before_and_after(self):
        # The unconditional TM edit cannot coexist with the toggle.
        old = Fixture()
        for _, pos, data in reusable_tm.edits(old):
            old.raw[pos:pos+len(data)] = data
        self.assertEqual(old.arm(SKIP, 2), bytes.fromhex('07e0'))
        with self.assertRaises(ValueError):
            runtime.tm_edit(old, ENTRY)
        for site in (LEARN, SKIP, SITE, LEARN+0x88, TAKE, TAKE+143):
            with self.subTest(site=hex(site)):
                image = Fixture()
                image.raw[site-TAKE] ^= 1
                with self.assertRaises(ValueError):
                    runtime.tm_edit(image, ENTRY)
                image.write(SITE, bl_thumb(SITE, ENTRY + (2 if site == SITE else 0)))
                with self.assertRaises(ValueError):
                    runtime.verify_tm(image, ENTRY)
        for entry in (0x023C8E20, 0x023C8E21, 0x023CA601):
            with self.assertRaises(ValueError):
                runtime.tm_edit(self.image, entry)

    def test_footprint(self):
        check = runtime.check_tail
        exports = {'rules_ev_guard': 0x023C8E21, 'rules_take': ENTRY}
        check(bytes(0x1a0), exports)
        for length in (0, 0x14c, 0x1a1):
            with self.assertRaises(ValueError):
                check(bytes(length), exports)
        for entry in (0x023C8E20, 0x023C8E21, 0x023C8E22, 0x023CA601):
            with self.assertRaises(ValueError):
                check(bytes(0x1a0), dict(exports, rules_take=entry))


class Installer(unittest.TestCase):
    def test_native_scope(self):
        base=0x021e5900
        data=bytearray(148064)
        calls=((0x021e6bbe,0x023d8040,'hm_descent'),(0x021e7544,0x020542e8,'hm_river'))
        targets={'hm_descent':0x023c8501,'hm_river':0x023c8521}
        for pc,old,_ in calls:
            data[pc-base:pc-base+6]=bl_thumb(pc,old)+bytes.fromhex('ff28')
        for pc,old in ((0x021f252e,0x023d8aec),(0x021f2206,0x023d5e00)):
            data[pc-base:pc-base+4]=bl_thumb(pc,old)
        out=bytearray(hm.patch_scene(bytes(data),targets))
        for pc,_,name in calls:
            lo=pc-base
            self.assertEqual(bl_decode(pc,out[lo:lo+4]),targets[name]-1)
            self.assertEqual(out[lo+4:lo+6],bytes.fromhex('0028'))
            out[lo:lo+6]=data[lo:lo+6]
        self.assertEqual(out,data)
        for pc in (0x021e6bbe,0x021e7548,0x021f252e,0x021f2206):
            with self.subTest(pc=pc):
                broken=bytearray(data)
                broken[pc-base]^=1
                with self.assertRaises(ValueError): hm.patch_scene(bytes(broken),targets)

    def test_bindings(self):
        from types import SimpleNamespace
        symbols = {'check_fly':0x101,'hm_actor':0x103,'hm_release':0x105,'hm_banner_ready':0x107}
        hm = SimpleNamespace(START=0x100,CODE_END=0x120,LINKED=('test',symbols))
        ptr = struct.unpack('<13I',fly.bindings(hm))
        self.assertEqual(ptr[:4],tuple(symbols.values()))
        self.assertEqual((ptr[4],ptr[7],ptr[12]),(0x0203cfc1,0x02067c31,0x021fc3ed))
        for idx,site,call in ((5,0x020680c6,'d6f7f3fc'),(6,0x0203d79a,'00f0d9fe'),
                              (8,0x02067ca0,'9ef162f8'),(9,0x02067da6,'d3f7d3fe'),
                              (10,0x021ea854,'7cf66cf8'),(11,fly.SITE,'00f00df8')):
            self.assertEqual(bl_thumb(site,ptr[idx]),bytes.fromhex(call))
        for invalid in (0x100,0x103,0x121,None):
            symbols['hm_banner_ready']=invalid
            with self.assertRaises(ValueError):
                fly.bindings(hm)

    def test_destination(self):
        rows = [struct.pack('<HHBBHHI',x,x+1,x,0xff,0x0802,0,0x11) for x in range(26)]
        rows.append(struct.pack('<HHBBHHI', 20, 30, 33, 255, 0x071C, 0, 0x21))
        self.assertEqual(fly.points(b''.join(rows))[-6:],bytes([30,0,33,28,7,33]))
        for pos,wrong in ((4,38),(10,0),(7,255)):
            data=bytearray(b''.join(rows))
            data[pos]=wrong
            with self.assertRaises(ValueError):
                fly.points(bytes(data))
        with self.assertRaises(ValueError):
            fly.points(b''.join(rows[:-1]))


if __name__ == '__main__':
    unittest.main()
