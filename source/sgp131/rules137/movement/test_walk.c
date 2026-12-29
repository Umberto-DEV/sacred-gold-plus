/* Exercise the same movement decisions against a synthetic, bounded word bus. */
#include <assert.h>
#include <stdio.h>
#include <string.h>

enum {
    SYSTEM = 0x021d110c, ROOT = 0x021d4158, MODE = 0x023cf800,
    FIELD = 0x02200000, PM = FIELD+0x1000, AVATAR = PM+0x1000,
    LOCATION = AVATAR+0x1000, PLAYER = LOCATION+0x1000, PARTNER=PLAYER+0x1000,
    LEFT = 32, RIGHT = 16, UP = 64, DOWN = 128, SHOULDER = 256
};
static unsigned memory[0x400000/4];
static unsigned *address(unsigned at) {
    assert(at>=0x02000000 && at<0x02400000 && !(at&3));
    return memory+(at-0x02000000)/4;
}
#define WORD(at) (*address(at))
#define MOVEMENT_HOST 1
static unsigned logical, visual, chain;
static void native(unsigned av,unsigned obj,unsigned cmd) {
    (void)av;
    (void)obj;
    assert(!chain);
    chain=3;
    logical=visual=cmd;
}
static void set_avatar(unsigned av,unsigned cmd) {
    assert(!chain && av==AVATAR);
    chain=1;
    logical=cmd;
}
static void set_object(unsigned obj,unsigned cmd) {
    assert(chain==1 && obj==PLAYER);
    chain=2;
    visual=cmd;
}
#define NATIVE native
#define SET_AVATAR set_avatar
#define SET_OBJECT set_object
#include "walk.c"

static void reset(unsigned mode) {
    memset(memory,0,sizeof memory);
    WORD(ROOT)=FIELD;
    WORD(FIELD)=PM;
    WORD(FIELD+32)=LOCATION;
    WORD(FIELD+64)=AVATAR;
    WORD(FIELD+108)=1;
    WORD(PM)=1;
    WORD(LOCATION)=89;
    WORD(AVATAR+48)=PLAYER;
    WORD(PLAYER+8)=255;
    WORD(PLAYER+112)=WORD(PLAYER+120)=0xa00000;
    WORD(MODE)=mode;
    WORD(MODE-4)=0x10203040;
    for (unsigned i=44;i<256;i+=4) WORD(MODE+i)=0x50607080;
}
static void keys(unsigned held) {
    WORD(SYSTEM+56)=held;
    WORD(SYSTEM+68)=held;
}
static void sample(unsigned held,unsigned dir,unsigned delta) {
    keys(held);
    if (dir) WORD(PLAYER+((dir&48)?112:120))+=(dir&(LEFT|UP))?-delta:delta;
    WORD(SYSTEM+48)^=1;
    unsigned stamp=WORD(SYSTEM+48);
    assert(choose()==stamp);
    assert(WORD(SYSTEM+48)==stamp && WORD(SYSTEM+56)==held && WORD(SYSTEM+68)==held);
    assert(WORD(MODE-4)==0x10203040);
    for(unsigned i=44;i<256;i+=4) assert(WORD(MODE+i)==0x50607080);
}
static void warm(unsigned held) {
    for(unsigned i=0;i<9;i++) sample(held,held&240,16384);
}
static unsigned submit(unsigned av,unsigned obj,unsigned cmd) {
    chain=0;
    unsigned queued=issue(av,obj,cmd);
    assert(logical==cmd && queued==visual && chain==(cmd==visual?3u:2u));
    return queued;
}
static unsigned step(void) {
    unsigned d=WORD(SYSTEM+56)&240;
    unsigned dir=d==UP?0:d==DOWN?1:d==LEFT?2:3;
    return submit(AVATAR,PLAYER,12+dir)-dir;
}
static void cases(void) {
    unsigned dirs[]={LEFT,RIGHT,UP,DOWN};
    for(unsigned i=0;i<4;i++) for(unsigned mode=0;mode<4;mode++) {
        unsigned d=dirs[i],held=d|SHOULDER;
        reset(mode);
        for(unsigned n=0;n<8;n++) {
            sample(held,d,16384);
            assert(step()==12);
        }
        sample(held,d,16384);
        assert(step()==((mode==1 || mode==2)?16:12));
        assert(WORD(MODE)==mode);
    }
    reset(0);
    warm(LEFT|SHOULDER);
    for(unsigned i=0;i<44;i+=4)assert(WORD(MODE+i)==0);
    reset(1);
    warm(LEFT);
    assert(step()==12);
    warm(LEFT|SHOULDER);
    assert(step()==16 && WORD(MODE+124)==0x50607080);
    assert(step()==12);  /* no reuse of an already accepted sample */
    sample(LEFT|SHOULDER,LEFT,32768);
    keys(LEFT);
    assert(step()==12);
    sample(LEFT,LEFT,8192);
    sample(LEFT|SHOULDER,LEFT,8192);
    assert(step()==12);
    warm(LEFT|SHOULDER);
    keys(RIGHT|SHOULDER);
    assert(step()==12);
    sample(RIGHT|SHOULDER,RIGHT,16384);
    assert(step()==12);
    warm(RIGHT|SHOULDER);
    WORD(MODE)=2;
    assert(step()==12);
    reset(2);
    warm(RIGHT);
    keys(RIGHT|SHOULDER);
    assert(step()==16);
    sample(RIGHT|SHOULDER,RIGHT,32768);
    keys(RIGHT);
    assert(step()==16);
    warm(RIGHT|2);
    assert(submit(AVATAR,PLAYER,91)==23);
    keys(RIGHT);
    assert(submit(AVATAR,PLAYER,15)==15);
    sample(RIGHT,RIGHT,8192);
    assert(submit(AVATAR,PLAYER,15)==15);
}
static void context(void) {
    unsigned changes[][2]={
        {ROOT,0},{ROOT,FIELD+1},{FIELD,0},{FIELD+16,1},{FIELD+32,0},
        {FIELD+64,0},{FIELD+108,0},{FIELD+112,1},{PM,0},{PM+4,1},{PM+8,1},{PM+12,1},
        {AVATAR,1},{AVATAR+4,1},{AVATAR+24,1},{AVATAR+24,2},{AVATAR+48,PLAYER+4},
        {LOCATION,90},{LOCATION,601},{PLAYER+8,1},{SYSTEM+92,1},{SYSTEM+100,1}
    };
    for(unsigned i=0;i<sizeof changes/sizeof *changes;i++) {
        reset(2);
        warm(LEFT);
        unsigned *cell=address(changes[i][0]),old=*cell;
        *cell=changes[i][1];
        assert(step()==12);
        sample(LEFT,LEFT,16384);
        *cell=old;
        warm(LEFT);
        assert(step()==12); /* doorway, menu or forced motion, still held */
        sample(0,0,0);
        warm(LEFT);
        assert(step()==16);
    }
    reset(2);
    warm(LEFT);
    WORD(SYSTEM+68)=0;
    assert(step()==12);
    reset(2);
    warm(LEFT);
    assert(submit(AVATAR,PLAYER+128,14)==14);
    assert(submit(AVATAR,PLAYER,14)==18);
    reset(2);
    warm(LEFT);
    WORD(ROOT)=STATE(FIELD_PTR)=STATE(OBJECT)=0;
    assert(submit(AVATAR,0,12)==12);
    reset(2);
    unsigned keys4[]={UP,DOWN,LEFT,RIGHT};
    for(unsigned d=0;d<4;d++) for(unsigned act=0;act<256;act++) {
        warm(keys4[d]);
        assert(submit(AVATAR,PLAYER,act)==(act==12+d?16+d:act==88+d?20+d:act));
    }
}
static void following(void) {
    for(unsigned base=12;base<=88;base+=76) {
        reset(2);
        unsigned action=base+2;
        WORD(FIELD+0xe4)=PARTNER;
        WORD(FIELD+0xf8)=1u<<16;
        WORD(PARTNER+8)=253;
        warm(LEFT);
        assert(submit(AVATAR,PLAYER,action)==(base==12?18:22));
        unsigned blocked[][2]={
            {FIELD+0xe4,0},{FIELD+0xe4,0xdeadbeef},{FIELD+0xf8,1u<<8},{PARTNER+8,255},
            {PARTNER+0x40,256},{PARTNER+0x40,512},{PARTNER+0x40,768},
            {FIELD+0xe8,56},{FIELD+0xe8,57},{FIELD+0xe8,58},{FIELD+0xe8,59}
        };
        for(unsigned k=0;k<sizeof blocked/sizeof *blocked;k++) {
            unsigned *p=address(blocked[k][0]),old=*p;
            warm(LEFT);
            *p=blocked[k][1];
            assert(submit(AVATAR,PLAYER,action)==action);
            *p=old;
            sample(LEFT,LEFT,8192);
            assert(submit(AVATAR,PLAYER,action)==action);
            sample(0,0,0);
        }
    }
}
static void interruptions(void) {
    unsigned rejected[]={0,LEFT|RIGHT,UP|RIGHT,UP|DOWN,LEFT|1,LEFT|512,LEFT|1024,RIGHT|8};
    for(unsigned k=0;k<sizeof rejected/sizeof *rejected;k++) {
        reset(2);
        warm(rejected[k]);
        assert(step()==12);
    }
    reset(2);
    warm(LEFT);
    sample(LEFT,LEFT,0);
    assert(step()==12);
    sample(LEFT,LEFT,8192);
    assert(step()==12);
    warm(LEFT);
    sample(LEFT,UP,8192);
    assert(step()==12);
    warm(LEFT);
    sample(LEFT,RIGHT,8192);
    assert(step()==12);
    warm(LEFT);
    sample(LEFT,LEFT,65536);
    assert(step()==12);
    warm(LEFT);
    WORD(MODE)=0;
    sample(LEFT,LEFT,8192);
    WORD(MODE)=2;
    sample(LEFT,LEFT,8192);
    assert(step()==12);
}
int main(void) {
    cases();
    context();
    following();
    interruptions();
    puts("movement host checks passed");
    return 0;
}
