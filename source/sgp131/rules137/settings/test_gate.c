#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    SettingsOwners o={0};
    SettingsState s;
    unsigned f;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.shiny.available=1;
    for(unsigned a=0;a<3;a++)for(unsigned b=0;b<3;b++){
        o.opened.plus.pace=a;
        o.opened.rule_word=~0u;
        settings_init(&s,&o.opened);
        s.draft.plus.pace=b;
        refresh_dirty(&s);
        assert(omodel(&o,&s,&f) && f==(a!=b?1u<<18:0));
        assert(!rule_gate(&s,~0u,0,3));
        s.dirty_fields^=1u<<18;
        assert(!omodel(&o,&s,&f));
        s.draft.plus.pace=3;
        refresh_dirty(&s);
        assert(!omodel(&o,&s,&f));
    }
    o.opened.plus.pace=0;
    for(unsigned a=0;a<128;a++)for(unsigned b=0;b<128;b++){
        o.opened.rule_word=rules_encode(a);
        settings_init(&s,&o.opened);
        s.rules.value=b;
        refresh_dirty(&s);
        assert(omodel(&o,&s,&f) && "owner rejected valid changes");
        unsigned raw=o.opened.rule_word;
        assert(!rule_gate(&s,raw,1,0) || ((a^b)&1));
        assert(rule_gate(&s,raw,0,0)==(((a^b)&1)?4u:0u));
        assert(rule_gate(&s,raw^32,1,0)==(a==b?0u:4u));
        assert(rule_gate(&s,raw,1,3)==(((a^b)&1)?4u:(b&72)==72 && (a&72)!=72?3u:0u));
        s.snapshot.starter_open=o.opened.starter_open=1;
        assert(!rule_gate(&s,raw,1,0));
        s.draft.native.audio=1;
        s.draft.shiny.mode=1;
        s.draft.plus.pace=2;
        refresh_dirty(&s);
        assert(omodel(&o,&s,&f) && s.dirty_groups==7 && (f&(1u<<18)));
        o.opened.starter_open=s.snapshot.starter_open=0;
        for(unsigned page=1; page<=3; ++page){
            s.rules.page=page;
            assert(omodel(&o,&s,&f) && "owner preview with an open sheet");
        }
        s.rules.page=0;
        s.rules.value|=128;
        assert(!omodel(&o,&s,&f));
        s.rules.value&=127;
        s.dirty_fields^=1u<<16;
        assert(!omodel(&o,&s,&f));
    }
}
