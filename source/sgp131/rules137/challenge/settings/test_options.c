#include <stdio.h>
#include <assert.h>

static SettingsResult press(SettingsState *s,unsigned key) {
    settings_sample(s,0,1,0);
    settings_sample(s,key,1,0);
    return settings_step(s,key,0);
}
static unsigned raw8(unsigned v) {
    return v>=128 ? 0x33564700u|v : v ? 0x32564700u|v : 0;
}
static unsigned stopped(unsigned v) {
    return (v>=128 || (v&72)==72);
}
static unsigned dirty(unsigned a,unsigned b) {
    return (((a^b)&223)?65536u:0)|(((a^b)&32)?131072u:0);
}
static void activate(unsigned start,unsigned open) {
    SettingsOwners o={0};
    SettingsState s;
    unsigned f;
    o.opened.starter_open=open;
    o.opened.rule_word=raw8(start);
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    settings_init(&s,&o.opened);
    press(&s,SETTINGS_R);
    for(unsigned i=0;i<5;i++)press(&s,SETTINGS_DOWN);
    assert(s.row==14 && !s.dirty_fields);
    press(&s,SETTINGS_A);
    if(!(start&64))press(&s,SETTINGS_RIGHT);
    assert(s.rules.temp==(start|64));
    press(&s,SETTINGS_RIGHT);
    assert(s.rules.temp==(start|192) && s.rules.value==start && !s.dirty_fields);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_NOOP && !s.rules.cursor);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP);
    press(&s,SETTINGS_B);
    assert(s.rules.value==start && !s.dirty_fields);
    press(&s,SETTINGS_A);
    if(!(start&64))press(&s,SETTINGS_RIGHT);
    press(&s,SETTINGS_RIGHT);
    press(&s,SETTINGS_A);
    assert(s.rules.value==(start|192) && !s.rules.page);
    assert(s.dirty_fields==65536 && s.dirty_groups==SETTINGS_PLUS);
    assert(omodel(&o,&s,&f) && f==65536);
    press(&s,SETTINGS_Y);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_NOOP);
    press(&s,SETTINGS_B);
    press(&s,SETTINGS_DOWN);
    press(&s,SETTINGS_A);
    press(&s,(start&32)?SETTINGS_LEFT:SETTINGS_RIGHT);
    press(&s,SETTINGS_A);
    assert(s.rules.value==((start|192)^32) && s.dirty_fields==196608);
    assert(omodel(&o,&s,&f) && f==196608);
    assert(rule_gate(&s,raw8(start),open,3)==(stopped(start)?0u:3u));
    press(&s,SETTINGS_X);
    assert(s.view==SETTINGS_APPLY_CONFIRM && s.choice==SETTINGS_CONFIRM_CANCEL);
    press(&s,SETTINGS_LEFT);
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    assert(s.awaiting_apply && s.snapshot.rule_word==raw8(start));
    assert(!rule_gate(&s,raw8(start),open,0));
    assert(settings_apply_result(&s,0)==SETTINGS_CLOSE_APPLIED);
    o.opened.rule_word=rules_encode(s.rules.value);
    assert(o.opened.rule_word==raw8((start|192)^32));
    settings_init(&s,&o.opened);
    s.row=14;
    press(&s,SETTINGS_A);press(&s,SETTINGS_LEFT);
    assert(s.rules.temp==((start|64)^32));
    press(&s,SETTINGS_A);
    assert(s.dirty_fields==65536 && omodel(&o,&s,&f));
    press(&s,SETTINGS_B);
    assert(s.view==SETTINGS_EXIT_CONFIRM);
    press(&s,SETTINGS_LEFT);
    assert(press(&s,SETTINGS_A)==SETTINGS_CLOSE_DISCARD);
    assert(s.rules.value==((start|192)^32) && !s.dirty_fields);
}
int main(void) {
    for(unsigned v=0;v<128;v++)for(unsigned open=0;open<2;open++)activate(v,open);
    SettingsOwners o={0};
    SettingsState s;
    unsigned fields;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    for(unsigned a=0;a<256;a++) {
        unsigned raw=raw8(a);
        o.opened.rule_word=raw;
        settings_init(&s,&o.opened);
        assert(s.rules.value==a && !s.dirty_fields && rules_encode(a)==raw);
        if(a>=128) {
            s.row=14;
            press(&s,SETTINGS_A);press(&s,SETTINGS_LEFT);
            assert(s.rules.temp==(a&127));
            press(&s,SETTINGS_B);assert(s.rules.value==a);
        }
        for(unsigned b=0;b<256;b++) {
            s.rules.value=b;
            refresh_dirty(&s);
            assert(omodel(&o,&s,&fields) && fields==dirty(a,b));
            assert(s.dirty_groups==(a==b?0:SETTINGS_PLUS));
            for(unsigned e=0;e<4;e++) {
                unsigned reason=stopped(b)&&!stopped(a)?e:0;
                assert(rule_gate(&s,raw,0,e)==(((a^b)&1)?4:reason));
                assert(rule_gate(&s,raw,1,e)==(((a^b)&1)?4:reason));
                o.opened.starter_open=s.snapshot.starter_open=1;
                assert(rule_gate(&s,raw,0,e)==(((a^b)&1)?4:reason));
                assert(rule_gate(&s,raw,1,e)==reason);
                o.opened.starter_open=s.snapshot.starter_open=0;
            }
            assert(rule_gate(&s,raw^32,1,0)==(a==b?0:4));
            s.rules.page=1;assert(rule_gate(&s,raw,1,0)==(a==b?0:4));s.rules.page=0;
            s.dirty_fields^=65536;assert(!omodel(&o,&s,&fields));s.dirty_fields^=65536;
        }
    }
    for(unsigned i=0;i<256;i++) {
        o.opened.rule_word=i<128 ? 0x33564700u|i : 0x32564700u|i;
        settings_init(&s,&o.opened);
        assert(!s.rules.value);
        for(unsigned row=14;row<=15;row++) {
            s.row=row;press(&s,SETTINGS_A);
            assert(s.rules.page==3 && press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP);
            press(&s,SETTINGS_B);
            assert(!s.dirty_fields);
        }
        s.row=16;
        press(&s,SETTINGS_A);press(&s,SETTINGS_RIGHT);press(&s,SETTINGS_A);
        assert(omodel(&o,&s,&fields) && fields==262144);
        assert(!rule_gate(&s,o.opened.rule_word,1,0));
        s.rules.value=128;refresh_dirty(&s);
        assert(rule_gate(&s,o.opened.rule_word,1,0)==4);
    }
    puts("65536 transitions, 256 activations, 256 invalid tags");
}
