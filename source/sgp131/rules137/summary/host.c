/* GPL-3.0-or-later. Based on native-guide/summary_guide.c.
 * Only the Summary presentation is live here. The old badge bit is the
 * permission to open in a vacant touch rectangle. It has no graphics.
 * The builder owns and zeroes 64 bytes at 01FF9FC0 for pointers/state/counters.
 * Every dynamic pointer is released before heap19 teardown. */

#define DISPLAY (*(volatile u32 *)0x04001000)
#define VRAM ((void *)0x06210000)
#define GPU_MAP ((void *)0x0620F800)
#define VISIBILITY 0x1F00u
#define MODAL_TILES 289u

typedef struct {
    GuideWindow window;
    u16 *map;
    u32 bytes;
    u16 first,tilecount,mapcount,padding;
    u32 fontScratch[164];
    u32 data[];
} Context;
typedef struct {
    u32 magic;
    Context *context;
    u8 *heap,*summary;
    u32 phase,panel,latch,visibility,opens,frees,failures,badge,pending,allocs,errors,reserved;
} Persistent;
#define P ((volatile Persistent *)0x01FF9FC0)
_Static_assert(sizeof(GuideWindow)==16,"Window ABI");
_Static_assert(sizeof(Persistent)==64,"Persistent reservation");
_Static_assert(sizeof(Context)+2*MODAL_TILES*32+2048<=LEASE_BYTES,"Modal cap");

static u8 *font_work(void) { return *(u8 **)0x0211188C; }

static int resources(u8 *s)
{
    if (*(u32 *)SYS!=0x020885DD || *(u8 **)(SYS+4)!=s) return 0;
    if (*(volatile u16 *)0x04001008!=0x1F10
        || *(volatile u32 *)0x04000240!=0x82848381
        || *(volatile u16 *)0x04000244!=0x8382
        || *(volatile u8 *)0x04000246!=0x8B
        || *(volatile u16 *)0x04000248!=0x8280) return 0;
    u8 *bg=*(u8 **)s,*f=font_work();
    if (!ram_range((u32)bg,0x168) || !ram_range((u32)f,0xBC)) return 0;
    u8 *b=bg+0xB8,*fd=*(u8 **)(f+0x9C);
    return *(u32 *)bg==19 && ram_range(*(u32 *)b,2048)
        && *(u32 *)(b+4)==2048 && !*(u32 *)(b+8)
        && !*(u32 *)(b+12) && !*(u32 *)(b+16)
        && *(u32 *)(b+20)==0x20000100
        && ram_range((u32)fd,0x80) && !*(u32 *)fd
        && *(u32 *)(fd+4)==0x02026069;
}

static void schedule(u8 *s) { *(u16 *)(*(u8 **)s+6)|=16; }
static int settled(u8 *s) { return !(*(u16 *)(*(u8 **)s+6)&16); }
static void visibility(u32 mask) { DISPLAY=(DISPLAY&~VISIBILITY)|mask; }

static u8 *saved_chars(Context *c) { return (u8 *)c->data; }
static u16 *saved_map(Context *c) { return (u16 *)(saved_chars(c)+307u*32); }
static u8 *bitmap(Context *c) { return (u8 *)(saved_map(c)+1024); }

static void font_save(Context *c)
{
    u8 *d=(u8 *)c->fontScratch;
    copy16(d,(void *)0x021D1F6E,6);
    copy16(d+8,(void *)0x021D1F94,512);
    copy16(d+520,font_work(),132);
}
static void font_restore(Context *c)
{
    u8 *d=(u8 *)c->fontScratch;
    copy16((void *)0x021D1F6E,d,6);
    copy16((void *)0x021D1F94,d+8,512);
    copy16(font_work(),d+520,132);
}

static void release_context(void)
{
    Context *c=P->context;
    if(c && (c->padding!=0xA6FE || *(u32 *)((u8 *)c+LEASE_BYTES-4)!=0x6C1EA5ED)) P->errors|=1;
    Lease l={P->heap,(volatile u32 *)c};
    if (lease_release(&l)) P->frees++;
    P->context=0;P->heap=0;P->badge=0;
}

/* Modal storage.
 * Only one raw lease. Save every borrowed tile and palette before use. */
#define BOARDS 307u
#define PAPER ((u16 *)0x050005A0)
#define RIM ((u16 *)0x050005E0)
#define COLORS_137 ((const u16 *)0x023D7ADE)
#define THEMES_137 ((const u16 *)0x023D7AC0)
#define READ_STYLE ((int (*)(u8 *,u8 *,u16 *))GUIDE_STYLE)
#define SOUND ((void (*)(u32))0x0200604D)
#define CALL_DRAW ((void (*)(GuideWindow *,u16 *,u32,u32))GUIDE_DRAW)
typedef struct {
    u16 reserved,paper[16],rim[16],theme;
    u8 glyph[64];
} Extra;
_Static_assert(sizeof(Context)+BOARDS*32+2048+MODAL_TILES*32+sizeof(Extra)+4<=LEASE_BYTES,"frame cap");
static Extra *extra(Context *c) { return (Extra *)(bitmap(c)+MODAL_TILES*32); }

static Context *acquire(u8 *s)
{
    Lease l={summary_heap(),0};
    if (!lease_acquire(&l))return 0;
    Context *c=(Context *)l.block;
    fill32(c,0,sizeof(Context));
    c->first=1;c->tilecount=BOARDS;c->mapcount=1024;
    c->map=*(u16 **)(*(u8 **)s+0xB8);c->bytes=LEASE_BYTES;
    c->padding=0xA6FE;*(u32 *)((u8 *)c+LEASE_BYTES-4)=0x6C1EA5ED;
    P->heap=l.heap;P->context=c;P->allocs++;
    u8 *tmp=bitmap(c);
    Extra *e=extra(c);
    if(!READ_STYLE(tmp,s,&e->theme)){ release_context();return 0; }
    copy16(saved_chars(c),(u8 *)VRAM+32,BOARDS*32);
    copy16(saved_map(c),c->map,2048);
    copy16(e->paper,PAPER,32);copy16(e->rim,RIM,32);
    copy16(PAPER,COLORS_137,32);
    copy16(PAPER+4,THEMES_137+3*e->theme,6);
    copy16(RIM,tmp+576,32);
    copy16((u8 *)VRAM+290*32,tmp,576);
    SOUND(1501);
    return c;
}

static void restore(Context *c)
{
    visibility(0);
    Extra *e=extra(c);
    copy16((u8 *)VRAM+32,saved_chars(c),BOARDS*32);
    copy16(c->map,saved_map(c),2048);
    copy16(PAPER,e->paper,32);copy16(RIM,e->rim,32);
    schedule(P->summary);
}


static void badge_remove(void){ P->badge=0; }

static void modal_draw(Context *c)
{
    u8 *tmp=bitmap(c);Extra *e=extra(c);
    GuideWindow *v=&c->window;
    v->bg=*(void **)P->summary;v->id=4;v->pal=13;v->pixels=tmp;
    u8 *src=*(u8 **)(font_work()+0x9C)+0x14;
    copy16(e->glyph,src,64);font_save(c);
    fill32(tmp,~0u,MODAL_TILES*32);
    CALL_DRAW(v,c->map,P->panel,e->theme);
    font_restore(c);copy16(src,e->glyph,64);
    copy16((u8 *)VRAM+32,tmp,MODAL_TILES*32);
    schedule(P->summary);
}

static void badge_create(u8 *s)
{
    if (!resources(s) || !settled(s) || !(DISPLAY&256)) return;
    u16 *map=*(u16 **)(*(u8 **)s+0xB8);
    for(u32 i=0;i<20;i++) if(map[(18+i/10)*32+21+i%10] || ((volatile u16 *)GPU_MAP)[(18+i/10)*32+21+i%10]) return;
    P->summary=s;P->visibility=DISPLAY&VISIBILITY;
    P->badge=1; P->pending=1;
}

/* Match both end caps of each button. The separate invisible Start
 * rectangle is active only outside this modal and keeps its native size. */
static int summary_event(void)
{
    u32 key=*(volatile u32 *)(SYS+0x3c);
    u32 touch=*(volatile u16 *)(SYS+0x64);
    if ((key&2) || (touch && in_rect(176,156,64,24))) return 3;
    if ((key&32) || (touch && in_rect(16,156,72,24))) return 1;
    if ((key&17) || (touch && in_rect(96,156,64,24))) return 2;
    return 0;
}

/* Always return 2 while modal. The existing hook will run the four
 * render-only operations at the end of Summary Main, then return FALSE.
 * Keep populating OAM on both engines. Hide only the sub display OBJ. */
static int modal_run(u8 *s)
{
    Context *c=P->context;
    if(P->phase==1) {
        if(!settled(s)) return 2;
        if(!resources(s) || !(c=acquire(s))) {
            P->failures++;visibility(P->visibility);P->phase=7;return 2;
        }
        P->phase=2;
    }
    if(P->phase==2) { modal_draw(c);P->phase=3;return 2; }
    if(P->phase==3) {
        if(settled(s)) { visibility(256);P->phase=4; }
        return 2;
    }
    if(P->phase==4) {
        if(P->latch) { if(released()) P->latch=0;return 2; }
        int event=summary_event();
        if(!event) return 2;
        P->latch=1;
        if(event==3 || (event==2 && P->panel==2)) P->phase=5;
        else if(event==2) { P->panel++;P->phase=2; }
        else if(P->panel) { P->panel--;P->phase=2; }
        if(P->phase!=4){ visibility(0); SOUND(P->phase==5?2368:1505); }
        return 2;
    }
    if(P->phase==5) { restore(c);P->phase=6;return 2; }
    if(P->phase==6) {
        if(settled(s)) { release_context();P->pending=1;P->phase=7;return 2; }
        return 2;
    }
    if(P->phase==7) {
        /* The native tail continues to update OAM while hidden. The original
         * post-wait VBlank callback transfers it before this next Main call. */
        if(P->pending) { visibility(P->visibility);P->pending=0; }
        if(released()) { P->phase=0;P->latch=0; }return 2;
    }
    return 0;
}

__attribute__((used,noinline,section(".text")))
int guide_main(u8 *s,int *state)
{
    P->magic=0x47554931;
    if(P->phase) return modal_run(s);
    if(P->pending && P->summary==s && settled(s)) { visibility(P->visibility);P->pending=0; }
    u8 *a=*(u8 **)(s+0x22C);
    int eligible=!((u32)a&3) && ram_range((u32)a,0x13) && *state==2 && s[0x7BC]==1 && a[0x12]==0 && (s[0x7BF]>>4)!=1;
    u32 keys=*(volatile u32 *)(SYS+0x48),repeat=*(volatile u32 *)(SYS+0x4C);
    u32 raw=*(volatile u32 *)(SYS+0x3C),touch=*(volatile u16 *)(SYS+0x64);
    if(eligible && P->summary==s && P->badge && !P->pending && !((keys&0x307)|(repeat&0xF0))
        && ((raw&8) || (touch && in_rect(168,144,80,16)))) {
        badge_remove();P->pending=0;P->panel=0;P->latch=1;P->phase=1;P->opens++;
        visibility(0);return 2;
    }
    int input=keys || (repeat&0xF0) || touch;
    if(!eligible || input) badge_remove();
    else if(!P->context && !P->pending) badge_create(s);
    return 0;
}

__attribute__((used,noinline,section(".text")))
void guide_cleanup(void)
{
    if(P->context) {
        restore(P->context);
        /* Exit disables callback immediately: commit its borrowed map now,
         * still hidden, before freeing the raw lease and allowing teardown. */
        copy16(GPU_MAP,P->context->map,2048);
        visibility(P->visibility);
        release_context();
    }
    P->badge=0;P->summary=0;P->phase=0;P->pending=0;P->latch=0;
}
