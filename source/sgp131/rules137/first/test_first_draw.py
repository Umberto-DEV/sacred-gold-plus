"""Exercise the renderer with a bounded 4bpp Window and synthetic glyphs."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest

from . import first_palette

HOST = r'''
#include <assert.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef struct { u16 maxsize, size, data[64]; } String;
typedef struct { u32 *pixels; } Window;
typedef struct { String *stringa; unsigned bg_cont; } Ui;
typedef struct { u8 row, top, count, pending, val[16], valid[16], painted_frame; } Avvio;
static unsigned avvio_id(const Avvio *s, unsigned index) {
    assert(index < s->count);
    return index;
}
static u32 tiles[560*8+2];
static Window win={tiles+1};
static String line={.maxsize=64};
static Ui ui={&line,1};
static u16 test_palette[17];
static u8 bank[1536];
static unsigned calls,frames,last;
#define SGP_UI (&ui)
#define SGP_CONT_FIN (&win)
#define FIRST_PALETTE test_palette
static unsigned lower,keys;
#define PRESENT(page,arg) do { assert(page==15 && !arg && calls==12); keys++; } while(0)
#define FIRST_LOWER() (++lower)
#define FIRST_TEXT_DATA bank
#define G_CORNICE_TILE 988u
#define G_CORNICE_PAL 15u
#define first_colors colors
#define first_themes themes
static void FillWindowPixelBuffer(Window *w,unsigned c) { memset(w->pixels,c,560*32); }
static void LoadUserFrameGfx2(unsigned bg,unsigned layer,unsigned tile,unsigned slot,unsigned f,unsigned heap) {
    assert(bg==1 && layer==1 && tile==988 && slot==15 && f<20 && heap==75);
    last=f;
    frames++;
}
static unsigned FontID_String_GetWidth(unsigned font,String *s,unsigned extra) {
    assert(!font && !extra && s==&line && s->size==1);
    return calls==1?58:89;
}
static void AddTextPrinterWithColor(Window *w,unsigned font,String *s,unsigned x,unsigned y,
                                    unsigned speed,unsigned color,unsigned cb) {
    assert(w==&win && !font && s==&line && s->size==1 && s->data[1]==65535);
    assert(y+16<=160 && x+(calls==1?58:89)<=224 && speed==255 && color && !cb);
    if(calls==0) assert(x==4 && y==1);
    if(calls==1) assert(x==163 && y==1);
    if(calls>=2 && calls<12) {
        assert(y==24+24*((calls-2)/2));
        if(calls%2) assert(x>=117 && x+89<=211);
        else assert(x==5);
    }
    if(calls==12) assert(keys==1 && x==23 && y==142 && x+196<=220);
    calls++;
}
#include "first_draw.inc"
static unsigned pixel(unsigned x,unsigned y) {
    return (tiles[1+224*(y/8)+(x/8)*8+y%8]>>((x%8)*4))&15;
}
int main(void) {
    u8 offsets[]={30,32,34,37,41,43,45,47,49,69,74,76,79};
    memcpy(bank,offsets,sizeof(offsets));
    for(unsigned i=0;i<79;i++) bank[14+2*i]=172;
    bank[172]=1;
    tiles[0]=tiles[560*8+1]=0x1234;
    test_palette[0]=test_palette[16]=0x321;
    Avvio a={.count=12};
    memset(a.valid,1,12);
    for(unsigned f=0;f<20;f++) for(unsigned t=0;t<5;t++) {
        a.val[8]=f;
        a.val[9]=t;
        for(unsigned count=8;count<=12;count+=4)
        for(unsigned k=0;k<=count-5;k++) for(unsigned r=0;r<5;r++) {
            a.count=count;
            a.top=k;
            a.row=k+r;
            a.pending=r;
            calls=keys=0;
            avvio_draw(&a);
            assert(pixel(123,3)==3 && pixel(123,14)==3);
            assert(pixel(159,9)==3 && pixel(160,9)==10);
            unsigned step=120/count;
            for(unsigned y=0;y<120;y++){
                assert(pixel(218,y+20)==15);
                unsigned on=y>=k*step && y<(k+5)*step;
                assert(pixel(219,y+20)==(on?1:7) && pixel(223,y+20)==(on?1:7));
                unsigned grip=y-k*step-(5*step/2-3);
                assert(pixel(221,y+20)==(on?(grip<=6 && grip%2==0?15:1):10));
            }
            assert(lower==1 && calls==13 && last==f && frames==f+1);
            for(unsigned j=0;j<5;j++) {
                unsigned y=20+j*24;
                assert(pixel(0,y+11)==(j==r?8:7));
                assert(pixel(217,y+2)==(j==r?8:7));
                assert(pixel(112,y+12)==1 && pixel(215,y+12)==1);
                assert(pixel(7,y+6)==6 && pixel(164,y+12)==15);
            }
            assert(test_palette[4]==themes[t][0] && test_palette[5]==themes[t][1] && test_palette[6]==themes[t][2]);
            assert(tiles[0]==0x1234 && tiles[560*8+1]==0x1234);
            assert(test_palette[0]==0x321 && test_palette[16]==0x321);
        }
    }
    a.valid[7]=0;
    calls=keys=0;
    avvio_draw(&a);
    assert(pixel(112,32)!=1 && pixel(215,32)!=1);
}
'''


class FirstWindowTest(unittest.TestCase):
    def test_frame_palette_arrows_and_bounds(self):
        def literal(row):
            return '{' + ','.join(map(str, row)) + '}'
        prefix = ('static const unsigned short colors[16]=' + literal(first_palette.COLORS)
                  + ',themes[5][3]=' + literal(map(literal, first_palette.THEMES)) + ';\n')
        with TemporaryDirectory() as work:
            exe = Path(work) / 'draw'
            run(['cc', '-std=c11', '-O2', '-Werror', '-I', str(Path(__file__).parent),
                 '-x', 'c', '-', '-o', str(exe)], input=(prefix+HOST).encode(), check=True)
            run([str(exe)], check=True)
