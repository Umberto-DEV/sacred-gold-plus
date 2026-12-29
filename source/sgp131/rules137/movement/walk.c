/* The Options owner alone writes the session mode. The cartridge initializes
 * the complete scratch area to zero. No save, keypad or timer writes. */
typedef unsigned int u32;
#ifndef MOVEMENT_HOST
#define WORD(at) (*(volatile u32 *)(at))
#define NATIVE ((void (*)(u32,u32,u32))0x0205da1du)
#define SET_AVATAR ((void (*)(u32,u32))0x0205c79du)
#define SET_OBJECT ((void (*)(u32,u32))0x0206214du)
#endif
#define STATE(n) WORD(0x023cf800u + 4u*(n))
#define SYSTEM_WORD(n) WORD(0x021d110cu + (n))
enum { HOLD_R=1, FAST=2, PAD_R=256, DPAD=240, PAD_B=2 };
enum {
    PACE=0, ACTIVE, KEYS, AGE, READY, FIELD_PTR, MAP_ID,
    X_POS, Z_POS, OBJECT, BLOCKED
};
_Static_assert(0x023cf800u + 4*(BLOCKED+1)==0x023cf82cu, "pace scratch end");

static int pointer(u32 p) {
    return !(p&3) && p>=0x02000000 && p<0x023c7e00;
}

/* Return only the controlled player on foot, never a follower, an NPC,
 * a forced step, a transition, a field task or a child overlay. */
static __attribute__((noinline)) u32 player(u32 f) {
    if (!pointer(f) || WORD(f+108)!=1 || WORD(f+16) || WORD(f+112) ||
        SYSTEM_WORD(100) || SYSTEM_WORD(92)) return 0;
    u32 pm=WORD(f), av=WORD(f+64), loc=WORD(f+32);
    if (!pointer(pm) || !pointer(av) || !pointer(loc) || WORD(loc)>600 ||
        !WORD(pm) || WORD(pm+4) || WORD(pm+8) || WORD(pm+12) ||
        WORD(av+24) || (WORD(av)&1) || WORD(av+4)) return 0;
    u32 obj=WORD(av+48);
    return pointer(obj) && WORD(obj+8)==255 ? obj : 0;
}

static u32 gesture(u32 mode) {
    u32 held=SYSTEM_WORD(56);
    /* Use the physical shoulder even with L=A. Suppress stale D-pad data
     * when the logical keys are cleared, for example on closing the lid. */
    if ((SYSTEM_WORD(68)^held)&DPAD) return 0;
    return mode==FAST ? held&~PAD_R : held;
}

__attribute__((used,noinline)) u32 choose(void) {
    u32 mode=STATE(PACE);
    if (mode!=HOLD_R && mode!=FAST) {
        if (STATE(ACTIVE)) {
            STATE(ACTIVE)=STATE(READY)=STATE(AGE)=STATE(BLOCKED)=STATE(FIELD_PTR)=0;
        }
        return SYSTEM_WORD(48);
    }
    STATE(READY)=0;
    u32 f=WORD(0x021d4158u), obj=player(f), held=gesture(mode), d=held&DPAD;
    if (mode!=STATE(ACTIVE)) {
        STATE(ACTIVE)=mode;
        STATE(AGE)=0;
    }
    if (!obj) {
        STATE(BLOCKED)=1;
        goto restart;
    }
    u32 map=WORD(WORD(f+32)), x=WORD(obj+112), z=WORD(obj+120);
    u32 dx=x-STATE(X_POS), dz=z-STATE(Z_POS);
    if (STATE(FIELD_PTR) && (STATE(FIELD_PTR)!=f || STATE(MAP_ID)!=map || STATE(OBJECT)!=obj))
        STATE(BLOCKED)=1;
    STATE(FIELD_PTR)=f;
    STATE(MAP_ID)=map;
    STATE(OBJECT)=obj;
    STATE(X_POS)=x;
    STATE(Z_POS)=z;
    if (STATE(BLOCKED)) {
        if (!(SYSTEM_WORD(56)&DPAD)) STATE(BLOCKED)=0;
        goto restart;
    }
    if (!d || (d&(d-1)) || (held&~(PAD_R|PAD_B|DPAD)) || (mode==HOLD_R && !(held&PAD_R)))
        goto restart;
    if (STATE(KEYS)!=held) {
        STATE(KEYS)=held;
        STATE(AGE)=0;
    }
    /* Leave the first eight samples at native speed. Require real progress
     * along the held axis before accelerating a further authorized step. */
    if (STATE(AGE)<8) {
        STATE(AGE)++;
        return SYSTEM_WORD(48);
    }
    if (d==32 || d==64) { dx=-dx; dz=-dz; }
    u32 advance=(d&48)?dx:dz, cross=(d&48)?dz:dx;
    if (cross || (advance!=8192 && advance!=16384 && advance!=32768)) goto restart;
    STATE(READY)=1;
    return SYSTEM_WORD(48);
restart:
    STATE(AGE)=0;
    return SYSTEM_WORD(48);
}

#ifndef MOVEMENT_HOST
/* Replace ldr r0,[r4,#48] / cmp r0,#0. Preserve the conditional branch's
 * flags, r3, the stack alignment and the original frame counter. */
__attribute__((naked,used)) void gate(void) {
    __asm__ volatile ("push {r3,lr}\n bl choose\n cmp r0,#0\n pop {r3,pc}\n");
}
#endif

/* FollowMon_GetFasterMovement only accepts steps through 19. Leave the
 * first step after a ledge, a pending hop and recreation to the game. */
static int follower_ready(u32 f) {
    u32 flags=WORD(f+0xf8);
    if ((flags&0xff00) || WORD(f+0xe8)-56u<4u) return 0;
    if (!(flags&0xff0000)) return 1;
    u32 mon=WORD(f+0xe4);
    return pointer(mon) && WORD(mon+8)==253 && !(WORD(mon+0x40)&0x300);
}

static u32 physical_command(u32 avatar,u32 obj,u32 action) {
    if (!STATE(READY) || !obj || obj!=STATE(OBJECT)) return action;
    STATE(READY)=0;
    u32 mode=STATE(PACE), f=WORD(0x021d4158u);
    if (mode!=STATE(ACTIVE) || (mode!=HOLD_R && mode!=FAST) || gesture(mode)!=STATE(KEYS)) {
        STATE(AGE)=0;
        return action;
    }
    if (STATE(BLOCKED) || f!=STATE(FIELD_PTR) || player(f)!=obj || WORD(f+64)!=avatar ||
        WORD(WORD(f+32))!=STATE(MAP_ID)) {
        STATE(BLOCKED)=1;
        STATE(AGE)=0;
        return action;
    }
    /* Commands are ordered up, down, left, right. Reject a scripted or
     * stale direction even if the same physical D-pad key is still held. */
    u32 dir=action&3, base=action-dir;
    u32 key=(0x10208040u>>(dir*8))&255;
    if ((base!=12 && base!=88) || key!=(STATE(KEYS)&DPAD) || !follower_ready(f)) {
        STATE(AGE)=0;
        return action;
    }
    return (base==88 ? 20 : 16)+dir;
}

/* Preserve the native avatar movement used by encounter rate, sound and
 * NPC attention. Only the map object and the follower queue use the faster
 * animation. The caller still owns collision, counters and the queue. */
__attribute__((used,noinline)) u32 issue(u32 avatar,u32 obj,u32 action) {
    u32 physical=physical_command(avatar,obj,action);
    if (physical==action) {
        NATIVE(avatar,obj,action);
    } else {
        SET_AVATAR(avatar,action);
        SET_OBJECT(obj,physical);
    }
    return physical;
}
