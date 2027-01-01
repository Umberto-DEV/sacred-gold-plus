/* New Game callback. No change to Continue, D1 layout or save hooks. */
#include "../rules_profile.h"
#include "rule_menu.h"
#include "rule_abi.h"
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
#define ENTRY __attribute__((used,noinline))

typedef struct {
    u32 save, raw;
    RulesPanel panel;
    u8 present, valid, initial, list_entry, section, gate;
} Session;
_Static_assert(sizeof(Session)==20, "reserved scratch");
enum { ROOT=2, LIST, SHEET };

/* The native array 4 offset is relative to SaveData + 16. Never dereference
 * an unknown layout. The reader has no dependency on the New Game session. */
static inline __attribute__((always_inline)) int located(u32 save) {
    return !(save&3) && save-0x02000000u<=0x003dcfa0u && WORD(save+0x2305c)==0xde4;
}
ENTRY u32 game_rules_read(void) {
    u32 owner=SAVE;
    return located(owner) ? rules_effective(WORD(owner+0x10ac)) : 0;
}

ENTRY u32 rules_panel_step(RulesPanel *p, u32 k) {
    u32 row=p->row, before=p->draft;
    if (k==B) { p->draft=p->entry; return RULE_CANCEL; }
    if (k==A) return RULE_ACCEPT;
    if (k==LEFT || k==RIGHT)
        p->draft=rules_change(before,row,k==LEFT?-1:1,p->starter_open);
    if (row<5 && rules_custom(before)) {
        if (k==DOWN && row<4) ++p->row;
        if (k==UP && row) --p->row;
    }
    return row!=p->row || before!=p->draft;
}

/* LE offsets to runs of glyphs 0x0101..0x01FD in HGSS encoding, zero ends.
 * Caller owns the 16-bit buffer. Count includes the native terminator. */
ENTRY u32 rules_text(u32 id, u16 *out, u32 capacity) {
    if (id>=50 || !out) return 0;
    u32 i=((const u16 *)TEXT)[id];
    for (u32 n=0;n<capacity && i<0x480;n++) {
        unsigned ch=TEXT[i++];
        if (!ch) { out[n]=65535; return n+1; }
        out[n]=ch+256;
    }
    return 0;
}

typedef struct { u16 max, size; u32 magic; u16 text[]; } String;
typedef struct { void *window; String *s; } Canvas;
/* x=0 centers, 1 aligns the value column. Bit 8 dims inactive labels. */
static void label(Canvas *c, u32 id, u32 x, u32 y) {
    String *s=c->s;
    u32 n=rules_text(id&255,s->text,s->max);
    if (!n) return;
    s->size=n-1;
    if (x<2) {
        u32 width=WIDTH(s);
        x=x ? 212-width : (224-width)/2;
    }
    PRINT(c->window,s,x,y,id&256?0x20f0f:0x1020f);
}

static void pair(Canvas *c,u32 row,u32 value,u32 y) {
    label(c,3+row,20,y);
    label(c,value|(row&256),1,y);
}

static u32 preset(u32 v) {
    return (v&RULES_CHALLENGE) ? 45 : (v&RULES_CUSTOM) ? 10 : 9;
}

ENTRY void rules_panel_draw(const RulesPanel *p, void *window, void *string) {
    Canvas c={window,string};
    u32 v=p->draft,r=p->row;
    CLEAR(window);
    if (r==5) {
        u32 custom=v&RULES_MACHINES;
        for (u32 i=0;i<(custom?6:4);i++) label(&c,(custom?34:30)+i,0,2+16*i);
        pair(&c,5,custom?10:11,109);
        label(&c,2,6,109);
    } else {
        u32 challenge=v&RULES_CHALLENGE;
        pair(&c,0,preset(v),34);
        u32 off=rules_custom(v)?0:256;
        if (challenge) {
            v=31;
            label(&c,48,0,2);
            label(&c,49,0,18);
        } else if (!p->starter_open && r==1) {
            label(&c,25,0,2);
            label(&c,26,0,18);
        } else label(&c,20+r,0,2);
        if (!challenge && off) v=0;
        pair(&c,1+off,12+(v&(p->starter_open?3:2)),55);
        pair(&c,(challenge ? 46-3 : 2)+off,v&4?16:12,76);
        pair(&c,3+off,v&8?18:17,97);
        pair(&c,(challenge ? 47-3 : 4)+off,v&16?19:12,118);
        label(&c,2,6,34+r*21);
    }
    label(&c,27,0,143);
}

static void hint(u32 msg) {
    Canvas c={WIN,STRING};
    label(&c,msg,20,66);
    PRESENT();
}

static void list(Session *s) {
    Canvas c={WIN,STRING};
    u32 v=s->panel.draft;
    CLEAR(WIN);
    label(&c,1,0,6);
    pair(&c,0,preset(v),40);
    pair(&c,5,v&RULES_MACHINES?10:11,68);
    label(&c,29,20,96);
    label(&c,2,6,40+28*s->section);
    label(&c,s->section==2?27:28,0,143);
}

/* No calls between the final identity checks, the optional aligned write
 * and the native controller's synchronous D1 writes. New Game is shown only
 * with D1 status ABSENT. Unknown data at entry does not disable native A. */
static int commit(Session *s) {
    u32 v=s->panel.draft, owner=s->save;
    if (owner!=SAVE) return 0;
    if (s->valid && rules_ev_off(v) && !rules_ev_off(s->initial) && GUARD_EV(owner)) return 0;
    if (D1_GUARD!=0x5a || D1_LOAD!=1 || SAVE!=owner || KEYS!=A) return 0;
    if (located(owner)!=s->present || (s->present && WORD(owner+0x10ac)!=s->raw)) return 0;
    if (s->valid && v!=s->initial) WORD(owner+0x10ac)=rules_encode(v);
    return 1;
}

ENTRY int game_rules_main(void *manager, u32 *state) {
    Session *s=EDITOR;
    RulesPanel *p=&s->panel;
    u32 k=KEYS;
    if (ACTIVE!=5 || *state==1) return NATIVE(manager,state);
    if (!*state) {
        u32 owner=SAVE, value=0;
        s->save=owner;
        s->present=located(owner);
        s->valid=s->present && rules_decode(s->raw=WORD(owner+0x10ac),&value);
        p->draft=s->initial=value;
        p->starter_open=1;
        s->gate=1;
        *state=ROOT;
        hint(s->valid?0:44);
    }
    if (s->gate) {s->gate=!!(HELD&0xf03);return 0;}
    if (!k || (k&(k-1))) return 0;
    if (*state==ROOT) {
        if (k==A || k==B) {
            if (k==A && !commit(s)) { REDRAW(); hint(43); return 0; }
            for (u32 i=0;i<sizeof(*s);i++) ((volatile u8 *)s)[i]=0;
            return NATIVE(manager,state);
        }
        if (k&240) {
            NATIVE(manager,state);
            hint(s->valid?0:44);
            return 0;
        }
        if (k!=X || !s->valid) return 0;
        s->list_entry=p->draft;
        s->section=0;
        *state=LIST;
    } else if (*state==LIST) {
        if (k==B || (k==A && s->section==2)) {
            if (k==B) p->draft=s->list_entry;
            *state=ROOT;
            REDRAW(); hint(0);
        } else if (k==A) {
            p->entry=p->draft;
            p->row=5*s->section;
            *state=SHEET;
        } else if (k==UP && s->section) --s->section;
        else if (k==DOWN && s->section<2) ++s->section;
        else return 0;
    } else {
        u32 result=rules_panel_step(p,k);
        if (!result) return 0;
        if (result>=RULE_ACCEPT) *state=LIST;
    }
    SOUND();
    s->gate=!!(k&(A|B|X));
    if (*state!=ROOT) {
        if (*state==LIST) list(s);
        else rules_panel_draw(p,WIN,STRING);
        PRESENT();
    }
    return 0;
}
