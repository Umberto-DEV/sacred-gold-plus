/* HG background banks. Bank A (MAIN BG) is ours from enter through retire.
 * The two private foreground canvases start at 0 and 0x10000.
 * Tiles 0x8000..0x8fff, maps 9000..A7FF, B000..B7FF, E000 and E800, palettes 0/1.
 * Read only the original game members, before either surface is live. */
static unsigned hg_part(UiBg *b,unsigned id,unsigned off,unsigned size,unsigned dest,unsigned crc){
    unsigned char *scratch=b->roots[3];
    for(unsigned j=0;j<size;j+=4)*(BWord *)(scratch+j)=0;
    ((void (*)(void *,unsigned,unsigned,unsigned,unsigned))0x02007561u)(scratch,id<32?72:38,id&31,off,size);
    if(bg_crc(scratch,size)!=crc)return 0;
    for(unsigned j=0;j<size;j+=4)B_REG32(dest+j)=*(BWord *)(scratch+j);
    return 1;
}
static unsigned hg_stock(UiBg *b){
    if(!hg_part(b,2,40,64,0x05000000,0x44d650fbu) ||
       !hg_part(b,7,48,4096,0x06008000,0x37f89c8bu) ||
       !hg_part(b,17,36,2048,0x0600e000,0x40e448a4u) ||
       !hg_part(b,18,36,448,0x0600e800,0x0200acd9u))return 0;
    volatile BHalf *cursor=(volatile BHalf *)0x0600e800;
    for(unsigned j=224;j<1024;j++)cursor[j]=0;
    B_REG16(0x0400000e)=0x1c0b;B_REG32(0x0400001c)=0;
    B_REG16(0x04000008)=0x1d0a;B_REG32(0x04000010)=0;
    return 1;
}
static unsigned hg_install(UiBg *b){
    if(!hg_stock(b) ||
       !hg_part(b,32,48,288,0x06005c00,0xbd36f540u) ||
       !hg_part(b,32,48,288,0x06015c00,0xbd36f540u) ||
       !hg_part(b,57,40,32,0x05000180,0xfbe7ca8au))return 0;
    volatile BHalf *map=(volatile BHalf *)0x0600e000;
    /* Reuse the game's wide carousel from the Frame option for all values. */
    for(unsigned row=3;row<18;row+=3)
        for(unsigned j=0;j<96;j++)map[row*32+j]=map[18*32+j];
    /* Each stock Frame carousel has a 32-pixel arrow well on each side.
     * Keep a single tile of trim, extend the value inset across the middle. */
    for(unsigned row=3;row<=18;row+=3){
        volatile BHalf *slot=map+32*(row+1);
        slot[15]=0x2d;slot[16]=0x2e;slot[28]=0x2e;slot[29]=0x42d;
    }
    /* Compact third sheet. Custom uses the full six-row scrolling map. */
    for(unsigned n=1;n<=2;n++){
        volatile BHalf *sheet=(volatile BHalf *)(0x06009000+2048*(n-1));
        for(unsigned k=0;k<1024;k++)sheet[k]=(k>=(6+6*n)*32 && k<21*32)?8:map[k];
    }
    for(unsigned j=0;j<8;j++){
        B_REG32(0x06005d20+4*j)=0xaaaaaaaau;
        B_REG32(0x06015d20+4*j)=0xaaaaaaaau;
    }
    /* SUB BG0 keeps tiles 0..45 of the original ball. Draw the original
     * message border into each hidden map before either display goes live.
     * Each front has its own frame tiles and palette. Tile 124 is paper. */
    BHalf *stage=b->roots[1];
    volatile BHalf *sub=(volatile BHalf *)0x0620f000;
    UiNativeWindow16 q;
    q.bg=b->roots[0];q.bgId=1;q.x=3;q.y=19;q.width=25;q.height=4;
    q.baseTile=0;q.pixels=0;
    for(unsigned j=0;j<1024;j++)sub[1024+j]=sub[j];
    for(unsigned i=0;i<2;i++){
        q.palette=14+i;
        B_RING(&q,128+i*32,14+i);
        for(unsigned j=18*32;j<24*32;j++){
            unsigned x=j&31,y=j>>5;
            if(y>=19 && y<=22 && x>=3 && x<28){
                unsigned tile=y==19 || y==22?124:64+30*(y-20)+x-1;
                sub[i*1024+j]=0xd000+tile;
            }else if(stage[j])sub[i*1024+j]=stage[j];
        }
    }
    for(unsigned j=0;j<8;j++)B_REG32(0x06200f80+4*j)=0xaaaaaaaau;
    bg_palette(0x050005a0,(const void *)0x050001a0);
    /* The battle BG is opaque. Transparent pixels in the new frame
     * used to expose its green key at index 0. Keep the other 15 colors. */
    B_REG16(0x05000400)=0x7fff;
    b->lowerWindows[1].baseTile=HG_OPTIONS_BANKS;
    return 1;
}
/* Only Settings uses a static lower background. Its unused window descriptor
 * contributes four scalar bytes, never pointers or allocation slots.
 * x=front tag, y=pending tag with bit 5 for vertical navigation, width=remaining displacement, height=direction.
 * A tag contains slot+1 and the page. Zero hides the cursor for dialogs. */
static void hg_slide(UiBg *b){
    UiNativeWindow16 *m=b->lowerWindows;
    unsigned tag=m->x,y=tag&7;
    unsigned cursor=y?(unsigned)(16-24*y):64u;
    /* Reveal the two lines in VRAM in 8 px columns. The print job and
       tilemap of the next page live on the other canvas. */
    if(m[1].width<50 && m[1].y){
        volatile BHalf *map=(volatile BHalf *)(0x0600f000+b->front*2048);
        for(unsigned n=0;n<m[1].y && m[1].width<50;n++){
            unsigned t=m[1].width++,j=t<25?18:20,k=3+(t<25?t:t-25);
            map[32*j+k]=0xd000+(j-1)*30+k;
            map[32*j+32+k]=0xd000+j*30+k;
        }
    }
    /* One VBlank operation moves the focus, printing and stock background
       together. The front is coherent even if a second edge arrives early. */
    int dist=m->width;
    if(m->height&1)dist=-dist;
    unsigned offset=(m->height&2)?(unsigned)dist<<16:(unsigned short)dist;
    B_REG32(0x04000014+4*b->front)=offset;
    B_REG32(0x0400001c)=offset;
    B_REG32(0x04000010)=offset+(cursor<<16);
    m->width=m->width==8?3u:m->width>>1;
    if(!m->width)m->height=0;
}
static void hg_commit(UiBg *b,unsigned index){
    UiNativeWindow16 *m=b->lowerWindows;
    unsigned old=m->x,tag=m->y&31;
    if(old && tag && (old>>3)!=(tag>>3)){
        m->width=8;m->height=((tag>>3)==(((old>>3)+1)&3))?1:0;
        if(m->y&32)m->height|=2;
    }else m->width=0;
    m->x=tag;m->y=tag;
    m[1].y=m[1].x;m[1].width=0;
    B_REG16(0x0400000e)=m[1].height?0x110b+256*m[1].height:0x1c0b;
    B_REG16(0x04001008)=0x1e01+index*256;
    B_REG32(0x04000014+4*index)=0;
    hg_slide(b);
}
