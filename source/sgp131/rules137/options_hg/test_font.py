"""Compare the generated Options glyph painter with scalar HGSS 4bpp rules."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from sgp131.rules137.options_hg import scena


HOST = r"""
#include <assert.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(CHAR_BIT == 8 && sizeof(unsigned) == 4 && sizeof(unsigned short) == 2,
               "DS unit sizes");

/* The job uses host pointers. Only the unrelated DS binding services are
 * mocked. Palette construction, glyph lookup and job advancement are emitted
 * by the production generator. */
typedef enum { UI_FONT_ACTIVE, UI_FONT_DONE, UI_FONT_DEFER, UI_FONT_REFUSE,
               UI_FONT_INVALID, HOST_HOLD } UiFontStatus;
typedef struct { unsigned char *root; unsigned reserved[3]; } Owner;
typedef struct { unsigned *pixels; unsigned width, height; } Window;
typedef struct {
    const unsigned short *current;
    Window *window;
    unsigned fg, bg, shadow, x, current_x, current_y;
} Printer;
struct Lease;
typedef struct {
    struct Lease *lease;
    Owner *owner, owner_snapshot;
    Window window;
    Printer printer;
    const unsigned short *text;
    unsigned consumed, expected_x, expected_y, lines, pixel_bytes;
    unsigned phase, units, policy, cap, front, scratch;
} UiFontPrintJob;
typedef struct Lease {
    UiFontPrintJob *job;
    const void *cache;
    const void *widths;
    unsigned identity;
} UiFontLease;
typedef struct {
    Window *window;
    unsigned front, pixel_bytes, scratch;
    struct { Owner *owner; unsigned offset, units, policy; } text;
} UiFontRequest;

static unsigned rio(void) { return 1; }
static unsigned fspan(uintptr_t pos, size_t size) { return pos && size; }
static unsigned fprinter(const UiFontPrintJob *j) {
    return j->printer.current==j->text+j->consumed && j->consumed<j->units;
}
static unsigned fequal(const void *a,const void *b,unsigned n) { return !memcmp(a,b,n); }
static unsigned fwindow(const Window *w,unsigned bytes) {
    return w->pixels && w->width*w->height*32==bytes;
}
static void fzero(void *dest,unsigned size) { memset(dest,0,size); }
static unsigned fparts(UiFontLease *l,UiFontPrintJob *j,const UiFontRequest *request) {
    assert(l->job==j && request->window==j->printer.window && request->text.owner==j->owner);
    assert(request->text.units==j->units && request->text.policy==j->policy);
    assert(request->text.offset==0 && request->pixel_bytes==j->pixel_bytes);
    return 1;
}
static unsigned fidentity(UiFontLease *l) { return l->identity; }
static UiFontStatus fhold(UiFontLease *l) { assert(l->job); return HOST_HOLD; }
static void fretire(UiFontLease *l,UiFontPrintJob *j,unsigned phase) {
    assert(l->job==j);
    j->phase=phase; l->job=NULL;
}
"""

DRIVER = r"""
enum { COUNT=509, GLYPH_WORDS=32, MAX_STRIDE=30, MAX_ROWS=4, GUARD=4,
       MAX_WORDS=MAX_STRIDE*MAX_ROWS*8+2*GUARD };
static unsigned short cache[COUNT][GLYPH_WORDS];
static unsigned char widths[COUNT];

/* HGSS font_data.c lays out 16x16 as four 8x8 tiles in reading order.
 * text.c expands each 2bpp scanline high byte first, high bits first;
 * bg_window.c writes only nonzero 4bpp samples to a little-endian tile. */
static void native_pixels(const unsigned short *src,unsigned char *out,unsigned stride,
                          unsigned x,unsigned y,unsigned w,const unsigned char colors[4]) {
    for(unsigned sy=0;sy<16;++sy){
        for(unsigned sx=0;sx<w;++sx){
            unsigned tile=(sy/8)*2+sx/8;
            unsigned short row=src[tile*8+sy%8];
            unsigned sample=(row>>(14-2*(sx%8)))&3;
            unsigned color=colors[sample];
            if(!color)continue;
            unsigned px=x+sx, py=y+sy;
            unsigned offset=((py/8)*stride+px/8)*32+(py%8)*4+(px%8)/2;
            unsigned nibble=(px%2)*4;
            out[offset]=(out[offset]&~(15u<<nibble))|(color<<nibble);
        }
    }
}

static unsigned random_word(unsigned *state) {
    *state^=*state<<13; *state^=*state>>17; *state^=*state<<5;
    return *state;
}

static void seed(void) {
    unsigned state=0x5ca7a9e3;
    for(unsigned id=0;id<COUNT;++id){
        widths[id]=(id%16)+1;
        for(unsigned word=0;word<GLYPH_WORDS;++word)
            cache[id][word]=(unsigned short)random_word(&state);
    }
    for(unsigned i=0;i<GLYPH_WORDS;++i){
        cache[0][i]=0; cache[1][i]=0x5555; cache[2][i]=0xaaaa; cache[3][i]=0xffff;
        cache[4][i]=0x1be4; cache[5][i]=i%2?0xc006:0x6003;
    }
    /* Make each corner of each source tile separately visible. */
    for(unsigned tile=0;tile<4;++tile){
        memset(cache[6+tile],0,sizeof(cache[6+tile]));
        cache[6+tile][tile*8]=0x4002;
        cache[6+tile][tile*8+7]=0xc001;
    }
}

static unsigned initialize(unsigned *out,unsigned *expected,unsigned stride,unsigned rows,
                           unsigned salt) {
    unsigned words=stride*rows*8+2*GUARD;
    /* Distinct bytes and nibbles expose bad masks even where a glyph is blank. */
    for(unsigned i=0;i<words;++i)out[i]=random_word(&salt);
    memcpy(expected,out,words*sizeof(*out));
    return words;
}

static void same_pixels(const unsigned *actual,const unsigned *expected,unsigned words,
                        unsigned id,unsigned stride,unsigned x,unsigned y,unsigned w,
                        const unsigned char colors[4]) {
    if(memcmp(actual,expected,words*sizeof(*actual))){
        for(unsigned i=0;i<words;++i)if(actual[i]!=expected[i]){
            fprintf(stderr,"glyph %u stride %u at %u,%u width %u colors %u/%u/%u "
                    "word %u: %08x != %08x\n",id,stride,x,y,w,colors[1],colors[2],colors[3],
                    i,actual[i],expected[i]);
            abort();
        }
    }
}

static void one_glyph(unsigned id,unsigned stride,unsigned x,unsigned y,unsigned w,
                      const unsigned char colors[4]) {
    unsigned actual[MAX_WORDS], expected[MAX_WORDS];
    unsigned words=initialize(actual,expected,stride,MAX_ROWS,id+x+y+w+1);
    unsigned char pairs[16];
    for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b)
        pairs[a*4+b]=colors[a]+16*colors[b];
    native_pixels(cache[id-1],(unsigned char *)(expected+GUARD),stride,x,y,w,colors);
    hg_glyph(cache[id-1],actual+GUARD,stride,x,y,w,pairs);
    same_pixels(actual,expected,words,id,stride,x,y,w,colors);
}

static void job(UiFontLease *lease,UiFontPrintJob *print,Owner *owner,Window *window,
                unsigned *pixels,const unsigned short *text,unsigned units,unsigned x,unsigned y,
                const unsigned char colors[4]) {
    memset(print,0,sizeof(*print)); memset(owner,0,sizeof(*owner));
    *window=(Window){pixels,MAX_STRIDE,MAX_ROWS}; owner->root=(unsigned char *)text;
    print->owner=owner; print->owner_snapshot=*owner; print->window=*window;
    print->lease=lease; print->phase=UI_FONT_ACTIVE; print->text=text; print->units=units;
    print->pixel_bytes=MAX_STRIDE*MAX_ROWS*32;
    print->expected_x=x; print->expected_y=y;
    print->printer=(Printer){text,window,colors[1],colors[3],colors[2],x,x,y};
    *lease=(UiFontLease){print,cache,widths,1};
}

static void check_jobs(void) {
    unsigned actual[MAX_WORDS], expected[MAX_WORDS];
    const unsigned char palettes[][4]={{0,1,2,3},{0,0,15,0},{0,9,0,13},{0,12,12,4}};
    for(unsigned id=1;id<=COUNT;++id){
        UiFontLease lease; UiFontPrintJob print; Owner owner; Window window;
        unsigned short text[]={id,0xffff};
        unsigned y=(id&1)?MAX_ROWS*8-16:9;
        unsigned x=MAX_STRIDE*8-widths[id-1];
        const unsigned char *colors=palettes[id%4];
        unsigned words=initialize(actual,expected,MAX_STRIDE,MAX_ROWS,id);
        job(&lease,&print,&owner,&window,actual+GUARD,text,2,x,y,colors);
        native_pixels(cache[id-1],(unsigned char *)(expected+GUARD),MAX_STRIDE,x,y,widths[id-1],colors);
        assert(fstep_checked(&lease,&print,1)==UI_FONT_ACTIVE);
        assert(lease.job==&print && print.expected_x==x+widths[id-1] && print.expected_y==y);
        assert(print.consumed==1 && print.printer.current==text+1 && !print.lines);
        same_pixels(actual,expected,words,id,MAX_STRIDE,x,y,widths[id-1],colors);
        assert(fstep_checked(&lease,&print,1)==UI_FONT_DONE);
        assert(!lease.job && print.consumed==2 && print.printer.current==text+2);
        same_pixels(actual,expected,words,id,MAX_STRIDE,x,y,widths[id-1],colors);
    }

    {
        UiFontLease lease; UiFontPrintJob print; Owner owner; Window window;
        const unsigned short text[]={509,0xe000,17,0xffff};
        const unsigned char *colors=palettes[0];
        unsigned words=initialize(actual,expected,MAX_STRIDE,MAX_ROWS,17);
        job(&lease,&print,&owner,&window,actual+GUARD,text,4,11,0,colors);
        print.policy=print.cap=1;
        native_pixels(cache[508],(unsigned char *)(expected+GUARD),MAX_STRIDE,11,0,widths[508],colors);
        native_pixels(cache[16],(unsigned char *)(expected+GUARD),MAX_STRIDE,11,16,widths[16],colors);
        assert(fstep_checked(&lease,&print,8)==UI_FONT_DONE);
        assert(!lease.job && print.lines==1 && print.expected_x==11+widths[16] && print.expected_y==16);
        same_pixels(actual,expected,words,509,MAX_STRIDE,11,0,widths[508],colors);
    }

    for(unsigned i=0;i<7;++i){
        UiFontLease lease; UiFontPrintJob print; Owner owner; Window window;
        unsigned short text[]={i==0?0:i==1?510:i==2?0xe000:i==3?0xffff:509,0xffff};
        unsigned saved=widths[508];
        unsigned x=i==5?MAX_STRIDE*8-saved+1:7, y=i==6?17:0;
        const unsigned char *colors=palettes[3];
        unsigned words=initialize(actual,expected,MAX_STRIDE,MAX_ROWS,i+1);
        job(&lease,&print,&owner,&window,actual+GUARD,text,2,x,y,colors);
        if(i==4)widths[508]=17;
        assert(fstep_checked(&lease,&print,8)==UI_FONT_INVALID && !lease.job);
        assert(!print.consumed);
        same_pixels(actual,expected,words,text[0],MAX_STRIDE,x,y,saved,colors);
        widths[508]=saved;
    }
}

static void check_copy(void) {
    enum { BYTES=1040 };
    _Alignas(4) unsigned char src[BYTES], unchanged[BYTES], actual[BYTES], expected[BYTES];
    unsigned state=0xf752891f;
    for(unsigned i=0;i<BYTES;++i)src[i]=(unsigned char)random_word(&state);
    memcpy(unchanged,src,BYTES);
    for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b)for(unsigned n=0;n<=1024;++n){
        memset(expected,0xb6,BYTES); memset(actual,0xb6,BYTES);
        memcpy(expected+4+a,src+4+b,n);
        fcopy(actual+4+a,src+4+b,n);
        assert(!memcmp(expected,actual,BYTES) && !memcmp(src,unchanged,BYTES));
    }
    /* With exact-size objects ASan also detects reads beyond an odd tail. */
    for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b)for(unsigned n=1;n<=64;++n){
        unsigned char *in=malloc(n+b), *out=malloc(n+a);
        assert(in && out);
        memcpy(in,src,n+b); memset(out,0xb6,n+a);
        fcopy(out+a,in+b,n);
        assert(!memcmp(src+b,out+a,n) && !memcmp(src,in,n+b));
        for(unsigned k=0;k<a;++k)assert(out[k]==0xb6);
        free(in); free(out);
    }
}

int main(void) {
    const unsigned short endian=0x0001;
    assert(*(const unsigned char *)&endian==1);
    seed();
    const unsigned char standard[4]={0,5,10,15}, holes[4]={0,0,8,2};
    for(unsigned id=1;id<=COUNT;++id)for(unsigned w=0;w<=16;++w)for(unsigned a=0;a<8;++a){
        unsigned stride=id%2?4:MAX_STRIDE;
        one_glyph(id,stride,a,(3*a+id)%8,w,standard);
        one_glyph(id,stride,stride*8-w-a,MAX_ROWS*8-16-(7-a),w,holes);
    }
    for(unsigned id=1;id<=10;++id)for(unsigned w=0;w<=16;++w)
        for(unsigned x=0;x<8;++x)for(unsigned y=0;y<8;++y)
            one_glyph(id,4,x,y,w,holes);
    for(unsigned fg=0;fg<16;++fg)for(unsigned sh=0;sh<16;++sh)for(unsigned bg=0;bg<16;++bg){
        const unsigned char colors[4]={0,fg,sh,bg};
        one_glyph(5,4,7,5,15,colors);
    }
    check_jobs();
    check_copy();
    puts("509 synthetic glyphs, native pixels, generated jobs and fcopy passed");
}
"""


def region(source, start, stop):
    begin = source.index(start)
    return source[begin:source.index(stop, begin + len(start))]


def generated_test():
    source = scena.font_source()
    copy = region(source, "static void fcopy(", "static void fzero(")
    glyph_and_job = region(source, "static void hg_glyph(", "UiFontStatus ui_font_step(")
    # Widen integer address casts for the host ABI. The font blend and job
    # logic are compiled as generated, including bounds checks and lookup.
    for pointer in ("j,", "j->owner,", "j->printer.window,", "j->text", "j->owner_snapshot.root"):
        pattern = "(unsigned)" + pointer
        if glyph_and_job.count(pattern) != 1:
            raise ValueError(f"Unexpected font host mapping for {pattern}")
        glyph_and_job = glyph_and_job.replace(pattern, pattern.replace("(unsigned)", "(uintptr_t)"))
    return HOST + copy + glyph_and_job + DRIVER


class OptionsFontTest(unittest.TestCase):
    def test_native_pixels_and_copy(self):
        program = generated_test()
        for flags in (("-O2",), ("-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all")):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory(prefix="options-font-") as name:
                exe = Path(name) / "host"
                subprocess.run(
                    ["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", *flags,
                     "-x", "c", "-", "-o", str(exe)],
                    input=program, text=True, check=True, timeout=30,
                )
                result = subprocess.run([exe], text=True, stdout=subprocess.PIPE, check=True, timeout=30)
                self.assertEqual(result.stdout.strip(),
                                 "509 synthetic glyphs, native pixels, generated jobs and fcopy passed")


if __name__ == "__main__":
    unittest.main()
