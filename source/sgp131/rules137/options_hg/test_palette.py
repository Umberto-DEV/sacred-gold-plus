"""Small synthetic MMIO and base generation checks."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from sgp131 import ui_compile

from sgp131.rules137.options_hg import palette as innesto
from sgp131.rules137.options_hg.test_input_irq import generated as synthetic


HERE = Path(__file__).resolve().parent
DECL = '''
typedef unsigned short BHalf;
typedef unsigned int BWord;
typedef struct { struct { unsigned char palette; } lowerWindows[2]; } UiBg;
'''
C_TEST = '''
static BHalf expected(unsigned index,unsigned slot) {
    if(slot==4)return (BHalf)hg_style_pal[index][0];
    if(slot==5)return hg_style_pal[index][0]>>16;
    return hg_style_pal[index][1];
}

int main(void){
    UiBg b={0};
    {
        for(unsigned theme=0;theme<=5;theme++){
            for(unsigned k=0;k<1024;k++)pal.half[k]=0x1234;
            for(unsigned k=4;k<=6;k++)pal.half[k]=expected(0,k);
            unsigned index=theme<5?theme:0;
            hg_style_request(&b,theme);
            assert(b.lowerWindows[1].palette==index);
            reads=0;
            hg_style_commit(&b);
            assert(reads==(index?4:2));
            for(unsigned k=0;k<1024;k++){
                if(k>=4 && k<=6)
                    assert(pal.half[k]==expected(index,k));
                else assert(pal.half[k]==0x1234);
            }
            reads=0;
            hg_style_commit(&b);
            assert(reads==2);
            b.lowerWindows[1].palette=255;
            reads=0;
            hg_style_commit(&b);
            assert(reads==0);
        }
        hg_style_request(&b,4);
        hg_style_commit(&b);
        hg_style_request(&b,0);
        hg_style_commit(&b);
        for(unsigned k=4;k<=6;k++)assert(pal.half[k]==expected(0,k));
    }
    return 0;
}
'''
HOST_HW = '''
#include <assert.h>
static unsigned reads;
static union {unsigned word[512]; BHalf half[1024];} pal;
static volatile BHalf *reg16(unsigned address) {
    assert(address==0x0500000c);
    ++reads;
    return &pal.half[(address-0x05000000)/2];
}
static volatile unsigned *reg32(unsigned address) {
    assert(address==0x05000008);
    ++reads;
    return &pal.word[(address-0x05000000)/4];
}
#define B_REG16(a) (*reg16(a))
#define B_REG32(a) (*reg32(a))
'''


def luminance(word):
    channels = [((word >> offset) & 31) / 31 for offset in (0, 5, 10)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
    return sum(value*weight for value, weight in zip(linear, (.2126, .7152, .0722), strict=True))


def text_before_palette():
    # Keep the test working when the public generator already calls the splice.
    original_run = runpy.run_path

    def before(path):
        if Path(path).name == 'palette.py':
            return {'innesta': lambda source, **_: source}
        return original_run(path)

    with patch.object(runpy, 'run_path', side_effect=before):
        with tempfile.TemporaryDirectory() as work:
            charmap = Path(work)/'table'
            charmap.write_text('Test map')
            return synthetic("IT",charmap)


def host_style():
    base = innesto.style_code()
    _, tail = base.split('__asm__(', 1)
    _, body = tail.split('extern const BWord hg_style_pal[5][2];', 1)
    rows = ','.join('{' + ','.join(map(str, row)) + '}' for row in innesto.words())
    return 'const BWord hg_style_pal[5][2]={' + rows + '};\n' + body


def run_small_host(c):
    with tempfile.TemporaryDirectory(prefix='stile-', dir=HERE) as name:
        binary = str(Path(name)/'test')
        for flags in (['-O2'], ['-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all']):
            subprocess.run(['clang', *flags, '-x', 'c', '-', '-o', binary],
                           cwd=name, input=c, text=True, check=True, timeout=12)
            subprocess.run([binary], check=True, timeout=12)


class ThemeTests(unittest.TestCase):
    def test_text_transform(self):
        raw = text_before_palette()
        amended = innesto.innesta(raw, guide='sintetico(x)')
        self.assertIn('if(x->role==2)hg_style_request(&c->bg,sintetico(x));', amended)
        self.assertIn('hg_style_request(&c->bg,a->model.draft.plus.npc);', amended)
        gate = amended.index('if(line>=192 && line<=deadline)')
        self.assertEqual(amended[gate:amended.index('static void bg_callback', gate)].count('hg_style_commit('), 1)
        self.assertEqual(amended.count('hg_style_commit('), 2)
        self.assertLess(amended.index('hg_style_commit(b);', gate),
                        amended.index('bg_barrier();b->front=i;', gate))
        self.assertEqual(raw.count('bg_palette(0x050005c0+32*back,pal.data);'),
                         amended.count('bg_palette(0x050005c0+32*back,pal.data);'))
        with self.assertRaisesRegex(ValueError, 'Unexpected base anchor'):
            innesto.innesta(amended)

    def test_contrast_and_original_aliases(self):
        pal = innesto.values()
        self.assertEqual(pal[0], (0x6A47, 0x6207, 0x59E6))
        self.assertEqual(len(set(pal)), 5)
        for native, cyan in zip(pal[0][:3], pal[1][:3], strict=True):
            self.assertGreater(luminance(cyan), luminance(native))
        contrast = [1.05/(luminance(word)+.05) for word in pal[0][:3]]
        for a,b,c in pal[1:]:
            self.assertTrue(all(0 < word <= 0x7FFF for word in (a,b,c)))
            for word, native in zip((a,b,c), contrast, strict=True):
                self.assertGreater(1.05/(luminance(word)+.05), native-.16)

    def test_only_owned_palette_entries_are_touched(self):
        run_small_host(DECL + HOST_HW + host_style() + C_TEST)

    def test_vblank_publication_uses_current_request(self):
        generated = innesto.innesta(text_before_palette())
        start = generated.index('unsigned ui_bg_publish(UiBg *b,')
        end = generated.index('static void bg_callback(', start)
        harness = (HERE/'test_palette.c').read_text().replace('/* STYLE_FRAGMENT */', host_style())
        run_small_host(harness.replace('/* PUBLISH_FRAGMENT */', generated[start:end]))

    def test_arm_fragment_is_small_and_in_text(self):
        arm = DECL + '''
#define B_REG16(a) (*(volatile BHalf *)(a))
#define B_REG32(a) (*(volatile unsigned *)(a))
''' + innesto.style_code() + '''
void probe(UiBg *b,unsigned theme){
    hg_style_request(b,theme);
    hg_style_commit(b);
}
'''
        flags = [opt for opt in ui_compile.FLAGS if opt != '-fstack-usage']
        elf = subprocess.run(['clang', *flags, '-fno-inline-functions', '-x', 'c',
                              '-c', '-', '-o', '-'], input=arm.encode(), check=True,
                             capture_output=True, timeout=12).stdout
        loader = ui_compile.module(ui_compile.SOURCE/'features/options/tools/carica_text.py', 'stile_loader')
        binary, symbols = loader.load_text(elf, 0x021E5900, ('probe',))
        self.assertLessEqual(len(binary), 180)
        self.assertIn('hg_style_pal', symbols)
        print(f'ARM palette fragment {len(binary)} bytes')


if __name__ == '__main__':
    unittest.main()
