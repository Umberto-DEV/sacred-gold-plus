"""Finite Scene behavior; synthetic native services remain explicit seams."""
import os
import tempfile
import unittest
from scene_bench import *

class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='scene-a-');cls.addClassCleanup(cls.temp.cleanup)
        cls.compiled,cls.receipt=compile_scene(Path(cls.temp.name),scaffold=os.environ.get('SGP_UI_SCENE_RED')=='1')
    def test_execution_wait_preserves_context_token_and_step(self):
        b=SceneBench(self.compiled);b.put(IME,0)
        before=bytes(b.u.mem_read(b.context,64)),bytes(b.u.mem_read(b.heap,92)),b.get(STEP)
        self.assertEqual(b.scene(),SCENE_MORE)
        self.assertEqual((bytes(b.u.mem_read(b.context,64)),bytes(b.u.mem_read(b.heap,92)),b.get(STEP)),before)
    def test_invalid_context_never_claims_successful_exit(self):
        b=SceneBench(self.compiled);b.put(b.context,0x31435355)
        self.assertEqual(b.scene('exit'),SCENE_HOLD)
        self.assertEqual(b.get(b.context+28),0)
    def test_return_from_dialog_or_selector_preserves_scrolled_list(self):
        import render_bench as render
        code,symbols=self.compiled
        # Use the synthetic catalogue with the real Thumb scene at its linked address.
        b=render.RenderBench((bytes(CODE-render.CODE)+code,symbols))
        app,context=render.STATE,render.REQ
        model=app+1436
        b.put(app+48,context);b.put(context+4,1);b.put(app+1164,render.POOL)
        b.u.mem_write(model+len(bytes(b.s)),bytes(b.u.mem_read(render.CAT,28)))
        b.allowed=[(app,app+6208),(render.POOL,render.POOL+256)]
        def build(view,row):
            b.s.view=view;b.s.row=row
            b.u.mem_write(model,bytes(b.s))
            self.assertEqual(b.call('sc_build',app),1)
            return b.get(app+6192),b.get(app+6196)
        self.assertEqual(build(0,11),(9,0))
        self.assertEqual(build(0,6),(8,0))
        for view in (2,4,5):
            self.assertEqual(build(view,6),(8,0))
            self.assertEqual(build(0,6),(8,0))
        self.assertEqual(build(0,5),(6,0))
        b.s.selector_row=5;b.s.selector_cursor=b.s.selector_pending=19
        self.assertEqual(build(1,5),(6,14))
        self.assertEqual(build(0,5),(6,14))
    def test_full_image_has_required_real_callbacks_and_final_gate(self):
        code,symbols=self.compiled
        self.assertLessEqual(len(code),65536)
        for name in ('ui_scene_init','ui_scene_main','ui_scene_exit','settings_final_check'):
            self.assertIn(name,symbols);self.assertEqual(symbols[name]&1,1)
        self.assertEqual(self.receipt['undefined'],[])

if __name__=='__main__':unittest.main()
