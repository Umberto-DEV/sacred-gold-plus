"""Bound the Summary window, frame and touch labels without game data."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest


HOST = r'''
#include <assert.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef struct { void *bg; u8 id,x,y,w,h,pal; u16 tile; void *pixels; } GuideWindow;
static u32 backing[289*8+2], sys[32];
static u16 grid[1026], TEXT[48];
static u32 seen[24], page, count, ink, paper;
#define SYS ((volatile u8 *)sys)

static void fill32(void *d,u32 value,u32 bytes) {
    u32 *p=d;
    assert(p>backing && p+bytes/4<=backing+289*8+1);
    for (unsigned i=0;i<bytes/4;i++) p[i]=value;
}
static void COLORS(u32 f,u32 b,u32 s) {
    ink=f; paper=b;
    assert(f!=b && f!=s && f && b && s && (f|b|s)<16);
}
static void guide_line(GuideWindow *w,u32 id,u32 x,u32 y) {
    assert(id<24 && id!=20 && !seen[id]++);
    assert(w->id==4 && w->pal==13 && w->tile>0);
    assert(w->x+w->w<=32 && w->y+w->h<=24);
    assert(w->pixels==backing+1+8*(w->tile-1));
    assert(w->tile+w->w*w->h<=290);
    assert(x+TEXT[24+id]<=w->w*8 && y+16<=w->h*8);
    if (id>=16 && id<=19) {
        assert(w->y==20 && w->h==2);
        unsigned left=id==16?16:id==19?176:96;
        assert(8*w->x==left && 8*w->w==(id==16?72:64));
        assert(x*2+TEXT[24+id]+1>=w->w*8);
        assert((ink==11)==(id==16 && !page));
    }
    if (id<15 && w->h>2) {
        assert(paper==15 && ink==1 && x==5);
        assert(8*w->y+y==72+16*((id==12||id==13||id==14)?id-12:id%4-1));
    }
}
#define B_RING mock_frame
static void mock_frame(GuideWindow *w,u32 tile,u32 palette) {
    assert(!count++ && tile==290 && palette==15 && w->id==4);
    assert(w->x==2 && w->y==8 && w->w==27 && w->h==8);
}
#include "summary_draw.c"

int main(void) {
    for (unsigned variant=0;variant<2;variant++)
    for (page=0;page<3;page++)
    for (unsigned theme=0;theme<5;theme++) {
        memset(seen,0,sizeof(seen));
        memset(backing,0xa5,sizeof(backing));
        memset(grid,0,sizeof(grid));
        count=0;
        sys[0x34/4]=variant?3:0;
        for (u32 i=0;i<15;i++) TEXT[24+i]=(i<12 && !(i%4))?150:206;
        const u16 widths[]={56,50,45,45,48,0,24,24,24};
        memcpy(TEXT+39,widths,sizeof(widths));
        GuideWindow w={.id=4, .pal=13, .pixels=backing+1};
        summary_draw(&w,grid+1,page,theme);
        assert(w.pixels==backing+1 && count==1);
        assert(grid[0]==0 && grid[1025]==0);
        assert(backing[0]==0xa5a5a5a5 && backing[289*8+1]==0xa5a5a5a5);
        unsigned cells[290]={0};
        for (unsigned i=1;i<=1024;i++) {
            assert(grid[i]>=0xd001 && grid[i]<=0xd121);
            cells[grid[i]-0xd000]++;
        }
        for (unsigned i=14;i<290;i++) assert(cells[i]==1);
        unsigned body=(variant && page==2)?12:page*4+1;
        assert(seen[15] && seen[16] && seen[page==2?18:17] && seen[19]);
        assert(seen[21+page] && seen[page*4] && seen[body] && seen[body+1] && seen[body+2]);
        unsigned total=0;
        for (unsigned i=0;i<24;i++) total+=seen[i];
        assert(total==9);
    }
}
'''


class SummarySheetTest(unittest.TestCase):
    def test_windows_and_tap_areas(self):
        with TemporaryDirectory() as work:
            exe = Path(work) / 'sheet'
            run(['cc', '-std=c11', '-O2', '-Werror', '-I', str(Path(__file__).parent),
                 '-x', 'c', '-', '-o', str(exe)], input=HOST.encode(), check=True)
            run([str(exe)], check=True)
