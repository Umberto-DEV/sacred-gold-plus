static SettingsResult rule_input(SettingsState *s,unsigned key) {
    RuleSession *r=&s->rules;
    unsigned value,pace=s->row==PACE_ROW;
    if(!r->page) {
        if(key!=SETTINGS_A && key!=SETTINGS_Y) return SETTINGS_NOOP;
        r->temp=pace?s->draft.plus.pace:r->value;
        r->cursor=s->row==14?0:s->row-10;
        r->page=pace || rules_decode(s->snapshot.rule_word,&value)?(key==SETTINGS_A?1:2):3;
    } else if(key==SETTINGS_B || key==SETTINGS_A) {
        if(key==SETTINGS_A && r->page==1) {
            if(pace)s->draft.plus.pace=r->temp;
            else r->value=r->temp;
        }
        r->page=0;
        refresh_dirty(s);
    } else if(r->page<=2 && (r->page==2 || (r->temp&64)) && s->row==14 && (key==SETTINGS_UP || key==SETTINGS_DOWN)) {
        value=move_clamped(r->cursor,4,key==SETTINGS_UP?-1:1);
        if(value==r->cursor)return SETTINGS_NOOP;
        r->cursor=value;
        return SETTINGS_CHANGED;
    } else if(r->page==1 && (key==SETTINGS_LEFT || key==SETTINGS_RIGHT)) {
        if(pace) {
            value=r->temp+(key==SETTINGS_RIGHT?1:2);
            if(value>=3)value-=3;
        } else value=rules_change(r->temp,r->cursor,key==SETTINGS_LEFT?-1:1,s->snapshot.starter_open);
        if(value==r->temp)return SETTINGS_NOOP;
        r->temp=value;
        return SETTINGS_CHANGED;
    } else return SETTINGS_NOOP;
    s->release_gate=1;
    return SETTINGS_CHANGED;
}
