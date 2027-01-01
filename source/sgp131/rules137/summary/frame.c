/* GPL-3.0-or-later. First part of a raw lease before publication. */
#define NARC_READ ((void (*)(void *,u32,u32,u32,u32))0x02007561)
/* Consult player options only inside the validated player section. If a
 * caller supplies a private options copy its padding is not a colour. */
static u32 style(u8 *s,u16 *color)
{
    u32 save=*(u32 *)0x021D2228;
    u16 *opt=*(u16 **)(s+4);
    if (((u32)opt&1) || !ram_range((u32)opt,2)) return 0;
    if (!(save&3) && save-0x02000000u<=0x003c0000u-0x2330cu &&
        *(u32 *)(save+0x2305c)==0xde4) {
        u32 offset=*(u32 *)(save+0x2302c);
        if (!(offset&3) && offset<0xde4 && (u32)opt==save+16+offset) {
            u32 id=opt[1]-0xc960u;
            if(id<5)*color=id;
        }
    }
    u32 frame=(*opt>>10)&31;
    return frame<20?frame:0;
}

static int read_frame(u8 *tmp,u32 frame)
{
    fill32(tmp,0,608);
    NARC_READ(tmp,38,51,128+608*frame,608);
    u32 crc=~0u;
    for(u32 i=0;i<608;i++){
        crc^=tmp[i];
        for(u32 n=0;n<8;n++)crc=(crc>>1)^(0xedb88320u&(0u-(crc&1)));
    }
    return ~crc==((const u32 *)CHECKS)[frame];
}


int read_style(u8 *tmp,u8 *s,u16 *color)
{
    *color=0;
    u8 *a=*(u8 **)(s+0x22C);
    if (((u32)a&3) || !ram_range((u32)a,0x13))return 0;
    u16 *cpu=*(u16 **)(*(u8 **)s+0xB8);volatile u16 *gpu=(volatile u16 *)0x0620F800;
    for(u32 i=0;i<1024;i++)if(cpu[i]!=gpu[i])return 0;
    return read_frame(tmp,style(a,color));
}
