#include <assert.h>
#include <stdio.h>
/* Only the addressed word and the volatile walking setting are legal in this
 * test. Exercise the generated ostore definition against two canary words. */
static unsigned area[3],pace,accesses;
static unsigned *word(unsigned addr) {
    assert(addr==0x1000u+0x10ac);
    accesses++;
    return area+1;
}
#define WORD(x) (*word(x))
#define PACE pace
#define BYTE(x) (*word(x))
#define HALF(x) (*word(x))
#define BUTTON (*word(0))
/* STORE */
int main(void) {
    SettingsOwners o={0};
    SettingsState s;
    unsigned fields;
    o.save=0x1000;
    o.opened.starter_open=1;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    for(unsigned a=0;a<256;a++)for(unsigned b=0;b<256;b++) {
        unsigned old=rules_encode(a);
        o.opened.rule_word=old;
        settings_init(&s,&o.opened);
        s.rules.value=b;
        refresh_dirty(&s);
        assert(omodel(&o,&s,&fields));
        assert(!rule_gate(&s,old,1,0));
        accesses=0;
        area[0]=0x12345678;
        area[1]=old;
        area[2]=0x98765432;
        pace=0;
        ostore(&o,&s);
        assert(area[0]==0x12345678 && area[2]==0x98765432 && !pace);
        assert(area[1]==(b>=128?(0x33564700|b):b?(0x32564700|b):0));
        assert(accesses==(a!=b));
    }
    for(unsigned i=0;i<256;i++) {
        unsigned raw=i<128 ? 0x33564700u|i : 0x32564700u|i;
        o.opened.rule_word=area[1]=raw;
        settings_init(&s,&o.opened);
        s.draft.plus.pace=2;
        refresh_dirty(&s);
        assert(omodel(&o,&s,&fields) && fields==PACE_FIELD);
        assert(!rule_gate(&s,raw,0,3));
        accesses=0;
        pace=0;
        ostore(&o,&s);
        assert(!accesses && area[1]==raw && pace==2);
    }
    puts("65536 store decisions, 256 unknown tags unchanged");
}
