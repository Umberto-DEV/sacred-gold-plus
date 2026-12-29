/* Field actions. A successful hm_actor transfers ownership
 * to its caller, including Fly. No actor is ever inserted in a party. */
#include "field_actions.h"
enum { CUT, FLY, SURF, STRENGTH, WHIRLPOOL, SMASH, WATERFALL, CLIMB, COUNT };
enum { CUSTOM_HM = 32, FIELD2 = 11 };
#define WORD(p,n) (*(u32 *)((u8 *)(p)+(n)))
#define PTR(p,n) (*(void **)((u8 *)(p)+(n)))
#define FN(a,r,...) ((r (*)(__VA_ARGS__))((a) | 1u))
#ifndef HM_HOST
#define RULES FN(0x023CA600,u32,void)
#define SAVE(f) PTR(f,12)
#define BADGE(s,n) FN(0x02028F98,int,void *,u32)(FN(0x02028E9C,void *,void *)(s),n)
#define GET_BAG FN(0x0207879C,const CapBag *,void *)
#include "disk.h"
#define ALLOC FN(0x0201AA8C,void *,u32,u32)
#define FREE FN(0x0201AB0C,void,void *)
#define CREATE FN(0x0206DE38,void,void *,u32,u32,u32,u32,u32,u32,u32)
#include "native.h"
#endif

struct Meta { u8 badge, species; };
#define HM_LIST(X) X(1,123) X(4,18) X(3,131) X(2,68) X(6,230) X(0,214) X(7,130) X(15,217)
#ifdef HM_HOST
#define HM_ROW(b,s) {b,s},
static const struct Meta hms[] = {HM_LIST(HM_ROW)};
#else
#define HM_ROW(b,s) ".byte " #b "," #s "\n"
extern const struct Meta hms[COUNT];
__asm__(".pushsection .text,\"ax\",%progbits\n.balign 4\n.local hms\n"
        "hms:\n" HM_LIST(HM_ROW) ".popsection\n");
#endif

/* Fly needs headroom for 31 main tasks plus one free slot.
 * The two VBlank transfers and deferred VWait cleanup also need room.
 * Known simultaneous allocations exceed 11520 bytes before sprites' data. */
int hm_banner_ready(void) {
    for(u32 i=0;i<3;i++) {
        const volatile u16 *q=QUEUES[i];
        u32 needed=i==0 ? 32 : i==1 ? 2 : 1;
        if(!q || q[0]<q[1]+needed)
            return 0;
    }
    return FREE_BYTES(4)>=0x6000;
}

static int unlocked(Field *field, u32 hm) {
    if(hm==WATERFALL && DIR(field->avatar)>1)
        return 0;
    void *save = SAVE(field);
    return save && BADGE(save,hms[hm].badge) && DISK(save,420+hm);
}

void hm_release(void *mon) {
    if (mon)
        FREE(mon);
}

void *hm_actor(void *field, u32 hm) {
    if (!field || hm>=COUNT || !(RULES() & CUSTOM_HM) || !unlocked(field,hm) ||
        FREE_BYTES(0)<512 || FREE_BYTES(11)<512)
        return 0;
    void *mon = ALLOC(FIELD2,236);
    if (mon)
        CREATE(mon,hms[hm].species,1,0,1,0x12345678,1,0);
    return mon;
}

/* Each native starter copies Anim. Enter the state AFTER WaitCutIn because
 * the script callback already drained and destroyed the only banner. The
 * movement task retains the actor until FieldSystem_RunTaskFrame frees its
 * ownedData, after the last callback and after every child has returned. */
static void handover(Ctx *ctx,u32 h,u32 dir,Anim *anim) {
    Field *f=ctx->field;
    if(h==SURF)
        BIND->surf(f,dir,anim);
    else if(h==CLIMB)
        BIND->climb(f,dir,anim);
    else if(h==WHIRLPOOL)
        BIND->whirlpool(f,dir,anim);
    else
        BIND->call(ctx->manager,BIND->water_task,BIND->water(f,dir,anim));
    Task *t=f->task;
    t->owned=anim->mon;
    if(h==SURF) {
        t->run(t); /* START_BGM only. */
        WORD(t->work,0)=6;
    } else {
        *(u16 *)t->work=2; /* Leave the adjacent RockClimb climbState intact. */
    }
    if(h==CLIMB || h==SURF)
        BIND->recall(f);
    if(h==WATERFALL)
        BIND->play(1612);
}
#define HANDOVER handover

static u32 hm_check(Check *d,u32 h) {
    u32 result=CHECK(h,d);
    if(!result && (RULES() & CUSTOM_HM) && !unlocked(d->field,h))
        return 1; /* Not here. Preserve all more specific native refusals. */
    return result;
}

#define CHECKER(name,h) u32 check_##name(Check *d) { return hm_check(d,h); }
CHECKER(cut,CUT)
CHECKER(fly,FLY)
CHECKER(surf,SURF)
CHECKER(strength,STRENGTH)
CHECKER(smash,SMASH)
CHECKER(climb,CLIMB)
CHECKER(waterfall,WATERFALL)
CHECKER(whirlpool,WHIRLPOOL)

/* A uses the local Strength interaction even on Ice Path B2F. That map
 * restriction belongs to the party menu, not to boulder interaction. */
static int valid(Ctx *ctx, Request *r) {
    Field *f=ctx->field;
    u32 h=r->route->hm;
    void *a=f->avatar;
    if(r->rejected || f->map_system!=r->map_system || a!=r->avatar ||
       f->save!=r->save || f->task!=ctx->manager || !f->location ||
       *f->location!=r->map || !(RULES()&CUSTOM_HM) || AVATAR_STATE(a)!=r->state ||
       X(a)!=r->x || Z(a)!=r->z || DIR(a)!=r->dir || !unlocked(f,h))
        return 0;
    Check d;
    INIT(f,&d);
    if(d.object!=r->object)
        return 0;
    if((h==CUT || h==SMASH || h==STRENGTH) &&
       (!d.object || r->target_id!=WORD(d.object,8) || r->target_id!=*VAR(f,0x800d)))
        return 0;
    if(h==STRENGTH) {
        if(STRENGTH_ACTION(f,2))
            return 0;
        if(r->route->start==0x51c && d.map==238)
            return (d.flags&8) && f->load_type!=2 && f->load_type!=3;
    }
    return CHECK(h,&d)==0;
}

static int poll(Ctx *ctx);

/* Script arguments are synchronously consumed. Each handler installs its
 * own text/menu wait callback. Never retain a pointer into this stack. */
static void show(Ctx *ctx,Request *r,int confirm) {
    u8 index=confirm?0:r->route->result;
    Msg *old=ctx->msg;
    Msg question;
    if(confirm) {
        u32 h=r->route->hm,move=MOVE(h);
        u8 species_arg[6]={0,hms[h].species,0,0,0,0};
        u8 move_arg[3]={1,(u8)move,(u8)(move>>8)};
        ctx->pc=species_arg;
        ctx->table[0xca](ctx);
        ctx->pc=move_arg;
        ctx->table[0xc5](ctx);
        question.type=0;
        question.heap=old->heap;
        question.archive=question.file=0;
        question.data=PROMPT;
        ctx->msg=&question;
    }
    ctx->pc=&index;
    SHOW(ctx);
    ctx->msg=old;
    ctx->pc=ctx->base+r->route->stop;
    r->wait=ctx->native;
    ctx->native=poll;
}

enum { ASK, HIDDEN, CHOSEN, ACCEPT, NAME, PLAY };

static int advance(Ctx *ctx,Request *r) {
    Field *f=ctx->field;
    u32 h=r->route->hm;
    if(!valid(ctx,r))
        r->rejected=1; /* Drain an already-started animation, never resurrect. */
    if(r->phase!=PLAY && !r->wait(ctx))
        return 0;
    /* Preserve the native touchscreen flow, including its independent
     * callbacks. Once hidden, drain through Show even on a revoked request. */
    while(r->phase<ACCEPT && (r->phase!=ASK || !r->rejected)) {
        u32 phase=r->phase++;
        ctx->pc=ctx->base+0x80b; /* 800C operand of the checked 2EC. */
        int pending=ctx->table[phase==ASK?0x2ea:phase==HIDDEN?0x2ec:0x2eb](ctx);
        ctx->pc=ctx->base+r->route->stop;
        if(pending) {
            r->wait=ctx->native;
            ctx->native=poll;
            return 0;
        }
    }
    if(r->phase==ACCEPT && !*VAR(f,0x800c) && valid(ctx,r)) {
        r->mon=hm_actor(f,h);
        if(r->mon && valid(ctx,r)) {
            show(ctx,r,0);
            r->phase=NAME;
            return 0;
        }
    }
    if(r->phase!=PLAY)
        ctx->table[0x35](ctx);
    if(r->phase==NAME && valid(ctx,r) && hm_banner_ready()) {
        r->banner=START(f,0,r->mon,GENDER(f->avatar));
        if(r->banner) {
            r->phase=PLAY;
            return 0;
        }
    }
    if(r->phase==PLAY) {
        if(!FINISHED(r->banner))
            return 0;
        DESTROY(r->banner);
        if(valid(ctx,r) && FREE_BYTES(4)>=256 && FREE_BYTES(32)>=256) {
            if(h==STRENGTH)
                STRENGTH_ACTION(f,1);
            else if(h==SMASH)
                *VAR(f,0x8007)=0;
            else if(h!=CUT) {
                const u8 *resume=ctx->base+r->route->resume;
                if(*resume==0x62) {
                    ctx->pc=resume-6; /* Release FF. The script relocks on return. */
                    ctx->table[0x63](ctx);
                }
                Anim anim={1,GENDER(f->avatar),r->mon,0};
                HANDOVER(ctx,h,r->dir,&anim);
                r->mon=0; /* Now owned by the native movement task. */
            }
            ctx->pc=ctx->base+r->route->resume;
        }
    }
    return 1;
}

static int poll(Ctx *ctx) {
    Request *r=(Request *)ctx->data[3];
    if(!r)
        return 1;
    if(r->busy)
        return 0;
    r->busy=1;
    if(!advance(ctx,r)) {
        r->busy=0;
        return 0;
    }
    ctx->data[3]=0;
    ctx->native=0;
    hm_release(r->mon);
    FREE(r);
    return 1;
}

static int begin(Ctx *ctx,const Route *route) {
    Field *f=ctx->field;
    void *a=f->avatar;
    ctx->pc=ctx->base+route->stop;
    if(!hm_banner_ready() || FREE_BYTES(11)<1024 || !a || !f->location || !f->map_system || ctx->data[3])
        return 0;
    Request *r=ALLOC(FIELD2,sizeof(Request));
    if(!r)
        return 0;
    Check d;
    INIT(f,&d);
    r->route=route;
    r->object=d.object;
    r->target_id=*VAR(f,0x800d);
    r->map=d.map;
    r->avatar=a;
    r->map_system=f->map_system;
    r->save=f->save;
    r->state=AVATAR_STATE(a);
    r->dir=DIR(a);
    r->x=X(a);
    r->z=Z(a);
    r->mon=0;
    r->busy=0;
    r->phase=ASK;
    r->rejected=0;
    if(!valid(ctx,r)) {
        FREE(r);
        return 0;
    }
    ctx->data[3]=(__UINTPTR_TYPE__)r;
    show(ctx,r,1);
    return 1;
}
/* Only the two callers in ov1 use the new boolean. Both cmp immediates
 * change too. No party index or special slot is manufactured. */
int gate(void *party,u32 move_id,Field *f,u32 dir) {
    u32 h=move_id==57?SURF:WATERFALL;
    if(h==WATERFALL && (dir!=1 || AVATAR_STATE(f->avatar)!=2))
        return 0;
    if(!(RULES()&CUSTOM_HM))
        return SEARCH(party,move_id)!=255;
    return (h==SURF || TILES(f)) && unlocked(f,h);
}

static int dispatch(Ctx *ctx,Command original_cmd) {
    const u8 *base=ctx->base;
    __UINTPTR_TYPE__ off=(__UINTPTR_TYPE__)ctx->pc-(__UINTPTR_TYPE__)base-2;
    if(base && off>=0x4e && off<0xa80 && ctx->msg && ctx->msg->file==211 &&
       base[0]==0x4a && base[4]==0x79 && base[8]==0xea) {
        for(u32 i=0;i<14;i++) {
            const Route *route=HOOKS+i;
            if(route->start==off && (RULES()&CUSTOM_HM))
                return begin(ctx,route);
        }
    }
    return original_cmd(ctx);
}

#ifndef HM_HOST
int hm_lookup(Ctx *ctx) { return dispatch(ctx,(Command)0x0204d3cd); }
int hm_name(Ctx *ctx) { return dispatch(ctx,(Command)0x020486f1); }
int hm_strength(Ctx *ctx) { return dispatch(ctx,(Command)0x0204e8cd); }
int hm_message(Ctx *ctx) { return dispatch(ctx,SHOW); }

__attribute__((naked)) void hm_river(void) {
    __asm__ volatile ("push {r3,lr}\n"
                      "movs r2,r5\n"
                      "movs r3,#0\n"
                      "bl gate\n"
                      "pop {r3,pc}\n");
}
__attribute__((naked)) void hm_descent(void) {
    __asm__ volatile ("push {r3,lr}\n"
                      "movs r2,r4\n"
                      "movs r3,r7\n"
                      "bl gate\n"
                      "pop {r3,pc}\n");
}
#endif
