#include <assert.h>
#include <stdio.h>
static SettingsResult press(SettingsState *s,unsigned key) {
    settings_sample(s,0,1,0);
    settings_sample(s,key,1,0);
    return settings_step(s,key,0);
}
static void edit(SettingsState *a,unsigned row,unsigned value) {
    assert(a->rules.cursor==row);
    press(a,value?SETTINGS_RIGHT:SETTINGS_LEFT);
    if(row<4)press(a,SETTINGS_DOWN);
}
int main(void) {
    SettingsSnapshot x={0};
    SettingsState a;
    x.editable_rows=SETTINGS_ALL_ROWS;
    for(unsigned mode=0;mode<2;mode++) {
        x.shiny.mode=mode;
        settings_init(&a,&x);
        a.row=SETTINGS_WIFI;
        press(&a,SETTINGS_DOWN);
        assert(a.row==14);
        press(&a,SETTINGS_DOWN); assert(a.row==15);
        press(&a,SETTINGS_DOWN); assert(a.row==16);
        press(&a,SETTINGS_DOWN); assert(a.row==SETTINGS_SHINY_MODE);
        press(&a,SETTINGS_UP); assert(a.row==16);
        press(&a,SETTINGS_UP); assert(a.row==15);
        press(&a,SETTINGS_UP); assert(a.row==14);
        press(&a,SETTINGS_Y);press(&a,SETTINGS_RIGHT);press(&a,SETTINGS_B);
        assert(a.row==14 && !a.dirty_groups);
        press(&a,SETTINGS_R); assert(a.row==11);
        press(&a,SETTINGS_L); assert(a.row==6);
        for(unsigned i=0;i<15+mode*2;i++)assert(rule_position(rule_row(i))==i);
    }
    for(unsigned word=0; word<=128; word++) for(unsigned pace=0; pace<3; pace++){
        x.rule_word=word==128 ? ~0u : rules_encode(word);
        x.plus.pace=pace;
        settings_init(&a,&x);
        a.row=16;
        press(&a,SETTINGS_Y);
        assert(a.rules.page==2 && a.rules.cursor==6);
        press(&a,SETTINGS_RIGHT);press(&a,SETTINGS_A);
        assert(a.draft.plus.pace==pace && !a.dirty_groups);
        press(&a,SETTINGS_A);press(&a,SETTINGS_LEFT);
        assert(a.rules.page==1 && a.rules.temp==(pace+2)%3);
        press(&a,SETTINGS_B);
        assert(a.draft.plus.pace==pace && !a.dirty_groups);
        press(&a,SETTINGS_A);press(&a,SETTINGS_RIGHT);press(&a,SETTINGS_A);
        assert(a.draft.plus.pace==(pace+1)%3 && a.snapshot.plus.pace==pace);
        assert(a.dirty_fields==(1u<<18) && a.dirty_groups==SETTINGS_PLUS);
        assert(a.rules.value==(word==128?0:word));
        press(&a,SETTINGS_X);
        assert(a.view==SETTINGS_APPLY_CONFIRM && a.choice==SETTINGS_CONFIRM_CANCEL);
        press(&a,SETTINGS_B);
        press(&a,SETTINGS_B);press(&a,SETTINGS_LEFT);
        assert(press(&a,SETTINGS_A)==SETTINGS_CLOSE_DISCARD);
        assert(a.draft.plus.pace==pace && !a.dirty_groups);
    }
    x.plus.pace=0;
    for(unsigned before=0;before<128;before++)for(unsigned dest=0;dest<128;dest++){
        x.rule_word=rules_encode(before);
        x.starter_open=1;
        settings_init(&a,&x);
        a.row=14;
        press(&a,SETTINGS_A);edit(&a,0,1);
        for(unsigned i=0;i<((dest-before)&3);i++)press(&a,SETTINGS_RIGHT);
        press(&a,SETTINGS_DOWN);
        for(unsigned i=2;i<=4;i++)edit(&a,i,dest&(1<<i));
        for(unsigned i=0;i<4;i++)press(&a,SETTINGS_UP);
        edit(&a,0,dest&64);
        press(&a,SETTINGS_A);
        press(&a,SETTINGS_DOWN);
        press(&a,SETTINGS_A);edit(&a,5,dest&32);press(&a,SETTINGS_A);
        assert(a.rules.value==dest);
        assert(a.dirty_fields==(((before^dest)&95?65536u:0)|((before^dest)&32?131072u:0)));
        assert(a.dirty_groups==(before==dest?0:SETTINGS_PLUS));
        press(&a,SETTINGS_A);
        press(&a,(dest&32)?SETTINGS_LEFT:SETTINGS_RIGHT);
        press(&a,SETTINGS_B);assert(a.rules.value==dest);
        press(&a,SETTINGS_X);
        assert(a.view==SETTINGS_APPLY_CONFIRM && a.choice==SETTINGS_CONFIRM_CANCEL);
        press(&a,SETTINGS_B);
        if(before==dest)assert(press(&a,SETTINGS_B)==SETTINGS_CLOSE_DISCARD);
        else {press(&a,SETTINGS_B);assert(a.view==SETTINGS_EXIT_CONFIRM);
            press(&a,SETTINGS_LEFT);assert(press(&a,SETTINGS_A)==SETTINGS_CLOSE_DISCARD);
            assert(a.rules.value==before && !a.dirty_fields);}
    }
    for (unsigned i=0;i<2;++i){
    x.rule_word=i ? 0x32564700u : 0xffffffffu;
    settings_init(&a,&x);a.row=14;assert(!a.rules.value);press(&a,SETTINGS_RIGHT);assert(!a.notice);press(&a,SETTINGS_A);press(&a,SETTINGS_RIGHT);
    assert(a.rules.page==3);press(&a,SETTINGS_B);assert(!a.dirty_fields);
    }
    x.rule_word=rules_encode(65);x.starter_open=0;
    settings_init(&a,&x);a.row=14;press(&a,SETTINGS_A);
    settings_sample(&a,SETTINGS_A,1,0);
    assert(settings_step(&a,SETTINGS_A,0)==SETTINGS_NOOP && a.rules.page==1);
    press(&a,SETTINGS_DOWN);press(&a,SETTINGS_RIGHT);press(&a,SETTINGS_A);
    assert(a.rules.value==67);
    puts("16384 transitions ok");
}
