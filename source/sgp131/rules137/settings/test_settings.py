from pathlib import Path
import tempfile,subprocess
import unittest
from .variant import controller, owner_test, owners, local

D=Path(__file__).resolve().parent
from .variant import UI as S

def run(src):
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'host'
        subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-I',S,'-I',D,
                        '-x','c','-','-o',exe],input=src,text=True,check=True)
        r=subprocess.run([exe],text=True,capture_output=True)
        if r.returncode:raise AssertionError(r.stderr or r.returncode)
        return r.stdout

class Controller(unittest.TestCase):
    def test_geometry_source(self):
        from . import geometry
        self.assertIsNone(geometry.check(None))

    def test_acquire(self):
        from .variant import scene_source
        body = scene_source(['ui-native/scene.c'], 1)
        self.assertIn('goto acquire_ready_settings;', body)
        poll = body[body.index('case SC_UIR_WAIT:'):body.index('case SC_GUIDE_START:')]
        leases = body[body.index('case SC_LEASES:'):body.index('if(!ui_res_acquire(')]
        case = local('test_acquire.c').replace('/* POLL */', poll).replace('/* ACQUIRE */', leases)
        run(case.replace('(unsigned)c', '(uintptr_t)c').replace('(unsigned)h', '(uintptr_t)h'))

    def test_footer(self):
        from .footer import compact, unpacked
        header = (S / 'catalog.h').read_text()
        body = 'switch(variant){' + header.split('#define SGP_UI_FOOTER_LAYOUT_CASES ')[1].splitlines()[0] + ' default:return 0;}'
        data = unpacked(body)
        self.assertEqual(len(data), 30)
        changed = compact(body)
        self.assertNotIn('case 0:', changed)
        with self.assertRaises(ValueError):
            compact(body.replace('case 1:', 'case 2:'))
        with self.assertRaises(ValueError):
            compact(body.replace('0x00082251u', '0x00082351u'))
        # Exercise the actual decoder and its padding on all five languages.
        original = 'static unsigned original(unsigned variant,unsigned *p){' + body + '}'
        decoded = compact('static unsigned decoded(unsigned variant,unsigned *p){' + body + '}',
                          host=True)
        run(original + chr(10) + decoded + chr(10) + local('test_footer.c'))

    def test_controller(self):
        run(controller()+'\n'+(D/'test_controller.c').read_text())

    def test_field(self):
        run(local('test_field.c'))

    def test_owner(self):
        run(controller()+'\n'+owner_test(owners())+'\n#define RULE_EV(x) (x)\n'+local('gate.c')+(D/'test_gate.c').read_text())

if __name__=='__main__':unittest.main()
