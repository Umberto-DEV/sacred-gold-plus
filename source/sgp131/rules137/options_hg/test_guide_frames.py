"""Exercise the generated Guide painter and native frame boundaries with host stubs."""

from pathlib import Path
import re
import tempfile
import unittest

from sgp131.rules137.options_hg import scena
from sgp131.rules137.options_hg.test_banks import region
from sgp131.rules137.options_hg.test_input_irq import LANGUAGES, generated
from sgp131.rules137.options_hg.test_options_hg import HOST_POINTERS, host_run


SERVICES = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct { const void *owner; unsigned offset, units, policy; } UiTextSlice;
"""

PAINTER = r"""
enum { GP_ADMIT, GP_CLOSE, GP_ACQUIRE, GP_CLEAR, GP_DECORATE, GP_UPLOAD, GUIDE_PAINT_MORE=1 };
typedef struct { unsigned unused; } UiHeap;
typedef struct { const void *bg; unsigned bgId,x,y,width,height,palette,baseTile; void *pixels; } UiNativeWindow16;
typedef struct {
    unsigned role, front, preparing, complete, version[2]; void *roots[1];
    UiNativeWindow16 lowerWindows[2];
} UiBg;
typedef struct { unsigned x,y,width,height; const void *tiles; unsigned tileBytes; const void *palette; unsigned paletteBytes; } UiBgFrame;
typedef struct { const void *data; unsigned bytes; } UiResourceSlice;
typedef struct { unsigned job,resource; } Font;
typedef struct { GuidePlan plan; unsigned valid,version,upper_invalid,lower_invalid; } GuideHistory;
typedef struct {
    const GuidePlan *desired;
    UiBg *bg; UiHeap *heap; Font *font;
    GuideHistory history[2];
    unsigned generation,index,full,upper_rows,lower_rows,row_cursor,op_cursor,phase;
} GuidePainter;
static unsigned short map[2][32*32];
static unsigned char frames[20][608];
static unsigned palette_writes,frame_writes,unframed,begin_calls,retain_calls,copy_calls;
static unsigned config, fail_slice, bg0_offset, canvas_offset[2];
static uint16_t bg3_mode;
static const void *loaded_tiles, *loaded_palette;
static unsigned *register32(unsigned addr) {
    static unsigned owner=3, dma;
    switch(addr) {
    case 0x02110C80: return &owner;
    case 0x040000DC: return &dma;
    case 0x04000010: return &bg0_offset;
    case 0x04000014: return &canvas_offset[0];
    case 0x04000018: return &canvas_offset[1];
    default: assert(0);return NULL;
    }
}
static uint16_t *register16(unsigned addr) { assert(addr==0x0400000E);return &bg3_mode; }
#define B_REG32(a) (*register32(a))
#define B_REG16(a) (*register16(a))
static unsigned bg_mutable(UiHeap *h,UiBg *b,unsigned g) { return h && g && b->preparing<2 && b->preparing!=b->front; }
static unsigned bg_request(const UiBg *b,const void *f,unsigned n) { return b && f && n==sizeof(UiBgFrame); }
static unsigned bg_source(const UiBg *b,const void *f,unsigned n) { return b && f && (n==32 || n==576); }
static void B_CHAR(const void *root,unsigned layer,const void *tiles,unsigned n,unsigned offset) {
    assert(root==&config && layer>=1 && layer<=2 && n==576 && offset==0x3DC);
    loaded_tiles=tiles;
}
static void bg_palette(unsigned destination,const void *palette) {
    assert(destination==0x050001C0 || destination==0x050001E0);
    ++palette_writes;loaded_palette=palette;
}
static void B_RING(UiNativeWindow16 *w,unsigned base,unsigned palette) {
    assert(w->bg==&config && w->bgId>=1 && w->bgId<=2 && palette==13+w->bgId && base==0x3DC);
    assert(w->x==3 && w->y==7 && w->width==26 && w->height==14);
    assert(w->x>=2 && w->x+w->width+2<32 && w->y>=1 && w->y+w->height<24);
    for(unsigned y=w->y-1;y<=w->y+w->height;++y)
        for(unsigned x=w->x-2;x<=w->x+w->width+2;++x)
            if(y==w->y-1 || y==w->y+w->height || x<w->x || x>=w->x+w->width)
                map[w->bgId-1][32*y+x]=(palette<<12)|base;
    ++frame_writes;
}
static unsigned ui_res_frame(const unsigned *r,unsigned index,unsigned palette,UiResourceSlice *slice) {
    assert(r && palette<2);
    if(index>=20 || fail_slice==palette+1)return 0;
    slice->data=frames[index]+576*palette;
    slice->bytes=palette?32:576;
    return 1;
}
static unsigned gp_admit(const GuidePainter *p,const GuideDrawOp *o) { return p && o; }
static unsigned gp_bad(GuidePainter *p,unsigned owned,unsigned reason) { assert(p && owned);return reason; }
static unsigned ui_bg_unframed(UiHeap *h,UiBg *b,unsigned g) {
    assert(bg_mutable(h,b,g) && !b->complete);b->complete=1;++unframed;return 1;
}
static unsigned ui_bg_begin(UiHeap *h,UiBg *b,unsigned g,unsigned index) {
    assert(h && g && index!=b->front && index<2);
    memset(map[index],0,sizeof(map[0]));b->preparing=index;b->complete=0;++begin_calls;return 1;
}
static unsigned ui_bg_begin_retained(UiHeap *h,UiBg *b,unsigned g,unsigned index,unsigned previous,unsigned rows) {
    assert(h && g && index!=b->front && index<2 && previous && b->version[index]==previous && rows && b->complete);
    b->preparing=index;++retain_calls;return 1;
}
static unsigned ui_bg_begin_copy(UiHeap *h,UiBg *b,unsigned g,unsigned index,unsigned rows) {
    assert(h && g && index!=b->front && b->front<2 && rows && b->complete);
    for(unsigned i=0;i<32*32;++i)assert((map[b->front][i]>>12)<14);
    memcpy(map[index],map[b->front],sizeof(map[0]));b->preparing=index;++copy_calls;return 1;
}
"""

CASES = r"""
static GuidePlan plan(unsigned view,unsigned entry,unsigned page) {
    GuidePlan p={.magic=GUIDE_PLAN_MAGIC,.epoch=1,.pool_epoch=1,.view=view,.entry=entry,.page=page,.count=1};
    p.ops[0]=(GuideDrawOp){.text={.owner=&config,.offset=page*2},.x=16,.y=48,.w=208,.h=16,.kind=GUIDE_DRAW_TEXT};
    return p;
}
static void next(GuidePainter *p,const GuidePlan *d,unsigned bank,unsigned expect_full) {
    p->desired=d;p->index=bank;p->op_cursor=0;p->phase=GP_ADMIT;
    assert(step(p)==GUIDE_PAINT_MORE && p->full==expect_full);
    while(p->phase==GP_CLOSE || p->phase==GP_ACQUIRE)assert(step(p)==GUIDE_PAINT_MORE);
    assert(p->phase==GP_CLEAR);p->phase=GP_DECORATE;
    fail_slice=0;assert(step(p)==GUIDE_PAINT_MORE && p->phase==GP_UPLOAD);
    p->history[bank]=(GuideHistory){.plan=*d,.valid=1,.version=++p->bg->version[bank]};
    p->bg->front=bank;p->bg->preparing=2;
}
int main(void) {
    for(unsigned frame=0;frame<32;++frame) {
        memset(map,0,sizeof(map));
        UiHeap h={0};Font f={0};
        UiBg b={.front=2,.preparing=2,.roots={&config}};
        b.lowerWindows[1].baseTile=HG_GUIDE_BANK;
        read_frame(&b,2,0x83a5|(frame<<10));
        assert(b.lowerWindows[1].height==(frame<20?frame:0));
        GuidePainter p={.bg=&b,.heap=&h,.font=&f,.generation=1};
        GuidePlan list=plan(1,1,0), scroll=plan(1,1,1);
        GuidePlan a=plan(2,1,0), a2=plan(2,1,1), a3=plan(2,1,2), other=plan(2,2,0);
        unsigned writes=frame_writes, n=unframed, copies=copy_calls, retains=retain_calls;
        next(&p,&list,0,1);next(&p,&a,1,1);next(&p,&a2,0,1);next(&p,&a3,1,0);
        assert(frame_writes==writes+2 && retain_calls==retains+1 && copy_calls==copies);
        unsigned pixel=8*32+1;
        assert((map[0][pixel]>>12)==14 && (map[1][pixel]>>12)==15);
        assert(loaded_tiles==frames[frame<20?frame:0] && loaded_palette==frames[frame<20?frame:0]+576);
        next(&p,&list,0,1);
        assert(!map[0][pixel] && (map[1][pixel]>>12)==15 && unframed==n+2 && copy_calls==copies);
        next(&p,&other,1,1);
        assert(frame_writes==writes+3 && (map[1][pixel]>>12)==15);
        next(&p,&list,0,1);
        assert(!map[0][pixel] && unframed==n+3);
        next(&p,&scroll,1,2);
        assert(!map[1][pixel] && copy_calls==copies+1);

        for(unsigned bank=0;bank<2;++bank) {
            canvas_offset[bank^1]=77;
            b.lowerWindows[0].x=b.lowerWindows[0].y=0;
            guide_hg_cursor(&b,bank);
            assert(canvas_offset[bank]==4 && canvas_offset[bank^1]==77 && bg3_mode==0x140b && bg0_offset==(64u<<16));
            b.lowerWindows[0].x=b.lowerWindows[0].y=9;
            guide_hg_cursor(&b,bank);
            assert(canvas_offset[bank]==0 && canvas_offset[bank^1]==77 && bg3_mode==0x130b);
        }

        b.preparing=1;b.complete=0;
        for(unsigned bad=0;bad<2;++bad) {
            p.desired=&a;p.phase=GP_DECORATE;p.full=1;fail_slice=bad+1;
            assert(step(&p)==11 && !b.complete && frame_writes==writes+3);
        }
        UiBgFrame q={3,7,26,14,frames[0],576,frames[0]+576,32};
        b.lowerWindows[1].baseTile=0;
        read_frame(&b,1,frame<<10);
        assert(!ui_bg_frame(&h,&b,1,&q));
        b.lowerWindows[1].baseTile=HG_GUIDE_BANK;
        ++q.width;assert(!ui_bg_frame(&h,&b,1,&q));
        --q.width;++q.height;assert(!ui_bg_frame(&h,&b,1,&q));
    }
    assert(palette_writes==frame_writes && frame_writes==32*3 && retain_calls==32 && copy_calls==32);
    puts("32 frame values, article/list transitions, retained banks, invalid geometry and unavailable resources");
}
"""


SCROLL_CASES = r"""
#define sr_copy memcpy
#define UI_BG_NONE 255
typedef struct {void *pixels;} UiNativeWindow16;
typedef struct {unsigned front,pending,version[2];UiNativeWindow16 windows[2], lowerWindows[2];} UiBg;
typedef struct {GuidePlan plan;unsigned version,valid,upper_invalid,lower_invalid;} GuideHistory;
typedef struct {
 UiBg *bg; const GuidePlan *desired;
 unsigned index,op_cursor,upper_rows;GuideHistory history[2];
} GuidePainter;
/* BODY */
static unsigned pixels[2][22*240],sentinel[2][22*240];
static unsigned n=0,yes=0;
static void check(GuidePainter p,unsigned j){
 memcpy(pixels,sentinel,sizeof(pixels));
 int ok=gp_scroll_row(&p,p.desired->ops+p.op_cursor);
 assert(ok==(j!=0));
 unsigned pos=(p.op_cursor*3-2)*240;
 for(unsigned b=0;b<2;++b)for(unsigned i=0;i<22*240;++i){
    unsigned want=sentinel[b][i];
    if(j && b==p.index && i>=pos && i<pos+720)want=sentinel[1-b][(j*3-2)*240+i-pos];
    assert(pixels[b][i]==want);
 }
 ++n;yes+=ok;
}
int main(void){
 for(unsigned b=0;b<2;++b)for(unsigned i=0;i<22*240;++i)sentinel[b][i]=b*100000+i+1;
 for(unsigned b=0;b<2;++b)for(unsigned down=0;down<2;++down)for(unsigned k=2;k<7;++k){
   UiBg bg={.front=b,.pending=UI_BG_NONE,.version={3,4},.windows={{pixels[0]},{pixels[1]}}};
   GuidePlan v={.view=1,.count=7,.entry=1,.epoch=13,.page=1};
   GuidePlan d=v;d.page=down?2:0;
   for(unsigned i=0;i<7;++i){
      d.ops[i]=v.ops[i]=(GuideDrawOp){.x=1,.y=i<2?0:36+24*(i-2),.w=72,.h=16,.kind=GUIDE_DRAW_TEXT,.color=10,.text={pixels,100+i,12,1}};
      d.ops[i].text.offset=99+i+d.page;
   }
   GuidePainter p={.bg=&bg,.index=1-b,.op_cursor=k,.upper_rows=GUIDE_PLAN_FULL,.desired=&d};
   p.history[b]=(GuideHistory){.plan=v,.valid=1,.version=3+b};
   unsigned j=down?k+1:k-1;
   if(j==1||j==7){check(p,0);continue;}
   check(p,j);
#define NEG(f,val) do{__typeof__(f) old=f;f=val;check(p,0);f=old;}while(0)
   NEG(bg.front,2);NEG(bg.front,p.index);NEG(bg.pending,1);NEG(bg.version[b],7);
   NEG(p.history[b].valid,0);NEG(p.history[b].upper_invalid,4);
   NEG(p.upper_rows,p.upper_rows^(1u<<(k*3-2)));
   NEG(d.entry,0);NEG(d.entry,2);NEG(d.view,0);NEG(d.view,2);NEG(d.count,6);NEG(d.epoch,7);
   NEG(d.page,1);NEG(d.page,3);NEG(d.page,~0u);NEG(p.history[b].plan.page,~0u);
   for(unsigned i=0;i<7;++i){NEG(d.ops[i].y,11);NEG(d.ops[i].h,18);NEG(p.history[b].plan.ops[i].y,2);NEG(p.history[b].plan.ops[i].h,2);}
   NEG(d.ops[k].text.owner,0);NEG(d.ops[k].text.owner,&d);NEG(d.ops[k].text.offset,2);
   NEG(d.ops[k].text.units,13);NEG(d.ops[k].text.policy,2);
   NEG(d.ops[k].x,2);NEG(d.ops[k].w,170);NEG(d.ops[k].screen,1);NEG(d.ops[k].color,5);
   NEG(d.ops[k].kind,GUIDE_DRAW_UIR_TEXT);NEG(d.ops[k].flags,2);
 }
 printf("%u %u\n",n,yes);
}
"""


class GuideFrameTransitions(unittest.TestCase):
    def test_scrolling_between_topic_lists(self):
        with tempfile.TemporaryDirectory(prefix="guide-rows-") as name:
            charmap = Path(name) / "glyphs"
            charmap.write_text("IT")
            source = generated("IT", charmap)
        declarations = region((scena.S / "guide-ui/render.h").read_text(),
                              "#define GUIDE_PLAN_MAGIC", "/* Caller pins")
        names = ("unsigned gr_rows(", "unsigned gr_same(", "UiNativeWindow16 *gp_window(",
                 "unsigned gp_scroll_row(")
        functions = []
        for name in names:
            start = source.index("static " + name)
            functions.append(source[start:source.index("\n}", start) + 2] + "\n")
        driver = SERVICES + declarations + SCROLL_CASES.replace("/* BODY */", "".join(functions))
        for flags in (("-O2",), ("-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all")):
            self.assertEqual(host_run(driver, flags=flags).strip(), "916 16")

    def test_generated_painter_and_frame(self):
        transition = None
        for language in LANGUAGES:
            with tempfile.TemporaryDirectory(prefix="guide-frame-") as name:
                charmap = Path(name) / "glyphs"
                charmap.write_text(language)
                text = generated(language, charmap)
                sections = self.sections(text)
                if transition is None:
                    transition = sections
                self.assertEqual(sections, transition, language)
        driver = (SERVICES + HOST_POINTERS + region((scena.S / "guide-ui/render.h").read_text(),
                  "#define GUIDE_PLAN_MAGIC", "/* Caller pins") + PAINTER + transition + CASES)
        for flags in (("-O2",), ("-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all")):
            output = host_run(driver, flags=flags)
            self.assertIn("32 frame values", output)

    def sections(self, source):
        dirty = re.search(r"(?ms)^static unsigned gr_rows\(.*?^unsigned guide_ui_dirty\(.*?^\}\n", source)[0]
        step = "static unsigned step(GuidePainter *p) { const GuidePlan *d=p->desired; const GuideDrawOp *o; switch(p->phase) {\n"
        step += region(source, " case GP_ADMIT:", " case GP_CLEAR:")
        step += region(source, " case GP_DECORATE:", " case GP_UPLOAD:")
        step += "default: assert(0); return 0; }}\n"
        load = re.search(r"(?m)^  if\(x->role==2\) \{\n   unsigned frame=\(HALF.*?\n.*?\n  \}", source)[0]
        wrap = "#define HALF(a) (a)\nstatic void read_frame(UiBg *b,unsigned role,unsigned raw) {\n"
        load = load.replace("x->role", "role").replace("HALF(c->prefix.options)", "HALF(raw)")
        load = load.replace("c->bg.", "b->")
        return (dirty + region(source, "enum { HG_GUIDE_BANK", "static unsigned bg_role(") +
                region(source, "static void guide_hg_cursor(", "unsigned ui_bg_install_ball(") +
                region(source, "unsigned ui_bg_frame(", "unsigned ui_bg_ready(") + step + wrap + load + "\n}\n")


if __name__ == "__main__":
    unittest.main()
