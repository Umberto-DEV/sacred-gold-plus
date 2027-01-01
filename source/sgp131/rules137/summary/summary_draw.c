/* GPL-3.0-or-later. Summary BG4, using the same font, colour ramp,
 * tab and message frame as the field guide. 13 shared tiles, 276
 * writable tiles. The next 18 tiles belong to the player's frame. */
#ifndef B_RING
#define B_RING ((void (*)(GuideWindow *,u32,u32))0x0200E949)
#endif

static void sheet_run(u16 *map,u32 x,u32 y,u32 n,u32 tile)
{
    while (n--) map[y*32+x++]=0xd000|tile;
}

static void sheet_text(GuideWindow *w,u16 *map,u32 first,u32 x,u32 y,
                       u32 width,u32 id,u32 ink,u32 paper,u32 inset,u32 h)
{
    w->x=x; w->y=y; w->w=width; w->h=h; w->tile=first;
    u32 *base=w->pixels;
    w->pixels=base+8*(first-1);
    fill32(w->pixels,paper*0x11111111u,width*h*32);
    COLORS(ink,paper,ink==15?7:ink==1?2:paper);
    for (u32 row=0;row<h;row+=2) {
        u32 line=id+row/2;
        guide_line(w,line,inset?inset:(width*8-TEXT[24+line])/2,row*8);
    }
    for (u32 row=0;row<h;row++)
        for (u32 i=0;i<width;i++) map[(y+row)*32+x+i]=0xd000|first++;
    w->pixels=base;
}

void summary_draw(GuideWindow *w,u16 *map,u32 panel,u32 theme)
{
    (void)theme; /* Colours 4, 5 and 6 are selected when BG4 is acquired. */
    u32 *p=w->pixels;
    for (u32 i=0;i<8;i++) {
        p[i]=0xbbbbbbbb; p[8+i]=0xaaaaaaaa; p[16+i]=0x33333333;
        p[24+i]=0x66666666; p[32+i]=0xffffffff;
        p[40+i]=i<2?0xaaaaaaaa:0x33333333;
        u32 mask=0xffffffffu >> (4*(i<2?7:i==2?4:i==3?2:i==4?1:0));
        p[48+i]=i<2?0xaaaaaaaa:0xaaaaaaaa^(mask&0x99999999);
        p[56+i]=i<3?0xbbbbbbbb:i==3?0x44444444:0x66666666;
        p[64+i]=i<3?0x66666666:i==3?0x77777777:0xbbbbbbbb;
        p[72+i]=i<4?0xbbbbbbbb:i==4?0x44444444:0x66666666;
        p[80+i]=i<3?0x66666666:i==3?0x77777777:0xbbbbbbbb;
        p[88+i]=i<4?0xbbbbbbbb:i==4?0xffffffff:0xaaaaaaaa;
        p[96+i]=i<3?0xaaaaaaaa:i==3?0x77777777:0xbbbbbbbb;
    }
    sheet_run(map,0,0,1024,1);
    for (u32 y=0;y<3;y++) {
        sheet_run(map,0,y,19,y?3:6);
        sheet_run(map,19,y,13,2);
    }
    map[18]=0xd007;
    sheet_text(w,map,14,1,1,8,15,15,3,5,2);
    sheet_text(w,map,30,27,1,4,21+panel,1,10,0,2);
    sheet_run(map,0,3,32,8);
    sheet_run(map,0,4,64,4);
    sheet_run(map,0,6,32,9);
    sheet_text(w,map,38,1,4,20,panel*4,15,6,5,2);

    sheet_run(map,2,8,27,5);
    sheet_run(map,2,15,27,5);
    u32 body=panel==2 && *(volatile u32 *)(SYS+0x34)==3?12:panel*4+1;
    sheet_text(w,map,78,2,9,27,body,1,15,5,6);
    w->y=8; w->h=8;
    B_RING(w,290,15);

    for (u32 button=0;button<3;button++) {
        u32 x=2+button*10,n=button?8:9,primary=button==1;
        u32 id=primary && panel==2?18:button==2?19:16+button;
        sheet_run(map,x,19,n,primary?10:12);
        sheet_run(map,x,22,n,primary?11:13);
        sheet_text(w,map,button?242+16*button:240,x,20,n,id,
                   primary?15:(!button && !panel?11:1),primary?6:10,0,2);
    }
}
