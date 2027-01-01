/* Help uses SUB BG5 outside the ball tiles. The welcome switches
 * from MAIN BG1 to a separate BG2 at VBlank, keeping the ball intact. */
#define EXT_TEXT ((const u8 *)0x023D3800u)
#define EXT_LIMIT 1536u
#define SUB_HELP 5u
#define WELCOME 2u
#define SUB_FRAME 256u
#define LOWER_EPOCH (*(volatile u16 *)0x023d9feeu)
#define INIT_HIDDEN FN(void (*)(void *,u32,const void *,u32,u32),0x0201ad0cu)
#define QUEUE_BLANK FN(u32 (*)(void (*)(u32,u32),u32,u32),0x0200e33cu)
#define END_TASK FN(void (*)(u32),0x0200e390u)

static void first_ball(void);
static void first_key(Window *w,unsigned left,unsigned y,unsigned a);
static void seal(Window *w);
static void extra_line(Window *w, unsigned index, unsigned y, unsigned kind);
static void first_show(u32 task,u32 epoch);

/* 0 sets up the lower screen, 1 thanks a new player, 2..13 describe
 * the selected option, 14 closes help.
 * 15 paints the keys on the main sheet and leaves both SUB layers alone.
 * Draw once per change of mode. Navigation never reloads this layer. */
u32 first_extra(u32 page, u32 frame) {
    if(page>15 || frame>=20)return 0;
    if(page==15){
        first_key(SGP_CONT_FIN,4,142,0);
        extra_line(SGP_CONT_FIN,0,1,0);
        return 1;
    }
    /* A task has no reference to a temporary window. Invalidate any
     * queued reveal before clearing, closing or replacing the message. */
    u16 epoch=LOWER_EPOCH+1;
    if(!epoch)epoch=1;
    LOWER_EPOCH=epoch;
    if(!page || page==14){
        ToggleBgLayer(SUB_HELP,0);
        if(!page)first_ball();
        return 1;
    }
    void *bg=SGP_UI->bg_cont;
    u32 t[7];
    for(unsigned i=0;i<7;i++)t[i]=((const u32 *)RIS_BGTMPL)[i];
    ((u8 *)t)[18]=29; /* screen base 0xe800 */
    unsigned intro=page==1;
    unsigned layer=intro?WELCOME:SUB_HELP;
    unsigned tile=intro?G_CORNICE_TILE:SUB_FRAME;
    ((u8 *)t)[19]=intro?4:1;  /* MAIN 0x10000 or SUB 0x4000 */
    ((u8 *)t)[21]=0;  /* in front of BG0 */
    Window w;
    w.pixels=0;
    INIT_HIDDEN(bg,layer,t,0,0);
    if(!BG_TILEMAP(bg,layer)){
        ToggleBgLayer(layer,0);
        return 0;
    }
    BG_ClearCharDataRange(layer,32,0,75);
    BgClearTilemapCommit(bg,layer);
    if(intro)AddWindowParameterized(bg,&w,layer,2,2,28,20,13,1);
    else AddWindowParameterized(bg,&w,layer,3,13,25,9,13,1);
    if(!w.pixels){
        ToggleBgLayer(layer,0);
        FreeBgTilemapBuffer(bg,layer);
        return 0;
    }
    FillWindowPixelBuffer(&w,255);
    LoadUserFrameGfx2(bg,layer,tile,15,frame,75);
    DrawFrameAndWindow2(&w,1,tile,15);
    if(intro){
        seal(&w);
        extra_line(&w,1,56,1);
        extra_line(&w,2,76,1);
        extra_line(&w,3,104,1);
    }else{
        volatile u16 *dst=(volatile u16 *)0x050005a0u;
        const u16 *colors=(const u16 *)0x023d7adeu;
        for(unsigned i=1;i<16;i++)dst[i]=colors[i];
        for(unsigned j=0;j<4;j++)extra_line(&w,4*(page-1)+j,4+16*j,page);
    }
    CopyWindowToVram(&w);
    RemoveWindow(&w);
    FreeBgTilemapBuffer(bg,layer);
    return QUEUE_BLANK(first_show,epoch,0)!=0;
}

/* The tile copy can finish halfway down the visible screen. The native
 * VBlank queue runs after DMA, so the first visible frame has both the
 * text and the full border. The task owns no heap objects. */
static void first_show(u32 task,u32 epoch) {
    volatile SgpUiState *u=SGP_UI;
    unsigned state=u->esito;
    if(LOWER_EPOCH==epoch && u->guard==SGP_UI_GUARD){
        if(state==6){
            ToggleBgLayer(1,0);
            ToggleBgLayer(WELCOME,1);
        }else if(state==1 || state==5)ToggleBgLayer(SUB_HELP,1);
    }
    END_TASK(task);
}

static void extra_line(Window *w,unsigned index,unsigned y,unsigned kind) {
    String *line=SGP_UI->stringa;
    const u8 *p=EXT_TEXT;
    unsigned off=p[2*index] | p[2*index+1]<<8;
    if(off<104)return;
    for(unsigned n=0;n+1<line->maxsize && off<EXT_LIMIT;n++) {
        unsigned code=p[off++];
        if(!code){
            if(!n)return;
            line->data[n]=0xffff;
            line->size=n;
            unsigned x=2;
            if(kind<2)x=(kind?112:130)-(FontID_String_GetWidth(0,line,0)>>1);
            AddTextPrinterWithColor(w,0,line,x,y,255,kind?0x01020f:0x0f0103,0);
            if(!kind)first_key(w,x-16,1,1);
            return;
        }
        if(code>253)return;
        line->data[n]=256+code;
    }
}

static void first_key(Window *w,unsigned left,unsigned top,unsigned a) {
    /* Align each 13 px key to the cap height of the adjacent line. */
    for(unsigned i=0;i<13;i++){
        unsigned edge=i<6?i:12-i;
        unsigned pad=edge>=4?0:edge==0?4:edge==1?2:1;
        unsigned y=top+1+i;
        u32 *row=(u32 *)w->pixels+224*(y>>3)+(y&7);
        for(unsigned x=left+pad;x<=left+12-pad;x++){
            unsigned shift=4*(x&7u);
            if(a)row[x&~7u]|=15u<<shift;
            else row[x&~7u]&=~(14u<<shift);
        }
    }
    String *line=SGP_UI->stringa;
    line->data[0]=a?0x12b:0x143;
    line->data[1]=0xffff;
    line->size=1;
    AddTextPrinterWithColor(w,0,line,left+4,top,255,a?0x030f00:0x0f0100,0);
}

/* Small two-tone ball and the two thin rules use the selected theme. */
static void seal(Window *w) {
    for(int j=-11;j<=11;j++){
        unsigned y=34+j;
        u32 *row=(u32 *)w->pixels+224*(y>>3)+(y&7);
        if(!j || j==1)
            for(unsigned x=48;x<176;x+=8)if(x<96 || x>=128)row[x]=0x44444444;
        for(int i=-11;i<=11;i++){
            int r=i*i+j*j;
            if(r>121)continue;
            unsigned x=112+i,shift=4*(x&7);
            unsigned ink=r<=6?15:r<=20 || r>=92 || (j>=-1 && j<=1)?1:j<0?8:15;
            row[x&~7u]&=~((15u-ink)<<shift);
        }
    }
}

static void first_ball(void) {
    u32 *src=SGP_CONT_FIN->pixels;
    FN(void (*)(void *,u32,u32,u32,u32),0x02007560u)(src,38,51,44896,3552);
    for(unsigned i=0;i<368;i++)((volatile u32 *)0x06200000u)[i]=src[i];
    for(unsigned i=0;i<512;i++)((volatile u32 *)0x0620F000u)[i]=src[368+i];
    for(unsigned i=0;i<8;i++)((volatile u32 *)0x05000400u)[i]=src[880+i];
    *(volatile u16 *)0x04001008u=0x1e01;
    *(volatile u32 *)0x04001010u=0;
    ToggleBgLayer(4,1);
}
