#include <assert.h>

typedef unsigned short BHalf;
typedef unsigned int BWord;
typedef struct {
    unsigned magic,generation,phase,owned,pending,front,attached,fontReady,rows;
    unsigned role,lowerRows,complete,preparing,pendingVersion,version[2];
    struct { unsigned char palette; } lowerWindows[2];
} UiBg;

enum { B_MAGIC=17, UI_BG_DISPLAY=2, UI_BG_NONE=2, UI_BG_STATIC_BALL=4 };
static unsigned native_kind, lock, checks, palette_access, upper_mask;
static unsigned expected_theme;
static BHalf line, upper_brightness, bottom_brightness;
static union { BHalf h[256]; BWord w[128]; } palette;

static volatile BHalf *reg16(unsigned address){
    assert(lock==1);
    switch(address){
    case 0x04000006:return &line;
    case 0x0400006c:return &upper_brightness;
    case 0x0400106c:return &bottom_brightness;
    default:
        assert(address==0x0500000c);
        ++palette_access;
        return &palette.h[6];
    }
}
static volatile BWord *reg32(unsigned address){
    assert(lock==1 && (address==0x05000008));
    ++palette_access;
    return &palette.w[(address-0x05000000)/4];
}
#define B_REG16(a) (*reg16(a))
#define B_REG32(a) (*reg32(a))

/* STYLE_FRAGMENT */

static unsigned bg_state(const UiBg *b){return b!=0;}
static unsigned bg_all(const UiBg *b){(void)b;return 31;}
static unsigned bg_attached(const UiBg *b){(void)b;return 3;}
static unsigned bg_role(const UiBg *b){return b->role==0;}
static unsigned bg_banks_coherent(void){return checks&1;}
static unsigned bg_layout(const UiBg *b){(void)b;return checks&2;}
static unsigned bg_static_valid(const UiBg *b){(void)b;return checks&4;}
static unsigned B_DISABLE(void){assert(!lock);lock=1;return 0;}
static void B_RESTORE(unsigned mask){assert(lock==1 && mask==0);lock=0;}
static unsigned hg_active(const UiBg *b){(void)b;return native_kind==1;}
static unsigned guide_hg_active(const UiBg *b){(void)b;return native_kind==2;}
static void hg_commit(UiBg *b,unsigned i){assert(lock==1 && i==b->front && native_kind==1);}
static void guide_hg_cursor(UiBg *b,unsigned i){assert(lock==1 && i==b->front && native_kind==2);}
static void B_A(unsigned mask){
    assert(lock==1);
    if(native_kind){
        assert(palette.w[2]==hg_style_pal[expected_theme][0]);
        assert(palette.h[6]==hg_style_pal[expected_theme][1]);
    }
    upper_mask=mask;
}
static void B_B(unsigned mask){assert(lock==1 && mask==1);}
static void bg_barrier(void){assert(lock==1);}

/* PUBLISH_FRAGMENT */

static UiBg initial(unsigned front){
    return (UiBg){.magic=B_MAGIC,.generation=1,.phase=UI_BG_DISPLAY,.owned=31,
        .pending=1,.front=front,.attached=3,.fontReady=1,.rows=0x3fffff,
        .lowerRows=UI_BG_STATIC_BALL,.complete=1,.preparing=UI_BG_NONE,
        .pendingVersion=1,.version={0,1}};
}
int main(void){
    UiBg b;
    for(unsigned scene=1;scene<=2;scene++){
        native_kind=scene;
        for(unsigned color=0;color<=5;color++){
            b=initial(UI_BG_NONE);
            checks=7;
            hg_style_request(&b,color);
            expected_theme=color<5?color:0;
            palette_access=0;
            upper_mask=0;
            upper_brightness=bottom_brightness=0x8010;
            for(unsigned stage=0;stage<7;stage++){
                line=192;
                if(stage==0)line=191;
                if(stage==1)line=241;
                if(stage>=2 && stage<=4)checks=7^(1u<<(stage-2));
                else checks=7;
                if(stage==5)b.pendingVersion=2;
                else b.pendingVersion=1;
                if(stage==6)b.generation=2;
                assert(!ui_bg_publish(&b,1,240));
                assert(!palette_access && !upper_mask && !lock);
                assert(b.pending==1 && b.front==UI_BG_NONE);
                assert(upper_brightness==0x8010 && bottom_brightness==0x8010);
            }
            b.generation=1;
            line=240;
            assert(ui_bg_publish(&b,1,240));
            assert(!lock && b.front==1 && b.pending==UI_BG_NONE);
            assert(upper_mask==(4u|9u));
            assert(upper_brightness==0 && bottom_brightness==0);
            assert(palette_access>0 && palette_access<=4);
        }
    }
    native_kind=0;
    b=initial(0);
    hg_style_request(&b,4);
    palette_access=0;
    assert(ui_bg_publish(&b,1,240));
    assert(!palette_access && upper_mask==4 && !lock);
    return 0;
}
