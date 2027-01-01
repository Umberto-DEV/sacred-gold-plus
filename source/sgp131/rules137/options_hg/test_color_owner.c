#include <assert.h>
#include <stdio.h>

static U16 native[3];
static U8 plus[0x1a];
static U32 mono, button, samplepace;
static U16 *half(unsigned address) {
    assert(address==0x1000 || address==0x1002);
    return &native[(address-0x1000)/2];
}
static U8 *byte(unsigned address) {
    switch(address) {
    case 0x023d8e41: return &plus[0x10];
    case 0x023d89e2: return &plus[0x11];
    case 0x023da240: return &plus[0x12];
    }
    assert(address>=0x023d8700 && address<0x023d871a);
    return &plus[address-0x023d8700];
}
#define HALF(a) (*half(a))
#define BYTE(a) (*byte(a))
#define WORD(a) (*word(a))
#define MONO mono
#define BUTTON button
#define PACE samplepace
static U32 *word(unsigned address) {(void)address;assert(0);return &samplepace;}

/* Fake physical identity and callbacks; the real capture/model/check/store
 * functions below execute their actual field validation on these registers. */
static int oentry(void) {return 1;}
static int oidentity(void *app,OwnerIdentity *id) {
    assert(!app);
    *id=(OwnerIdentity){.app=0,.options=0x1000,.generation=1};
    return 1;
}
static int oidmemory(const OwnerIdentity *id) {return id->options==0x1000 && id->generation==1;}
static int obuffer(const void *p,U32 n,const OwnerIdentity *id) {(void)p;(void)n;(void)id;return 1;}
static int ooverlap(U32 a,U32 n,U32 b,U32 m) {return a<b+m && b<a+n;}
static int ocapability(void) {return 0;}
static unsigned rule_word(unsigned save) {(void)save;return 0;}
static unsigned rule_starter(unsigned save) {(void)save;return 0;}
static unsigned rule_options(unsigned fs) {(void)fs;assert(0);return 0;}
static unsigned rule_gate(const SettingsState *s,unsigned w,unsigned a,unsigned b) {
    (void)s;(void)w;(void)a;(void)b;assert(0);return 0;
}

/* GENERATED */

static void capture(SettingsOwners *o,SettingsState *s) {
    SettingsSnapshot opened;
    assert(settings_owner_capture(NULL,o,&opened)==SGP_SHINY_OK);
    settings_init(s,&opened);
}

int main(void) {
    SettingsOwners o;
    SettingsState s;
    native[2]=0x1234;
    for(unsigned raw=0; raw<=65535; ++raw) {
        unsigned accepted=!raw || (raw>=0xc961 && raw<=0xc964);
        native[1]=(U16)raw;
        capture(&o,&s);
        assert(!!(s.snapshot.editable_rows&(1u<<SETTINGS_NPC))==accepted);
        assert(s.snapshot.plus.npc==(accepted && raw?raw-0xc960:0));
        if(!accepted) {
            s.draft.plus.npc=1;
            refresh_dirty(&s);
            assert(!odirty(&o,&s) && native[1]==raw);
        }
    }
    for(unsigned status=0;status<4;++status)for(unsigned legacy=0;legacy<2;++legacy) {
        plus[3]=(U8)status;plus[0x17]=(U8)legacy;
        for(unsigned i=0;i<5;++i)for(unsigned j=0;j<5;++j) {
            native[0]=1;native[1]=(U16)(i?0xc960+i:0);
            capture(&o,&s);
            s.draft.plus.npc=(U8)j;
            s.draft.native.text=2;
            refresh_dirty(&s);
            assert(odirty(&o,&s));
            ostore(&o,&s);
            assert(native[0]==2 && native[1]==(j?0xc960+j:0) && native[2]==0x1234);
            assert(plus[0x17]==legacy);
            capture(&o,&s);
            assert(s.draft.plus.npc==j && s.draft.native.text==2 && !s.dirty_fields);
        }
    }
    native[1]=0x117d;
    capture(&o,&s);
    s.draft.native.frame=5;
    refresh_dirty(&s);
    assert(odirty(&o,&s));
    ostore(&o,&s);
    assert(native[1]==0x117d && native[2]==0x1234);
    native[1]=0xc962;
    capture(&o,&s);
    s.draft.plus.npc=3;
    refresh_dirty(&s);
    native[1]=0xc964; /* Competing write between capture and final check. */
    assert(!odirty(&o,&s));
    s.awaiting_apply=1;
    assert(settings_apply_result(&s,SGP_SHINY_STALE)==SETTINGS_CHANGED);
    assert(s.view==SETTINGS_ERROR && s.draft.plus.npc==3 && native[1]==0xc964);
    capture(&o,&s);
    s.draft.plus.npc=5;
    refresh_dirty(&s);
    assert(!odirty(&o,&s) && native[1]==0xc964);
    puts("65536 raw, 200 saves, stale/invalid/foreign retained");
}
