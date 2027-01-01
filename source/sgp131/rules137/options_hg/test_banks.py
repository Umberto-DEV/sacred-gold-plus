"""Host proof of Guide and Options bank isolation in the generated scene."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

from sgp131.rules137.options_hg import scena

# The extracted ARM structures keep 32-bit pointer slots. The test only
# substitutes host MMIO, mapping and ownership services, never scene state.
SERVICES = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint32_t BWord;
typedef uint16_t BHalf;
typedef struct { unsigned live; } UiHeap;
#define UI_BG_STATIC_BALL 0x42414c4cu
enum { UI_BG_NONE=2, UI_BG_STORAGE=1, UI_BG_DISPLAY=2 };
#define B_MAGIC 0x55424731u
"""

HARDWARE = r"""
enum { MAP_CELLS = 1024, INITIAL_TILE = 0x4631, HIDDEN_TILE = 0xd2e9 };
static union { BWord word[0x1100/4]; BHalf half[0x1100/2]; } registers;
static BWord upper_planes, lower_planes, transfer_owner;
static BHalf main_bank, cpu_map[2][MAP_CELLS], visible_map[2][MAP_CELLS];
static BHalf stock_maps[2*MAP_CELLS], alternate_maps[4][MAP_CELLS], sub_frame[2*MAP_CELLS];
static BHalf palettes[0x800/2];
static BWord main_vram[0x20000/4], sub_vram[0x20000/4], canvases[2][32*240];
static unsigned fail_read, reads, maps, upper_calls, lower_calls, frees, rings;
static unsigned owned_banks;

/* Stock assets are synthetic. Recognize an exact 15-color payload plus the
 * stock or Options backdrop and return the corresponding asset metadata. */
static const BHalf stock_palette[16] = {
    0x3f05, 0x1084, 0x2108, 0x318c, 0x4210, 0x5294, 0x6318, 0x739c,
    0x3210, 0x198c, 0x0908, 0x3804, 0x4808, 0x580c, 0x6810, 0x7814
};
static unsigned bg_crc(const volatile unsigned char *data,unsigned size) {
    assert(data == (const volatile unsigned char *)(palettes+0x200) && size == 32);
    for(unsigned i=1;i<16;++i)if(palettes[0x200+i]!=stock_palette[i])return 0;
    if(palettes[0x200]==stock_palette[0])return 0x0b1cbb87u;
    return palettes[0x200]==0x7fff ? 0x6790c5d3u : 0;
}

static BWord *register32(unsigned address) {
    if(address>=0x06000000 && address<0x06020000 && !(address&3))
        return main_vram+(address-0x06000000)/4;
    if(address>=0x06200000 && address<0x06220000 && !(address&3))
        return sub_vram+(address-0x06200000)/4;
    switch (address) {
    case 0x021d2200: return &upper_planes;
    case 0x021d21fc: return &lower_planes;
    case 0x02110c80: return &transfer_owner;
    }
    assert(address >= 0x04000000 && address < 0x04001100 && !(address & 3));
    return registers.word+(address-0x04000000)/4;
}
static BHalf *register16(unsigned address) {
    if (address == 0x021e15c2) return &main_bank;
    if(address>=0x05000000 && address<0x05000800 && !(address&1))
        return palettes+(address-0x05000000)/2;
    assert(address >= 0x04000000 && address < 0x04001100 && !(address & 1));
    return registers.half+(address-0x04000000)/2;
}
static volatile BHalf *vram_map(unsigned address) {
    switch (address) {
    case 0x0600e000: return stock_maps;
    case 0x0600e800: return stock_maps+MAP_CELLS;
    case 0x06009000: return alternate_maps[0];
    case 0x06009800: return alternate_maps[1];
    case 0x0600a000: return alternate_maps[2];
    case 0x0600b000: return alternate_maps[3];
    case 0x0600f000: return visible_map[0];
    case 0x0600f800: return visible_map[1];
    case 0x0620f000: return sub_frame;
    }
    assert(!"unexpected VRAM map");
    return NULL;
}
#define B_REG32(a) (*register32(a))
#define B_REG16(a) (*register16(a))

static unsigned bg_state(const UiBg *b) { return b != NULL; }
static unsigned bg_banks_coherent(void) { return owned_banks; }
static unsigned bg_detached(const UiBg *b) { return !b->attached && !b->callbackOwned; }
static unsigned bg_role(const UiBg *b);
static unsigned bg_owned(const UiHeap *h,const UiBg *b,unsigned g) {
    return h->live && b->generation == g && bg_role(b);
}
static unsigned bg_mutable(UiHeap *h,UiBg *b,unsigned g) {
    return bg_owned(h,b,g) && b->preparing < 2;
}
static BWord *bg_slot(UiBg *b,unsigned i) { assert(i < 5); return &b->roots[i]; }
static unsigned ui_free38(UiHeap *h,BWord root) { assert(h->live && root); ++frees; return 1; }
static BHalf *mapped_cpu(BWord address) { assert(address == 100 || address == 101); return cpu_map[address-100]; }
static BWord *mapped_canvas(BWord address) {
    assert(address == 102 || address == 103);
    return canvases[address-102];
}
static unsigned hg_part(UiBg *b,unsigned id,unsigned off,unsigned size,unsigned dest,unsigned crc) {
    (void)b; (void)id; (void)off; (void)size; (void)dest; (void)crc;
    return ++reads != fail_read;
}
static void bg_barrier(void) {}
static void bg_palette(unsigned destination,const void *palette) {
    assert(destination==0x050005a0 && palette==(const void *)0x050001a0);
    for(unsigned i=0;i<16;++i)
        B_REG16(destination+2*i)=B_REG16(0x050001a0+2*i);
}
static void B_RING(UiNativeWindow16 *window,unsigned base,unsigned palette) {
    assert(rings<2 && window->bg==99 && window->bgId==1 &&
           window->x==3 && window->y==19 && window->width==25 && window->height==4 &&
           !window->baseTile && !window->pixels);
    assert(base==128+32*rings && palette==14+rings && window->palette==palette);
    ++rings;
}
static unsigned B_DISABLE(void) { return 0; }
static void B_RESTORE(unsigned mask) { assert(!mask); }
static void B_A(unsigned mask) {
    ++upper_calls;
    upper_planes = mask;
    B_REG32(0x04000000) = 0x10000 | (mask << 8);
}
static void B_B(unsigned mask) {
    ++lower_calls;
    lower_planes = mask;
    B_REG32(0x04001000) = 0x10000 | (mask << 8);
}
static void B_MAP(BWord root,unsigned layer) {
    assert(root == 99 && (layer == 1 || layer == 2));
    memcpy(visible_map[layer-1], cpu_map[layer-1], sizeof(cpu_map[0]));
    ++maps;
}
"""

DRIVER = r"""
static void reset_hardware(void) {
    memset(&registers,0,sizeof(registers));
    memset(visible_map,0,sizeof(visible_map));
    memset(stock_maps,0,sizeof(stock_maps));
    memset(alternate_maps,0,sizeof(alternate_maps));
    memset(sub_frame,0,sizeof(sub_frame));
    memset(palettes,0,sizeof(palettes));
    memset(canvases,0,sizeof(canvases));
    memset(main_vram,0,sizeof(main_vram));
    memset(sub_vram,0,sizeof(sub_vram));
    memcpy(palettes+0x200,stock_palette,sizeof(stock_palette));
    for(unsigned i=0;i<2;++i)
        for(unsigned j=0;j<MAP_CELLS;++j)cpu_map[i][j]=INITIAL_TILE;
    owned_banks=1; transfer_owner=3; main_bank=1;
    B_A(0); B_B(0);
    B_REG16(0x0400000a)=0x1e01; B_REG16(0x0400000c)=0x1f11;
    B_REG16(0x04001008)=0x1e01; B_REG16(0x0400100a)=0x1f11;
    B_REG16(0x04000304)=0x8203;
    B_REG16(0x04000006)=192;
    reads=fail_read=maps=upper_calls=lower_calls=frees=rings=0;
}

static void prepare(UiBg *b,unsigned role) {
    assert(!b->magic && !hg_active(b));
    b->magic=B_MAGIC; b->generation=1; b->role=role;
    b->phase=UI_BG_DISPLAY; b->owned=bg_all(b); b->attached=bg_attached(b);
    b->fontReady=b->complete=b->callbackOwned=1; b->rows=0x3fffff;
    b->deadline=230; b->callbackGeneration=1;
    b->roots[0]=99; b->roots[1]=100; b->roots[2]=101; b->roots[3]=102; b->roots[4]=103;
    b->front=b->pending=UI_BG_NONE; b->preparing=0;
    b->lowerRows=UI_BG_STATIC_BALL;
    assert(bg_role(b));
}

static void guide(UiHeap *heap) {
    UiBg b={0}; prepare(&b,0);
    B_REG16(0x04000008)=0x1234; B_REG16(0x0400000e)=0x4567;
    B_REG32(0x04000010)=0x585f0000; B_REG32(0x0400001c)=0x616d0000;
    b.lowerWindows[1].x=3;
    assert(!hg_active(&b) && !guide_hg_active(&b) && !bg_role(&b));
    assert(!ui_bg_ready(heap,&b,1,1) && !maps);
    bg_callback(&b);
    assert(!upper_calls && !lower_calls && cpu_map[0][18*32+3]==INITIAL_TILE);
    b.lowerWindows[1].x=0;
    assert(ui_bg_ready(heap,&b,1,1) && maps==1);
    bg_callback(&b);
    assert(b.front==0 && upper_planes==2 && lower_planes==1);
    assert(visible_map[0][18*32+3]==INITIAL_TILE && bg_layout(&b));
    bg_callback(&b);
    assert(upper_calls==1 && lower_calls==1);
    assert(B_REG16(0x04000008)==0x1234 && B_REG16(0x0400000e)==0x4567);
    assert(B_REG32(0x04000010)==0x585f0000 && B_REG32(0x0400001c)==0x616d0000);

    /* A paired Guide has legitimate native lower descriptors of its own.
     * Even a matching number in a used baseTile is not the Options marker. */
    UiBg paired={0};
    reset_hardware(); prepare(&paired,1);
    paired.lowerWindows[1].baseTile=HG_OPTIONS_BANKS;
    paired.lowerWindows[1].x=3;
    assert(!hg_active(&paired) && !guide_hg_active(&paired) && bg_role(&paired));
    assert(ui_bg_ready(heap,&paired,1,1));
    bg_callback(&paired);
    assert(paired.front==0 && upper_planes==2 && lower_planes==1);
    assert(visible_map[0][18*32+3]==INITIAL_TILE);
}

static void themed_guide(UiHeap *heap) {
    UiBg b={0}; prepare(&b,0);
    for(unsigned j=0;j<MAP_CELLS;++j)stock_maps[j]=j;
    sub_frame[70]=7;
    fail_read=2;
    assert(!guide_hg_install(&b) && !guide_hg_active(&b) && !hg_active(&b));
    fail_read=reads=0;
    assert(guide_hg_install(&b) && guide_hg_active(&b) && !hg_active(&b));
    assert(reads==4 && bg_role(&b));
    for(unsigned i=0;i<4;i++){
        unsigned top=(6+i*3)*32;
        assert(alternate_maps[0][top+1]==18*32+1);
        assert(alternate_maps[0][top+32+26]==19*32+12);
        assert(alternate_maps[0][top+32+27]==19*32+13);
        assert(alternate_maps[0][top+32+28]==19*32+15);
        assert(alternate_maps[0][top+64+30]==20*32+30);
    }
    for(unsigned i=0;i<5;i++)
        assert(alternate_maps[1][(5+i*3)*32+1]==18*32+1);
    for(unsigned y=6;y<=21;++y)for(unsigned x=0;x<32;++x)
        assert(alternate_maps[2][32*y+x]==((y>6 && y<21 && x>=2 && x<30)?19*32+16:8));
    assert(sub_frame[70]==7 && !sub_frame[MAP_CELLS+70] && !rings);
    assert(!memcmp(palettes+0x200,stock_palette,sizeof(stock_palette)));
    b.lowerWindows[0].x=2;
    assert(ui_bg_ready(heap,&b,1,1));
    B_REG16(0x05000400)=0x7fff;
    bg_callback(&b);
    assert(b.front==UI_BG_NONE && b.pending==0 && !upper_calls && !lower_calls);
    B_REG16(0x05000400)=stock_palette[0];
    bg_callback(&b);
    assert(b.front==0 && upper_planes==11 && lower_planes==1);
    assert(B_REG16(0x0400000e)==0x120b && bg_layout(&b));
    assert(B_REG32(0x04000010)==((unsigned)-56<<16));
    assert(visible_map[0][18*32+3]==INITIAL_TILE);

    b.lowerWindows[0].x=4;
    B_REG16(0x04000006)=191; bg_callback(&b);
    assert(B_REG32(0x04000010)==((unsigned)-56<<16));
    B_REG16(0x04000006)=192; owned_banks=0; bg_callback(&b);
    assert(B_REG32(0x04000010)==((unsigned)-56<<16));
    owned_banks=1; bg_callback(&b);
    assert(B_REG32(0x04000010)==((unsigned)-104<<16));

    b.preparing=1; b.lowerWindows[0].y=9;
    assert(ui_bg_ready(heap,&b,1,2));
    B_REG16(0x0400000e)=0;
    assert(!bg_layout(&b));
    bg_callback(&b);
    assert(b.front==0 && b.pending==1 && B_REG32(0x04000010)==((unsigned)-104<<16));
    B_REG16(0x0400000e)=0x120b;
    bg_callback(&b);
    assert(b.front==1 && upper_planes==13 && lower_planes==1);
    assert(B_REG16(0x0400000e)==0x130b && B_REG32(0x04000010)==((unsigned)-24<<16));
    b.lowerWindows[0].y=0;
    bg_callback(&b);
    assert(B_REG16(0x0400000e)==0x140b && B_REG32(0x04000010)==64u<<16);
    assert(B_REG32(0x04000018)==4);
    b.lowerWindows[0].y=9;
    bg_callback(&b);
    assert(!B_REG32(0x04000018) && B_REG16(0x0400000e)==0x130b);
    assert(visible_map[1][18*32+3]==INITIAL_TILE && bg_layout(&b));
    b.phase=UI_BG_STORAGE; b.attached=0; b.callbackOwned=0;
    assert(ui_bg_destroy(heap,&b,1) && bg_empty(&b));
    assert(!guide_hg_active(&b) && !hg_active(&b));
}

static void options(UiHeap *heap) {
    UiBg b={0}; prepare(&b,0);
    sub_frame[69]=7;
    B_REG16(0x050001a0)=0x7632;
    fail_read=4;
    assert(!hg_install(&b) && !hg_active(&b) && !guide_hg_active(&b));
    assert(!memcmp(palettes+0x200,stock_palette,sizeof(stock_palette)));
    assert(!rings && !sub_frame[MAP_CELLS+69]);
    fail_read=reads=0;
    assert(hg_install(&b) && hg_active(&b) && !guide_hg_active(&b) && reads==7);
    for (unsigned i=0;i<2;++i)
        for (unsigned k=0;k<MAP_CELLS;++k)
            assert(alternate_maps[i][k]==((k>=(12+6*i)*32 && k<21*32)?8:stock_maps[k]));
    assert(B_REG16(0x05000400)==0x7fff);
    assert(!memcmp(palettes+0x201,stock_palette+1,sizeof(stock_palette)-sizeof(BHalf)));
    assert(B_REG16(0x050005a0)==0x7632);
    assert(rings==2 && B_REG32(0x06200f80)==0xaaaaaaaau);
    for(unsigned i=0;i<2;++i){
        const BHalf *frame=sub_frame+i*MAP_CELLS;
        assert(frame[69]==7);
        assert(frame[18*32+3]==INITIAL_TILE);
        assert(frame[19*32+3]==0xd000+124);
        assert(frame[20*32+3]==0xd000+66);
        assert(frame[21*32+27]==0xd000+120);
        assert(frame[22*32+27]==0xd000+124);
    }
    b.lowerWindows[0].y=1;
    canvases[0][20*240]=0x12345678;
    main_vram[0x4b20/4]=0x12345678;
    assert(ui_bg_ready(heap,&b,1,1));
    assert(sub_vram[0x800/4]==0x12345678 && !main_vram[0x4b20/4] && !canvases[0][20*240]);
    B_REG16(0x05000400)=stock_palette[0];
    bg_callback(&b);
    assert(b.front==UI_BG_NONE && b.pending==0 && !upper_calls && !lower_calls);
    B_REG16(0x05000400)=0x7fff;
    bg_callback(&b);
    assert(b.front==0 && upper_planes==11 && lower_planes==1 && bg_layout(&b));
    /* 0 is the stock six-row map. Only generated alternate maps are valid. */
    for (unsigned h=0;h<256;++h) {
        b.lowerWindows[1].height=h;
        assert(!!bg_layout(&b)==(h<=3));
    }
    b.lowerWindows[1].height=0;
    assert(B_REG16(0x04001008)==0x1e01);

    b.preparing=1;
    b.lowerWindows[0].y=32|9;
    b.lowerWindows[1].height=3;
    b.lowerWindows[1].x=3;
    assert(ui_bg_ready(heap,&b,1,2));
    assert(cpu_map[0][18*32+3]==INITIAL_TILE);
    assert(cpu_map[1][18*32+3]==HIDDEN_TILE && cpu_map[1][21*32+27]==HIDDEN_TILE);
    assert(cpu_map[1][18*32+2]==INITIAL_TILE && cpu_map[1][22*32+3]==INITIAL_TILE);
    assert(B_REG16(0x04001008)==0x1e01);
    B_REG16(0x05000402)^=1;
    bg_callback(&b);
    assert(b.front==0 && b.pending==1 && B_REG16(0x04001008)==0x1e01);
    B_REG16(0x05000402)^=1;
    bg_callback(&b);
    assert(B_REG16(0x0400000e)==0x140b);
    B_REG16(0x0400000e)=0x150b;
    assert(!bg_layout(&b));
    B_REG16(0x0400000e)=0x140b;
    assert(b.front==1 && upper_planes==13 && lower_planes==1 && bg_layout(&b));
    assert(B_REG16(0x04001008)==0x1f01 && B_REG16(0x05000400)==0x7fff);
    assert(b.lowerWindows[0].width==3 && b.lowerWindows[1].width==3);
    assert(visible_map[1][18*32+3]==0xd000+17*30+3);
    assert(visible_map[1][18*32+6]==HIDDEN_TILE && visible_map[0][18*32+3]==INITIAL_TILE);

    B_REG16(0x04000006)=191; bg_callback(&b);
    assert(b.lowerWindows[0].width==3 && b.lowerWindows[1].width==3);
    B_REG16(0x04000006)=231; bg_callback(&b);
    assert(b.lowerWindows[0].width==3 && b.lowerWindows[1].width==3);
    B_REG16(0x04000006)=192; owned_banks=0; bg_callback(&b);
    assert(b.lowerWindows[0].width==3 && b.lowerWindows[1].width==3);
    owned_banks=1;
    /* The three blocked callbacks must leave the opening offset in place.
       Each legal VBlank advances both planes and the independent text job. */
    const unsigned slide[] = {8, 3, 1, 0};
    for (unsigned tick = 0; tick < 4; ++tick) {
        if (tick) bg_callback(&b);
        unsigned offset = (0u - slide[tick]) << 16;
        assert(B_REG32(0x04000018) == offset && B_REG32(0x0400001c) == offset);
        assert(b.lowerWindows[1].width == (tick + 1) * 3);
    }
    for(unsigned tick=3;tick<17;++tick)bg_callback(&b);
    assert(!b.lowerWindows[0].width && !b.lowerWindows[0].height);
    assert(b.lowerWindows[1].width==50 && !B_REG32(0x04000018) && !B_REG32(0x0400001c));
    assert(visible_map[1][21*32+27]==0xd000+20*30+27);
    assert(visible_map[1][22*32+3]==INITIAL_TILE && visible_map[0][18*32+3]==INITIAL_TILE);

    /* Dawn of the next scene: real destroy clears the marker and all slots. */
    b.phase=UI_BG_STORAGE; b.attached=0; b.callbackOwned=0;
    assert(ui_bg_destroy(heap,&b,1) && frees==5);
    assert(bg_empty(&b) && !hg_active(&b));
    reset_hardware(); prepare(&b,0);
    assert(ui_bg_ready(heap,&b,1,1)); bg_callback(&b);
    assert(upper_planes==2 && lower_planes==1 && visible_map[0][18*32+3]==INITIAL_TILE);
}

int main(void) {
    UiHeap heap={1};
    reset_hardware(); guide(&heap);
    reset_hardware(); themed_guide(&heap);
    reset_hardware(); options(&heap);
    puts("Guide isolation, Options preview banks, VBlank and backdrop guards");
}
"""


def region(text, first, last):
    start = text.index(first)
    return text[start:text.index(last, start + len(first))]


def substitute(text, mappings):
    for arm, host, count in mappings:
        if text.count(arm) != count:
            raise ValueError(f"Unexpected BG host mapping for {arm!r}")
        text = text.replace(arm, host)
    return text


def arm32_layout():
    native = (scena.N / "native_abi.h").read_text()
    window = (
        "typedef struct {\n"
        + region(native, "    UiNativeBgConfig360 *bg;", "} UiNativeWindow16;")
        + "} UiNativeWindow16;\n"
    )
    window = window.replace("UiNativeBgConfig360 *bg", "BWord bg").replace("void *pixels", "BWord pixels")
    bg = region((scena.N / "bg.h").read_text(), "typedef struct {", "#define UI_BG_STATIC_BALL")
    bg = bg.replace("void *roots", "BWord roots").replace("void *lowerRoots", "BWord lowerRoots")
    return window + bg


def generated_test():
    guide = runpy.run_path(str(scena.D / "guida.py"))
    code = guide["_background"](scena.bg())
    offsets = region(code, "_Static_assert(sizeof(UiBg)", "#define B_MAGIC")
    role = region(code, "static unsigned bg_count(", "static unsigned bg_size(")
    role += region(code, "enum { HG_OPTIONS_BANKS", "static unsigned bg_root(")
    cleanup = region(code, "static unsigned bg_empty(", "static unsigned bg_detached(")
    cleanup += region(code, "unsigned ui_bg_destroy(", "static unsigned bg_create(")
    layout = region(code, "static unsigned bg_layout(", "static void bg_palette(")
    layout += region(code, "static unsigned bg_static_valid(", "static unsigned bg_begin_allowed(")
    layout = substitute(layout, (
        ("(const volatile unsigned char *)0x05000400",
         "(const volatile unsigned char *)&B_REG16(0x05000400)", 1),
    ))
    install = region(code, "static unsigned hg_stock(", "unsigned ui_bg_install_ball(")
    install = substitute(install, (
        ("(volatile BHalf *)0x0600e000", "vram_map(0x0600e000)", 2),
        ("(volatile BHalf *)(0x06009000+2048*(n-1))", "vram_map(0x06009000+2048*(n-1))", 1),
        ("(volatile BHalf *)(0x0600f000+b->front*2048)", "vram_map(0x0600f000+b->front*2048)", 1),
        ("(volatile BHalf *)0x0600e800", "vram_map(0x0600e800)", 1),
        ("(volatile BHalf *)(0x06009000+2048*view)", "vram_map(0x06009000+2048*view)", 1),
        ("(volatile BHalf *)0x0620f000", "vram_map(0x0620f000)", 1),
        ("BHalf *stage=b->roots[1];", "BHalf *stage=mapped_cpu(b->roots[1]);", 1),
    ))
    publication = region(code, "unsigned ui_bg_ready(", "unsigned ui_bg_register(")
    publication = substitute(publication, (
        ("BHalf *map=b->roots[1+i];", "BHalf *map=mapped_cpu(b->roots[1+i]);", 1),
        ("(BWord *)b->roots[3+i]+20*240", "mapped_canvas(b->roots[3+i])+20*240", 1),
    ))
    return SERVICES + arm32_layout() + offsets + HARDWARE + role + cleanup + layout + install + publication + DRIVER


class OptionsBanksTest(unittest.TestCase):
    def test_guide_and_options_keep_separate_banks(self):
        for flags in (("-O2",), ("-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all")):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory(prefix="options-banks-") as name:
                exe = Path(name) / "host"
                subprocess.run(
                    ["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", *flags,
                     "-x", "c", "-", "-o", str(exe)],
                    input=generated_test(), text=True, check=True, timeout=30,
                )
                result = subprocess.run([exe], text=True, stdout=subprocess.PIPE, check=True, timeout=30)
                self.assertEqual(result.stdout.strip(),
                                 "Guide isolation, Options preview banks, VBlank and backdrop guards")


if __name__ == "__main__":
    unittest.main()
