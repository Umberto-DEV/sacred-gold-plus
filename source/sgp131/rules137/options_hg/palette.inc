/* The same RGB555 gradient in Options and Guide. */
extern const BWord hg_style_pal[5][2];

static inline __attribute__((always_inline)) void hg_style_request(UiBg *b,unsigned theme){
    b->lowerWindows[1].palette=theme<5?theme:0;
}

static void hg_style_commit(const UiBg *b){
    unsigned theme=b->lowerWindows[1].palette;
    if(theme>=5)return;
    const BWord *p=hg_style_pal[theme];
    unsigned address=0x05000008;
    unsigned rgb=p[0];
    if(B_REG32(address)!=rgb)B_REG32(address)=rgb;
    if(B_REG16(0x0500000c)!=p[1])B_REG16(0x0500000c)=p[1];
}
