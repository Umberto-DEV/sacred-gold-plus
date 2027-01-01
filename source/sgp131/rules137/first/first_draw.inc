/* Overlay 36 hands us one 28 by 20 tile Window before a field exists.
 * Keep the native message border around the sheet. Slot 13 is private to
 * the Window until the existing exit releases its heap and tilemap. */
#include "first_text.h"

#ifndef FIRST_PALETTE
#define FIRST_PALETTE ((volatile u16 *)0x050001a0u)
#endif

/* RGB555. Entries 4 through 6 mirror options_hg.palette.values(). */
#ifndef first_themes
#define first_themes ((const u16 (*)[3])0x023D7AC0u)
#define first_colors ((const u16 *)0x023D7ADEu)
#endif

/* A row of 8 pixels is one word. All fills are within this window's
 * 560 tiles. No other background or frame tiles are written here. */
static u32 *first_line(unsigned y) {
    return (u32 *)SGP_CONT_FIN->pixels + (y>>3)*224 + (y&7);
}
static void first_arrow(unsigned x,unsigned y,int step) {
    for(unsigned i=0;i<5;i++,x+=step) {
        for(unsigned j=i;j<9-i;j++) {
            u8 *dst=(u8 *)(first_line(y+j)+(x&~7u))+((x&7u)>>1);
            unsigned shift=4*(x&1);
            *dst=(*dst&~(15u<<shift))|(1u<<shift);
        }
    }
}

/* A fixed 24-pixel pitch leaves the label and the choice aligned
 * even when a row becomes selected or its value changes width. */
static void first_strip(unsigned y,unsigned focus) {
    for(unsigned n=0;n<24;n++) {
        unsigned edge=n<2 || n>=22;
        u32 *p=first_line(y+n);
        for(unsigned x=0;x<224;x+=8) {
            unsigned ink=x<104?6:4;
            if(x>=112 && x<216 && n>=2 && n<22)
                ink=(n<4 || n>=20)?7:15;
            if(edge) ink=focus?8:7;
            p[x]=ink*0x11111111u;
        }
        p[216]=focus?0x88:0x77;
        if(!edge) {
            unsigned rim=focus?0x88:0x77;
            p[0]=(p[0]&0xffffff00u)|rim;
            p[104]=0x77444555u;
        }
    }
}

static void first_print(unsigned code,unsigned x,unsigned y,unsigned ink) {
    String *line=SGP_UI->stringa;
    u32 n=first_read(code,line->data,line->maxsize);
    if(!n)return;
    line->size=n;
    if(x>=112)x-=FontID_String_GetWidth(0,line,0)>>1;
    AddTextPrinterWithColor(SGP_CONT_FIN,0,line,x,y,255,ink,0);
}

static void avvio_draw(Avvio *s) {
    if(!s->painted_frame)FIRST_LOWER();
    unsigned frame=s->val[8],theme=s->val[9];
    if(frame>=20)frame=0;
    if(s->painted_frame!=frame+1) {
        LoadUserFrameGfx2(SGP_UI->bg_cont,1,G_CORNICE_TILE,G_CORNICE_PAL,frame,75);
        s->painted_frame=frame+1;
    }
    volatile u16 *pal=FIRST_PALETTE;
    for(unsigned i=1;i<16;i++)
        pal[i]=i>=4 && i<=6?first_themes[theme<5?theme:0][i-4]:first_colors[i];
    FillWindowPixelBuffer(SGP_CONT_FIN,0xff);
    for(unsigned y=0;y<20;y++) {
        u32 *p=first_line(y);
        for(unsigned x=0;x<224;x+=8)
            p[x]=y>=18?0x44444444u:(x<160?0x33333333u:0xaaaaaaaau);
    }
    first_print(FIRST_TITLE,4,1,0x0f0103);
    first_print(FIRST_VERSION,192,1,0x01020a);
    for(unsigned j=0;j<5 && s->top+j<s->count;j++) {
        unsigned id=avvio_id(s,s->top+j), y=20+j*24;
        first_strip(y,id==s->row);
        first_print(first_label(id),5,y+4,0x0f0106);
        first_print(first_choice(id,s->val[id]),164,y+4,s->valid[id]?0x01020f:0x0b0a0f);
        if(s->valid[id]) {
            first_arrow(116,y+8,-1);
            first_arrow(211,y+8,1);
        }
    }
    /* Five visible rows. Each option occupies an equal part of the track. */
    unsigned unit=s->count==8?15:10;
    for(unsigned i=0;i<120;i++){
        unsigned at=i-unit*s->top;
        unsigned bar=0x7aaa7f00u;
        if(at<5*unit) {
            unsigned grip=at-(5*unit/2-3);
            bar=grip<=6 && grip%2==0?0x1fff1f00u:0x11111f00u;
        }
        first_line(20+i)[216]|=bar;
    }
    PRESENT(15,0);
    first_print(first_hint(s->row,s->pending),23,142,s->pending?0x0d0a0f:0x01020f);
}
