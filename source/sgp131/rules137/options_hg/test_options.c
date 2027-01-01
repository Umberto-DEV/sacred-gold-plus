#include <assert.h>
#include <stdio.h>

static SettingsResult press(SettingsState *s,unsigned key) {
    settings_sample(s,0,1,0);
    settings_sample(s,key,1,0);
    return settings_step(s,key,0);
}

static void reset(SettingsState *s,SettingsOwners *o) {
    settings_init(s,&o->opened);
}

static void confirm_result(SettingsState *s,SettingsOwners *o,unsigned fields) {
    unsigned seen=0;
    assert(orequest(s) && omodel(o,s,&seen) && seen==fields);
    assert(settings_apply_result(s,SGP_SHINY_OK)==SETTINGS_CLOSE_APPLIED);
    assert(!s->awaiting_apply);
}

static void menu_matrix(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.shiny.available=1;
    for(unsigned value=0;value<256u;++value) {
        unsigned details=((value&192u)==64u) ? 4u : 0u;
        o.opened.rule_word=rules_encode(value);
        for(unsigned mode=0;mode<2;++mode) for(unsigned open=0;open<2;++open) {
            unsigned expected[21],count=0;
            o.opened.shiny.mode=mode;
            o.opened.starter_open=open;
            reset(&s,&o);
            for(unsigned i=0;i<10;++i) expected[count++]=i;
            expected[count++]=10;
            expected[count++]=16;
            expected[count++]=14;
            for(unsigned i=0;i<details;++i) expected[count++]=17+i;
            expected[count++]=15;
            expected[count++]=11;
            if(mode) { expected[count++]=12; expected[count++]=13; }
            assert(rule_count(&s)==count && count==15+details+2*mode);
            for(unsigned i=0;i<count;++i) {
                unsigned row=expected[i];
                assert(rule_row(&s,i)==row && rule_position(&s,row)==i && s.row==row);
                assert(rule_enabled(&s,row));
                assert(hg_page(row)==(i<6 ? 0u : i<12 ? 1u : 2u));
                unsigned first=hg_window(&s);
                assert(i>=first && i-first<6);
                assert(first==(i<6 ? 0u : i<12 ? 6u : i<17 ? 12u : i<=18 ? 13u : i-5));
                if(row==RULE_MACHINES_ROW || row==SETTINGS_SHINY_MODE) {
                    unsigned machines=rule_position(&s,RULE_MACHINES_ROW);
                    assert(machines>=first && machines+1<first+6);
                    assert(rule_row(&s,machines+1)==SETTINGS_SHINY_MODE);
                }
                assert(press(&s,SETTINGS_DOWN)==(i+1==count?SETTINGS_NOOP:SETTINGS_CHANGED));
            }
            for(unsigned i=count-1;i>0;--i) {
                unsigned before=hg_window(&s);
                assert(press(&s,SETTINGS_UP)==SETTINGS_CHANGED && s.row==expected[i-1]);
                unsigned first=hg_window(&s);
                assert(first<i && i-first<=6);
                if(i>12 && before!=first) assert(before==first+1);
            }
            assert(press(&s,SETTINGS_UP)==SETTINGS_NOOP && s.row==0);
            assert(rule_position(&s,SETTINGS_NPC)==9 && rule_enabled(&s,SETTINGS_NPC));
            assert(rule_row(&s,count)==21 && rule_row(&s,~0u)==21);
            assert(rule_position(&s,21)==count && rule_position(&s,~0u)==count);
            assert(!details || rule_choice(&s,17)==(value & (open ? 3u : 2u)));
            assert(!details || rule_choice(&s,18)==!!(value&4u));
            assert(!details || rule_choice(&s,19)==!!(value&8u));
            assert(!details || rule_choice(&s,20)==!!(value&16u));
            assert(details || rule_position(&s,17)==count);
            assert(mode || rule_position(&s,12)==count);
            assert(rule_choice(&s,14)==((value&128u)?2u:details?1u:0u));
            assert(rule_choice(&s,15)==!!(value&32u) && rule_choice(&s,16)==0);
            assert(!s.dirty_fields && s.rules.value==value);
        }
    }
}

static void inline_edits(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.starter_open=1;
    reset(&s,&o);
    assert(press(&s,SETTINGS_R)==SETTINGS_CHANGED && s.row==SETTINGS_DIFFICULTY);
    assert(press(&s,SETTINGS_R)==SETTINGS_CHANGED && s.row==14);
    assert(press(&s,SETTINGS_R)==SETTINGS_NOOP && s.row==14);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==15);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_SHINY_MODE);
    assert(press(&s,SETTINGS_R)==SETTINGS_NOOP && s.row==SETTINGS_SHINY_MODE);
    assert(press(&s,SETTINGS_L)==SETTINGS_CHANGED && s.row==SETTINGS_DIFFICULTY);
    assert(press(&s,SETTINGS_L)==SETTINGS_CHANGED && s.row==SETTINGS_TEXT);
    assert(press(&s,SETTINGS_L)==SETTINGS_NOOP);
    s.row=SETTINGS_FRAME;
    for(unsigned i=0;i<19;++i) assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED);
    assert(s.draft.native.frame==19 && s.view==SETTINGS_ROOT && s.dirty_fields==(1u<<5));
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.native.frame==0);
    assert(!s.dirty_fields);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.draft.native.frame==19);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.draft.native.frame==18);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_DIFFICULTY);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.plus.difficulty==1);
    s.row=14;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.rules.value==64 && !s.rules.page);
    for(unsigned row=17;row<21;++row) {
        assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==row);
        assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && rule_choice(&s,row)==1);
    }
    assert(s.rules.value==93);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==15);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.rules.value==125);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_SHINY_MODE);
    s.row=16;
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.draft.plus.pace==2);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.plus.pace==0);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.plus.pace==1);
    s.row=14;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.rules.value==253);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==15);
    assert(press(&s,SETTINGS_UP)==SETTINGS_CHANGED && s.row==14);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.rules.value==125);
    assert(rule_row(&s,13)==17);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.rules.value==61);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==15);
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    assert(s.snapshot.rule_word==0 && s.rules.value==61);
    confirm_result(&s,&o,(1u<<5)|(1u<<6)|(7u<<16));

    o.opened.rule_word=rules_encode(65);
    o.opened.starter_open=0;
    reset(&s,&o);
    s.row=17;
    assert(rule_enabled(&s,17) && rule_choice(&s,17)==0);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.rules.value==67 &&
           rule_choice(&s,17)==2);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP && (s.rules.value&1));
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.rules.value==65);
    assert(!s.dirty_fields);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==18);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.rules.value==69);

    o.opened.rule_word=~0u;
    reset(&s,&o);
    s.row=14;
    assert(!rule_enabled(&s,14) && !rule_enabled(&s,15) && rule_enabled(&s,16));
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && !s.rules.value);
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO && !s.rules.page);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && !s.rules.page);
    s.row=16;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.dirty_fields==(1u<<18));
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    confirm_result(&s,&o,1u<<18);
}

static void confirmation(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    reset(&s,&o);
    assert(press(&s,SETTINGS_A)==SETTINGS_CLOSE_DISCARD && !s.awaiting_apply);
    assert(press(&s,SETTINGS_X)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_B)==SETTINGS_CLOSE_DISCARD);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.native.text==1);
    assert(press(&s,SETTINGS_X)==SETTINGS_NOOP && s.view==SETTINGS_ROOT);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_EXIT_CONFIRM &&
           s.choice==0 && !s.awaiting_apply);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.choice==1);
    assert(press(&s,SETTINGS_UP)==SETTINGS_CHANGED && s.choice==0);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.choice==1);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT);
    assert(s.dirty_fields==1 && s.draft.native.text==1 && s.choice==1);
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY && s.choice==0);
    assert(orequest(&s));
    assert(settings_apply_result(&s,SGP_SHINY_STALE)==SETTINGS_CHANGED);
    assert(s.view==SETTINGS_ERROR && s.dirty_fields==1 && s.draft.native.text==1);
    assert(press(&s,SETTINGS_X)==SETTINGS_NOOP && press(&s,SETTINGS_A)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.choice==0);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.choice==1);
    assert(press(&s,SETTINGS_A)==SETTINGS_CLOSE_DISCARD);
    assert(!s.dirty_fields && !s.awaiting_apply && s.draft.native.text==0);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.choice==0);
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    confirm_result(&s,&o,1);
}

static void info_and_keypad(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.rule_word=rules_encode(64);
    reset(&s,&o);
    s.row=14;
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO && !s.rules.page);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_NOOP && !s.choice && s.row==14);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP && s.rules.value==64);
    assert(press(&s,SETTINGS_X)==SETTINGS_NOOP && !s.awaiting_apply);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_INFO && s.choice==1);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_INFO && s.choice==2);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT && !s.awaiting_apply);
    s.row=SETTINGS_FRAME;
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_INFO && s.choice==1);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT);

    settings_sample(&s,0,1,0); /* Release the previous view. */
    settings_sample(&s,SETTINGS_LEFT|SETTINGS_RIGHT,1,0);
    unsigned opposed=settings_keys(SETTINGS_LEFT|SETTINGS_RIGHT,0,0);
    assert(opposed==SETTINGS_KEYS_CANCELLED);
    assert(settings_step(&s,opposed,SETTINGS_RIGHT)==SETTINGS_NOOP);
    settings_sample(&s,0,1,1);
    assert(settings_step(&s,SETTINGS_RIGHT,0)==SETTINGS_NOOP);
    settings_sample(&s,0,0,0);
    assert(settings_step(&s,SETTINGS_RIGHT,0)==SETTINGS_NOOP && s.release_gate);
    settings_sample(&s,0,1,0);
    assert(settings_step(&s,SETTINGS_RIGHT,0)==SETTINGS_NOOP && !s.release_gate);
    settings_sample(&s,0,1,0);
    assert(settings_step(&s,0,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.native.frame==1);
    assert(settings_keys(SETTINGS_A,SETTINGS_L,3)==SETTINGS_L);
    assert(settings_keys(SETTINGS_A,SETTINGS_L|SETTINGS_A,3)==(SETTINGS_L|SETTINGS_A));
    assert(settings_keys(0,SETTINGS_L|SETTINGS_R,0)==SETTINGS_KEYS_CANCELLED);
    s.row=SETTINGS_BUTTON;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.native.button==1);
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    confirm_result(&s,&o,(1u<<SETTINGS_FRAME)|(1u<<SETTINGS_BUTTON));
}

static void shiny(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.shiny.available=1;
    o.opened.shiny.mode=1;
    o.opened.shiny.method_mask=5;
    o.opened.shiny.counts[0]=4;
    o.opened.shiny.counts[2]=1;
    o.opened.candidates[0][0]=25;
    o.opened.candidates[0][1]=494;
    o.opened.candidates[0][2]=0;
    o.opened.candidates[0][3]=133;
    o.opened.candidates[2][0]=25;
    o.opened.shiny.target=25;
    o.opened.shiny.charge=40;
    reset(&s,&o);
    s.row=SETTINGS_TARGET;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.shiny.target==133);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT &&
           s.draft.shiny.target==133 && !s.awaiting_apply);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.draft.shiny.target==25);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_SEARCH_PRO);
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT);
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_NOOP);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH);
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && s.view==SETTINGS_INFO);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_SELECTOR);
    assert(settings_selector_count(&s)==3 && s.selector_cursor==1);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.selector_pending==133);
    assert(press(&s,SETTINGS_X)==SETTINGS_NOOP && !s.awaiting_apply);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH &&
           s.draft.shiny.target==25);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.search_row==SETTINGS_SEARCH_METHOD);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.shiny.method==2);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && settings_selector_count(&s)==2);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.search_row==SETTINGS_SEARCH_PREPARE);
    assert(press(&s,SETTINGS_A)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT &&
           s.draft.shiny.search && s.dirty_fields==(SETTINGS_FIELD_METHOD|SETTINGS_FIELD_SEARCH));
    assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
    confirm_result(&s,&o,SETTINGS_FIELD_METHOD|SETTINGS_FIELD_SEARCH);

    reset(&s,&o);
    s.row=SETTINGS_SHINY_MODE;
    assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && rule_count(&s)==15);
    assert(!rule_enabled(&s,SETTINGS_TARGET) && !rule_enabled(&s,SETTINGS_SEARCH_PRO));
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_NOOP);

    o.opened.shiny.available=0;
    reset(&s,&o);
    s.row=SETTINGS_SEARCH_PRO;
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT &&
           s.notice==SETTINGS_NOTICE_UNAVAILABLE);
}

static void menu_color(void) {
    for(unsigned old=0;old<5;old++) {
        SettingsOwners o={0};
        SettingsState s;
        o.opened.editable_rows=SETTINGS_ALL_ROWS;
        o.opened.plus.npc=(SettingsU8)old;
        reset(&s,&o);
        s.row=SETTINGS_ANIMATION;
        assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_NPC);
        assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.draft.plus.npc==(old+1)%5);
        assert(s.dirty_fields==(1u<<SETTINGS_NPC));
        assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && !s.dirty_fields);
        assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.row==SETTINGS_WIFI);
        assert(press(&s,SETTINGS_UP)==SETTINGS_CHANGED && s.row==SETTINGS_NPC);
        assert(press(&s,SETTINGS_LEFT)==SETTINGS_CHANGED && s.draft.plus.npc==(old+4)%5);
        assert(press(&s,SETTINGS_A)==SETTINGS_REQUEST_APPLY);
        confirm_result(&s,&o,1u<<SETTINGS_NPC);
    }
}

int main(void) {
    menu_color();
    menu_matrix();
    inline_edits();
    confirmation();
    info_and_keypad();
    shiny();
    puts("1024 menus, native/Plus, confirmation, release gate, Shiny");
}
