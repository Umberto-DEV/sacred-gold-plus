static SettingsResult rule_input(SettingsState *s,unsigned key) {
    RuleSession *r=&s->rules;
    unsigned value,menu=s->row==15;
    if(!r->page) {
        if(key!=SETTINGS_A && key!=SETTINGS_Y) return SETTINGS_NOOP;
        r->temp=r->value;
        r->cursor=menu?5:0;
        r->page=rules_decode(s->snapshot.rule_word,&value)?(key==SETTINGS_A?1:2):3;
    } else if(key==SETTINGS_B || key==SETTINGS_A) {
        if(key==SETTINGS_A && r->page==1) r->value=r->temp;
        r->page=0;
        refresh_dirty(s);
    } else if(r->page<=2 && (r->page==2 || (r->temp&64)) && !menu && (key==SETTINGS_UP || key==SETTINGS_DOWN)) {
        value=move_clamped(r->cursor,4,key==SETTINGS_UP?-1:1);
        if(value==r->cursor)return SETTINGS_NOOP;
        r->cursor=value;
        return SETTINGS_CHANGED;
    } else if(r->page==1 && (key==SETTINGS_LEFT || key==SETTINGS_RIGHT)) {
        value=rules_change(r->temp,r->cursor,key==SETTINGS_LEFT?-1:1,s->snapshot.starter_open);
        if(value==r->temp)return SETTINGS_NOOP;
        r->temp=value;
        return SETTINGS_CHANGED;
    } else return SETTINGS_NOOP;
    s->release_gate=1;
    return SETTINGS_CHANGED;
}
