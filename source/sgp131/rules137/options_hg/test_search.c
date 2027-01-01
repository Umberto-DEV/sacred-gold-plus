#include <assert.h>
#include <stdio.h>

static SettingsResult press(SettingsState *s,unsigned key) {
    settings_sample(s,0,1,0);
    settings_sample(s,key,1,0);
    return settings_step(s,key,0);
}

static SettingsResult repeat(SettingsState *s,unsigned key) {
    settings_sample(s,key,1,0);
    return settings_step(s,0,key);
}

static void open_search(SettingsState *s,const SettingsOwners *owner) {
    settings_init(s,&owner->opened);
    assert(rule_choice(s,14)==0);
    s->row=SETTINGS_SEARCH_PRO;
    assert(hg_window(s)==12 && hg_page(s->row)==2);
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_NOOP);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_NOOP && s->view==SETTINGS_ROOT);
    assert(press(s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);
    assert(s->search_row==SETTINGS_SEARCH_TARGET);
}

static void inline_options(SettingsState *s) {
    assert(press(s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s->draft.shiny.target==133);
    assert(s->view==SETTINGS_SEARCH && s->dirty_fields==(1u<<SETTINGS_TARGET));
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_NOOP && s->draft.shiny.target==133);
    assert(repeat(s,SETTINGS_LEFT)==SETTINGS_CHANGED && s->draft.shiny.target==25);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_CHANGED && !s->draft.shiny.target);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_NOOP);
    assert(press(s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s->draft.shiny.target==25);
    assert(!s->dirty_fields && s->snapshot.shiny.target==25);
    assert(press(s,SETTINGS_A)==SETTINGS_CHANGED && s->view==SETTINGS_SELECTOR);
    assert(settings_selector_count(s)==3 && s->selector_cursor==1);
    assert(press(s,SETTINGS_B)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);

    assert(press(s,SETTINGS_Y)==SETTINGS_CHANGED && s->view==SETTINGS_INFO);
    assert(hg_help_row(s)==SETTINGS_TARGET && !s->choice);
    assert(press(s,SETTINGS_A)==SETTINGS_CHANGED && s->view==SETTINGS_INFO && s->choice==1);
    assert(press(s,SETTINGS_A)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);
    assert(s->search_row==SETTINGS_SEARCH_TARGET && !s->awaiting_apply);

    assert(press(s,SETTINGS_DOWN)==SETTINGS_CHANGED && s->search_row==SETTINGS_SEARCH_METHOD);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_NOOP && s->draft.shiny.method==0);
    assert(press(s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s->draft.shiny.method==2);
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s->draft.shiny.method==4);
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_NOOP && s->draft.shiny.method==4);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_CHANGED && s->draft.shiny.method==2);
    assert(s->draft.shiny.target==25 && settings_effective_charge(s)==40);
    assert(press(s,SETTINGS_A)==SETTINGS_CHANGED && s->view==SETTINGS_SELECTOR);
    assert(settings_selector_count(s)==3 && s->selector_cursor==1);
    assert(press(s,SETTINGS_B)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);
    assert(press(s,SETTINGS_Y)==SETTINGS_CHANGED && s->view==SETTINGS_INFO);
    assert(hg_help_row(s)==HG_HELP_METHOD && hg_pages(s)==1);
    assert(press(s,SETTINGS_A)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);
    assert(s->search_row==SETTINGS_SEARCH_METHOD && !s->awaiting_apply);
}

static void prepare(SettingsState *s,const SettingsOwners *owner,unsigned key) {
    unsigned fields=0;
    assert(press(s,SETTINGS_DOWN)==SETTINGS_CHANGED && s->search_row==SETTINGS_SEARCH_PREPARE);
    assert(press(s,SETTINGS_Y)==SETTINGS_CHANGED && hg_help_row(s)==SETTINGS_SEARCH_PRO);
    assert(press(s,SETTINGS_B)==SETTINGS_CHANGED && s->view==SETTINGS_SEARCH);
    assert(press(s,SETTINGS_LEFT)==SETTINGS_NOOP && !s->draft.shiny.search);
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_NOOP && !s->draft.shiny.search);
    assert(press(s,key)==SETTINGS_CHANGED && s->view==SETTINGS_ROOT);
    assert(!s->awaiting_apply && s->draft.shiny.search && s->row==SETTINGS_SEARCH_PRO);
    assert(repeat(s,SETTINGS_RIGHT)==SETTINGS_NOOP && s->view==SETTINGS_ROOT);
    assert(press(s,SETTINGS_A)==SETTINGS_REQUEST_APPLY && orequest(s));
    assert(omodel(owner,s,&fields) && (fields&SETTINGS_FIELD_SEARCH));
    assert(settings_apply_result(s,SGP_SHINY_OK)==SETTINGS_CLOSE_APPLIED);
}

int main(void) {
    SettingsOwners o={0};
    SettingsState s;
    o.opened.editable_rows=SETTINGS_ALL_ROWS;
    o.opened.shiny.available=1;
    o.opened.shiny.mode=1;
    o.opened.shiny.method_mask=21;
    o.opened.shiny.charge=40;
    o.opened.shiny.target=25;
    o.opened.shiny.counts[0]=3;
    o.opened.shiny.counts[2]=o.opened.shiny.counts[4]=1;
    o.opened.candidates[0][0]=o.opened.candidates[2][0]=o.opened.candidates[4][0]=25;
    o.opened.candidates[0][1]=494;
    o.opened.candidates[0][2]=133;

    open_search(&s,&o);
    inline_options(&s);
    prepare(&s,&o,SETTINGS_RIGHT);

    open_search(&s,&o);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED && s.search_row==SETTINGS_SEARCH_METHOD);
    prepare(&s,&o,SETTINGS_A);

    o.opened.shiny.charge=39;
    open_search(&s,&o);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED);
    assert(press(&s,SETTINGS_DOWN)==SETTINGS_CHANGED);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH);
    assert(s.notice==SETTINGS_NOTICE_NEED_CHARGE && !s.draft.shiny.search);

    s.search_row=SETTINGS_SEARCH_TARGET;
    s.snapshot.editable_rows&=~(1u<<SETTINGS_TARGET);
    assert(press(&s,SETTINGS_RIGHT)==SETTINGS_NOOP && s.draft.shiny.target==25);
    assert(press(&s,SETTINGS_A)==SETTINGS_NOOP && s.view==SETTINGS_SEARCH);
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && hg_help_row(&s)==SETTINGS_TARGET);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_SEARCH);
    assert(press(&s,SETTINGS_B)==SETTINGS_CHANGED && s.view==SETTINGS_ROOT);
    s.row=SETTINGS_SHINY_MODE;
    assert(press(&s,SETTINGS_Y)==SETTINGS_CHANGED && hg_help_row(&s)==SETTINGS_SHINY_MODE);
    puts("inline target, sparse methods, two selectors, contextual help, prepare edge");
}
