#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    struct { unsigned reserved[9]; } prefix;
    struct { unsigned serial, held, pressed, repeated; } sample;
    unsigned model_epoch;
} SceneCommon;

enum { SC_SYS=0, Q=0x100, TASK=Q+0xb4 };
static unsigned words[0x800/4];
static unsigned irq_off, fail_create, bad_data, drop_calls, create_calls, key_input, host_shared;
static void (*callback)(unsigned, SceneCommon *);
static SceneCommon *callback_data;
#define SW(p) words[(p)/4]
#define B_REG16(p) (SW(p)&0xffffu)
#define VB_Q SW(0x1c)
#define VB_KEY key_input
#define VB_SHARED host_shared
#define VB_ARENA(p,n) (!((p)&3u) && (p)>=Q && (p)<=sizeof(words)-(n))

static unsigned B_DISABLE(void) { unsigned i=irq_off;irq_off=1;return i; }
static void B_RESTORE(unsigned i) { assert(irq_off);irq_off=i; }
static unsigned create(void (*fn)(unsigned,SceneCommon *),SceneCommon *data,unsigned priority) {
    assert(irq_off && !priority);++create_calls;
    if(fail_create)return 0;
    callback=fn;callback_data=data;
    SW(TASK)=Q;SW(TASK+16)=bad_data?0:(unsigned)data;SW(TASK+20)=(unsigned)fn;
    return TASK;
}
static void destroy(unsigned task) {
    assert(irq_off && task==TASK && callback);++drop_calls;
    SW(TASK+16)=SW(TASK+20)=0;callback=0;
}
#define VB_CREATE create
#define VB_DESTROY destroy
/* INNESTO */
/* CRC */

static void reset(void) {
    memset(words,0,sizeof(words));
    irq_off=fail_create=bad_data=drop_calls=create_calls=host_shared=0;
    callback=0;VB_Q=Q;SW(Q)=32;SW(Q+0x20)=Q+0x34;SW(Q+0x24)=TASK;
    SW(0x58)=8;SW(0x54)=4;
}

static void observe(unsigned held) {
    assert(callback && !irq_off);
    key_input=0x2fffu^held;
    callback(TASK,callback_data);
}

static unsigned sample(SceneCommon *c, unsigned serial, unsigned held, unsigned pressed,
                       unsigned ready, unsigned mode, unsigned live, unsigned rep) {
    key_input=0x2fffu^live;
    c->sample.serial=serial;c->sample.held=held;c->sample.pressed=pressed;c->sample.repeated=rep;
    unsigned mapped=pressed,repeated=rep;
    assert(vb_take(c,ready,mode,&mapped,&repeated));
    return (repeated<<16)|mapped|c->sample.pressed;
}

static unsigned bit_crc(unsigned crc,const unsigned char *p,unsigned n) {
    while(n--) {
        crc^=*p++;
        for(unsigned b=0;b<8;++b)crc=(crc>>1)^((0u-(crc&1u))&0xedb88320u);
    }
    return crc;
}

static void hold_tests(void) {
    SceneCommon c;
    for(unsigned key=64;key<=128;key*=2) {
        for(unsigned mode=0;mode<4;++mode) {
            for(unsigned released_between=0;released_between<2;++released_between) {
                unsigned start=1+released_between;
                reset();c=(SceneCommon){0};
                assert(sample(&c,1,key,key,3,mode,key,key)==((key<<16)|key));
                vb_epoch(&c); /* the first valid move changed the view epoch */
                if(released_between) {
                    observe(0);
                    assert(sample(&c,2,key,0,3,mode,key,key)==key);
                    vb_epoch(&c);
                }
                for(unsigned dt=1;dt<=18;++dt) {
                    unsigned native=dt==8 || dt==12 || dt==16;
                    unsigned local=dt>=6 && !(dt&1);
                    observe(key);
                    assert(sample(&c,start+dt,key,0,3,mode,key,native?key:0)
                           ==(local?(key<<16):0));
                    if(local)vb_epoch(&c);
                }
                assert(vb_drop(&c));
            }
        }
        /* A visible neutral preserves a second real edge. No hold event is
           dispatched early, and button remapping never creates a second tap. */
        reset();c=(SceneCommon){0};
        assert(sample(&c,1,key,key,3,0,key,key)==((key<<16)|key));
        assert(!sample(&c,2,0,0,3,0,0,0));
        assert(sample(&c,3,key,key,3,0,key,key)==((key<<16)|key));
        vb_epoch(&c);
        assert(!sample(&c,4,key,0,3,0,key,0));
        assert(!sample(&c,5,key,0,0,0,key,0)); /* modal / lost readiness */
        assert(!sample(&c,6,key,0,3,0,key,0));
        assert(!sample(&c,7,key,0,3,0,key,0));
        assert(vb_drop(&c));

        /* A different ordinal or late difference in the physical register
           invalidates the local delay. Its fallback forwards a native repeat. */
        reset();c=(SceneCommon){0};
        sample(&c,1,key,key,3,0,key,key);
        assert(!sample(&c,3,key,0,3,0,key,0)); /* gap */
        assert(sample(&c,4,key,0,3,0,key,key)==key<<16);
        assert(!sample(&c,5,key,0,3,0,0,0)); /* read raced a release */
        assert(vb_drop(&c));

        reset();c=(SceneCommon){0};fail_create=1;
        sample(&c,1,key,key,3,0,key,key);
        assert(!sample(&c,7,key,0,3,0,key,0));
        assert(sample(&c,9,key,0,3,0,key,key)==key<<16);
        assert(vb_drop(&c) && create_calls==1);
    }

    /* The original recovered lag stays 8/4 outside the two scroll lists,
       and remains 8/4 for horizontal motion even inside these lists. */
    const unsigned original[][2]={{64,1},{128,1},{16,3},{32,3},{256,3},{512,3}};
    for(unsigned i=0;i<sizeof(original)/sizeof(*original);++i) {
        unsigned key=original[i][0], ready=original[i][1];
        reset();c=(SceneCommon){0};
        sample(&c,1,key,key,ready,0,key,key);
        observe(0);
        sample(&c,2,key,0,ready,0,key,0);
        for(unsigned dt=1;dt<=16;++dt) {
            unsigned repeat=dt>=8 && !(dt&3);
            unsigned out=sample(&c,2+dt,key,0,ready,0,key,0);
            assert(out==(key<256 && repeat?key<<16:0));
            if(key>=256)assert(c.sample.repeated==(repeat?key:0));
            assert(c.prefix.reserved[VB_REPEAT]==(dt<8?8-dt:4-((dt-8)&3)));
        }
        assert(vb_drop(&c));
    }

    /* Chord, fold and changed mapping do not use a pending local hold. */
    reset();c=(SceneCommon){0};
    sample(&c,1,128,128,3,0,128,128);
    sample(&c,2,128|1,1,3,0,128|1,1);
    assert(!sample(&c,3,128,0,3,0,128,0));
    sample(&c,4,0,0,3,0,0,0);
    sample(&c,5,128,128,3,0,128,128);
    host_shared=0x8000;observe(0);host_shared=0;
    assert(!sample(&c,6,128,0,3,0,128,0));
    sample(&c,7,128,128,3,0,128,128);
    assert(!sample(&c,8,128,0,3,3,128,0));
    assert(vb_drop(&c));
}

/* Test the actual VBlank motion with the DS registers and tilemap in RAM. */
typedef unsigned short BHalf;
typedef struct { unsigned char x,y,width,height; } UiNativeWindow16;
typedef struct { UiNativeWindow16 lowerWindows[2]; unsigned front; } UiBg;
static unsigned regs[8];
static BHalf maps[2][1024];
#define B_REG32(addr) regs[((addr)-0x04000000u)/4]

/* SCORRIMENTO */

static void slide_tests(void) {
    const unsigned remaining[]={8,3,1,0,0};
    for(unsigned front=0;front<2;++front)
        for(unsigned direction=0;direction<4;++direction)
            for(unsigned letters=0;letters<=7;letters+=7) {
                UiBg bg={.front=front};
                UiNativeWindow16 *m=bg.lowerWindows;
                m->x=11;m->height=direction;m->width=8;m[1].y=letters;
                memset(maps,0,sizeof(maps));memset(regs,0,sizeof(regs));
                for(unsigned step=0;step<9;++step) {
                    unsigned d=step<4?remaining[step]:0;
                    hg_slide(&bg);
                    int dist=direction&1?-(int)d:(int)d;
                    unsigned offset=direction&2?(unsigned)dist<<16:(unsigned short)dist;
                    assert(regs[5+front]==offset && regs[7]==offset);
                    assert(regs[4]==offset+((unsigned)(16-24*3)<<16));
                    assert(m->width==(step<4?remaining[step+1]:0));
                    if(!m->width)assert(!m->height);
                    assert(!memcmp(maps[front^1u],(BHalf[1024]){0},sizeof maps[0]));
                    assert(m[1].width==(letters*(step+1)>50?50:letters*(step+1)));
                }
                if(letters)
                    assert(maps[front][18*32+3]==0xd000+17*30+3 &&
                           maps[front][21*32+27]==0xd000+20*30+27);
            }
}

int main(void) {
    hold_tests();
    slide_tests();
    SceneCommon c={0};
    reset();
    assert(sample(&c,1,2,2,1,0,2,0)==2 && create_calls==1);
    vb_epoch(&c); /* article -> list; arm belongs to its new epoch */
    observe(0);
    assert(sample(&c,2,2,0,1,0,2,0)==2);
    vb_epoch(&c); /* list -> root */
    observe(0);
    assert(sample(&c,3,2,0,1,0,2,0)==2);
    observe(2);
    assert(!sample(&c,4,2,0,1,0,2,0));
    observe(0);
    assert(!sample(&c,5,2,0,1,0,0,0)); /* release after native sample */
    assert(!sample(&c,6,2,0,1,0,2,0));
    observe(0);c.model_epoch++;
    assert(!sample(&c,7,2,0,1,0,2,0));
    observe(0);vb_epoch(&c);
    assert(!sample(&c,8,2,0,1,0,2,0)); /* old-epoch release discarded */
    observe(0);
    assert(!sample(&c,9,2,0,1,3,2,0));
    observe(0);
    assert(!sample(&c,11,2,0,1,3,2,0));
    observe(0);
    assert(!sample(&c,12,2,0,0,3,2,0)); /* modal */
    observe(0);
    assert(!sample(&c,13,2,0,1,3,2,0));
    observe(1);
    assert(!sample(&c,14,3,0,1,3,3,0)); /* chord */
    assert(vb_drop(&c) && vb_drop(&c) && drop_calls==1 && !callback);

    reset();c=(SceneCommon){0};
    assert(sample(&c,1,0x200,0x200,1,3,0x200,0)==0x200);
    observe(0);
    assert(sample(&c,2,0x200,0,1,3,0x200,0x200)==0x200);
    /* L owns a raw repeat, not a mapped one. */
    for(unsigned i=3;i<10;i++) {
        assert(!sample(&c,i,0x200,0,1,3,0x200,0x200));
        assert(!c.sample.repeated);
    }
    assert(!sample(&c,10,0x200,0,1,3,0x200,0));
    assert(c.sample.repeated==0x200);
    host_shared=0x8000;observe(0);host_shared=0;
    assert(!sample(&c,11,0x200,0,1,3,0x200,0));
    assert(vb_drop(&c));

    reset();c=(SceneCommon){0};
    assert(sample(&c,1,0x800,0x800,1,2,0x800,0)==0x800);
    key_input=0x3ff;host_shared=0x2c00;callback(TASK,callback_data);
    host_shared=0;
    assert(sample(&c,2,0x800,0,1,2,0x800,0)==0x400); /* native Y/X mapping */
    assert(vb_drop(&c));

    const unsigned single[]={1,16,32,64,128,256};
    for(unsigned i=0;i<sizeof(single)/sizeof(*single);++i) {
        reset();c=(SceneCommon){0};
        unsigned key=single[i];
        assert(sample(&c,1,key,key,1,0,key,0)==key);
        observe(0);
        assert(sample(&c,2,key,0,1,0,key,0)==key);
        assert(vb_drop(&c));
    }

    reset();c=(SceneCommon){0};fail_create=1;
    assert(sample(&c,1,16,16,1,0,16,0)==16);
    assert(!sample(&c,2,16,0,1,0,16,0));
    assert(create_calls==1 && vb_drop(&c) && !drop_calls);
    reset();c=(SceneCommon){0};bad_data=1;
    unsigned mapped=0,repeated=0;
    assert(!vb_take(&c,1,0,&mapped,&repeated));
    assert(!vb_drop(&c) && !drop_calls && !irq_off);
    SW(TASK+16)=(unsigned)&c;
    assert(vb_drop(&c) && drop_calls==1);

    reset();c=(SceneCommon){0};
    SW(Q+0x24)=TASK+4;
    assert(sample(&c,1,16,16,1,0,16,0)==16 && !create_calls && vb_drop(&c));
    reset();c=(SceneCommon){0};
    assert(sample(&c,1,2,2,1,0,2,0)==2);
    observe(0);key_input=0x2fffu^2u;c.sample.serial=2;c.sample.pressed=0;
    SW(TASK+16)=0;mapped=repeated=0;
    assert(!vb_take(&c,1,0,&mapped,&repeated) && !mapped);
    assert(!vb_drop(&c) && !drop_calls);
    SW(TASK+16)=(unsigned)&c;
    assert(vb_drop(&c) && drop_calls==1);

    unsigned char bytes[96];
    unsigned seed=0x97eab34u;
    for(unsigned i=0;i<4096;++i) {
        for(unsigned j=0;j<sizeof(bytes);++j){seed=seed*1664525u+1013904223u;bytes[j]=seed>>24;}
        unsigned split=i%sizeof(bytes);
        assert(rcrc(rcrc(seed,bytes,split),bytes+split,sizeof(bytes)-split)==bit_crc(seed,bytes,sizeof(bytes)));
    }
    puts("IRQ lifecycle, guarded 6/2 cadence, VBlank sliding and 4096 CRC splits OK");
}
