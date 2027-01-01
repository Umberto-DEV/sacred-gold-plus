"""Rebuild the Options input from E2 without changing its state ABI."""
from sgp131.rules137.challenge.settings import variant as e2
from sgp131.rules137.settings.variant import patch


_ROWS = """
enum { RULE_PROFILE_ROW=14, RULE_MACHINES_ROW=15,
       RULE_FIRST_DETAIL_ROW=17, RULE_END_ROW=21 };

static unsigned rule_details(const SettingsState *s) {
    return rules_custom(s->rules.value) ? 4u : 0u;
}

static unsigned rule_count(const SettingsState *s) {
    return settings_visible_rows(s)+3u+rule_details(s);
}

static unsigned rule_position(const SettingsState *s,unsigned row) {
    unsigned details=rule_details(s);
    if(row<SETTINGS_SHINY_MODE) return row;
    if(row<RULE_PROFILE_ROW && row<settings_visible_rows(s))
        return row+3u+details;
    if(row==PACE_ROW) return SETTINGS_SHINY_MODE;
    if(row==RULE_PROFILE_ROW) return SETTINGS_SHINY_MODE+1u;
    if(row==RULE_MACHINES_ROW) return SETTINGS_SHINY_MODE+2u+details;
    if(row>=RULE_FIRST_DETAIL_ROW && row<RULE_FIRST_DETAIL_ROW+details)
        return row-4u;
    return rule_count(s);
}

static unsigned rule_row(const SettingsState *s,unsigned pos) {
    if(pos>=rule_count(s)) return RULE_END_ROW;
    if(pos<SETTINGS_SHINY_MODE) return pos;
    if(pos==SETTINGS_SHINY_MODE) return PACE_ROW;
    if(pos==SETTINGS_SHINY_MODE+1u) return RULE_PROFILE_ROW;
    pos-=SETTINGS_SHINY_MODE+2u;
    unsigned details=rule_details(s);
    if(pos<details) return RULE_FIRST_DETAIL_ROW+pos;
    pos-=details;
    return !pos ? RULE_MACHINES_ROW : SETTINGS_SHINY_MODE+pos-1u;
}

static unsigned hg_page(unsigned row) {
    if(row<SETTINGS_DIFFICULTY) return 0;
    if(row<SETTINGS_SHINY_MODE || row==PACE_ROW) return 1;
    return 2;
}

static unsigned hg_first(unsigned page) {
    return page==2 ? RULE_PROFILE_ROW : page==1 ? SETTINGS_DIFFICULTY : SETTINGS_TEXT;
}

/* The third sheet expands from 3 to 5, 7 or 9 rows. Scroll by one
 * row at a time, keeping Machines and Shiny together from Machines
 * onwards. Cursor and text derive their window from the same state. */
static unsigned hg_window(const SettingsState *s) {
    unsigned page=hg_page(s->row);
    if(page!=2) return hg_first(page);
    unsigned first=12, pos=rule_position(s,s->row);
    if(pos>=17) first=pos==17 ? 13 : pos-5;
    return first;
}

static unsigned rule_enabled(const SettingsState *s,unsigned row) {
    unsigned stored;
    if(row<RULE_PROFILE_ROW) return settings_row_enabled(s,row);
    if(row==PACE_ROW) return 1;
    if(!rules_decode(s->snapshot.rule_word,&stored)) return 0;
    if(row<RULE_FIRST_DETAIL_ROW) return 1;
    return row<RULE_END_ROW && rule_details(s);
}

static unsigned rule_cursor(unsigned row) {
    if(row==RULE_PROFILE_ROW) return 0;
    if(row<=PACE_ROW) return row-10u;
    return row-RULE_FIRST_DETAIL_ROW+1u;
}

/* Numeric choices for the renderer. The owner only consumes the draft. */
static unsigned rule_choice(const SettingsState *s,unsigned row) {
    unsigned value=s->rules.value;
    if(row==RULE_PROFILE_ROW)
        return value&RULES_CHALLENGE ? 2u : !!(value&RULES_CUSTOM);
    if(row==PACE_ROW) return s->draft.plus.pace;
    if(row==RULE_FIRST_DETAIL_ROW)
        return value & (s->snapshot.starter_open ? 3u : 2u);
    if(row==RULE_MACHINES_ROW || (row>RULE_FIRST_DETAIL_ROW && row<RULE_END_ROW))
        return (value>>rule_cursor(row)) & 1u;
    return 0;
}
"""

_INPUT = """
static SettingsResult rule_input(SettingsState *s,unsigned key) {
    unsigned value,row=s->row;
    if(row==PACE_ROW) {
        value=s->draft.plus.pace+(key==SETTINGS_RIGHT ? 1u : 2u);
        if(value>=3u) value-=3u;
        s->draft.plus.pace=(SettingsU8)value;
    } else {
        value=rules_change(s->rules.value,rule_cursor(row),key==SETTINGS_LEFT?-1:1,
                           s->snapshot.starter_open);
        if(value==s->rules.value) return SETTINGS_NOOP;
        s->rules.value=(SettingsU8)value;
    }
    s->notice=SETTINGS_NOTICE_NONE;
    refresh_dirty(s);
    return SETTINGS_CHANGED;
}

static SettingsResult change_target(SettingsState *s,int delta) {
    unsigned value=s->draft.shiny.target,index=0,i;
    for(i=1;value && i<=SGP_SHINY_MAX_CANDIDATES;++i) {
        unsigned species=target_at(s,i);
        if(!species) break;
        if(species==value) { index=i; break; }
    }
    if(delta<0) return set_value(s,SETTINGS_TARGET,target_at(s,index ? index-1 : 0));
    value=target_at(s,index+1);
    return value ? set_value(s,SETTINGS_TARGET,value) : SETTINGS_NOOP;
}

static SettingsResult unavailable(SettingsState *s) {
    if(s->notice==SETTINGS_NOTICE_UNAVAILABLE) return SETTINGS_NOOP;
    s->notice=SETTINGS_NOTICE_UNAVAILABLE;
    return SETTINGS_CHANGED;
}

static SettingsResult step_root(SettingsState *s,unsigned key) {
    unsigned row=s->row;
    if(key==SETTINGS_A) {
        if(!s->dirty_groups) return SETTINGS_CLOSE_DISCARD;
        /* The existing owner's apply protocol requires a confirmation view. */
        s->view=SETTINGS_APPLY_CONFIRM;
        s->choice=SETTINGS_CONFIRM_APPLY;
        return request_apply(s);
    }
    if(key==SETTINGS_B) {
        if(!s->dirty_groups) return SETTINGS_CLOSE_DISCARD;
        s->choice=SETTINGS_EXIT_APPLY;
        return transition(s,SETTINGS_EXIT_CONFIRM);
    }
    if(key==SETTINGS_Y) return open_info(s);
    if(key==SETTINGS_L || key==SETTINGS_R) {
        unsigned page=hg_page(row);
        unsigned next=move_clamped(page,2,key==SETTINGS_L?-1:1);
        if(next!=page) row=hg_first(next);
    } else if(key==SETTINGS_UP || key==SETTINGS_DOWN) {
        unsigned pos=rule_position(s,row);
        row=rule_row(s,move_clamped(pos,rule_count(s)-1u,key==SETTINGS_UP?-1:1));
    } else if(key==SETTINGS_LEFT || key==SETTINGS_RIGHT) {
        if(!rule_enabled(s,row)) return unavailable(s);
        if(row>=RULE_PROFILE_ROW) return rule_input(s,key);
        int delta=key==SETTINGS_LEFT ? -1 : 1;
        if(row==SETTINGS_TARGET) return change_target(s,delta);
        if(row==SETTINGS_SEARCH_PRO) {
            if(key!=SETTINGS_RIGHT) return SETTINGS_NOOP;
            s->search_row=SETTINGS_SEARCH_TARGET;
            return transition(s,SETTINGS_SEARCH);
        }
        return set_value(s,row,move_clamped(current_value(s,row),scalar_max(row),delta));
    }
    if(row==s->row) return SETTINGS_NOOP;
    s->row=(SettingsU16)row;
    s->notice=SETTINGS_NOTICE_NONE;
    return SETTINGS_CHANGED;
}
"""

_INFO = """
/* The renderer owns the line breaking and total for the current text. */
static unsigned hg_pages(const SettingsState *s);

static SettingsResult step_info(SettingsState *s,unsigned key) {
    if(key==SETTINGS_B) return transition(s,s->info_origin);
    if(key!=SETTINGS_A) return SETTINGS_NOOP;
    if(s->choice+1u>=hg_pages(s) || s->choice==255u)
        return transition(s,s->info_origin);
    ++s->choice;
    return transition(s,SETTINGS_INFO);
}
"""

_CONFIRM = """
static SettingsResult step_confirmation(SettingsState *s,unsigned key) {
    if(key==SETTINGS_B) return transition(s,SETTINGS_ROOT);
    if(key&DIRECTIONS) {
        unsigned choice=(key&(SETTINGS_UP|SETTINGS_LEFT)) ? SETTINGS_EXIT_APPLY : SETTINGS_EXIT_DISCARD;
        if(choice==s->choice) return SETTINGS_NOOP;
        s->choice=(SettingsU8)choice;
        return SETTINGS_CHANGED;
    }
    if(key!=SETTINGS_A) return SETTINGS_NOOP;
    if(s->choice==SETTINGS_EXIT_APPLY) return request_apply(s);
    if(s->choice!=SETTINGS_EXIT_DISCARD) return SETTINGS_NOOP;
    reset_draft(s);
    refresh_dirty(s);
    transition(s,SETTINGS_ROOT);
    return SETTINGS_CLOSE_DISCARD;
}

"""


def _replace_region(body, first, last, replacement):
    start = body.index(first)
    end = body.index(last, start)
    return patch(body, (body[start:end], replacement))


def controller():
    body = e2.controller()
    body = _replace_region(body, 'static unsigned rule_position(', '/* One volatile session', '')
    body = patch(body, ('static void reset_draft(', _ROWS+'\nstatic void reset_draft('))
    body = _replace_region(body, 'static SettingsResult step_confirmation(',
                           'static unsigned choose_key(', _CONFIRM+_INPUT+_INFO+'\n')
    return patch(body,
        ('    if (s->row >= settings_visible_rows(s)) s->row = SETTINGS_SHINY_MODE;',
         '''    if (s->row < RULE_PROFILE_ROW && s->row >= settings_visible_rows(s))
        s->row = SETTINGS_SHINY_MODE;'''),
        ('    if (row == SETTINGS_FRAME) return 19;',
         '''    if (row == SETTINGS_FRAME) return 19;
    /* Only the menu snapshot reuses row 9. The original NPC byte is untouched. */
    if (row == SETTINGS_NPC) return 4;'''),
        ('    return scalar_max(s->selector_row) + 1;', '    return 0;'),
        ('    return cursor;\n}', '    return 0;\n}'),
        ('    s->info_origin = s->view;\n', '    s->info_origin = s->view;\n    s->choice=0;\n'),
        ('''    case SETTINGS_INFO:
        return keys == SETTINGS_B ? transition(s, s->info_origin) : SETTINGS_NOOP;''',
         '    case SETTINGS_INFO: return step_info(s,keys);'),
        ('    before = s->row; if (s->row>PACE_ROW || (s->row<14 && s->row >= settings_visible_rows(s))) s->row = SETTINGS_SHINY_MODE;',
         '''    before = s->row;
    if (s->row >= RULE_FIRST_DETAIL_ROW && s->row < RULE_END_ROW && !rule_details(s))
        s->row = RULE_PROFILE_ROW;
    else if (s->row >= RULE_END_ROW || (s->row < RULE_PROFILE_ROW && s->row >= settings_visible_rows(s)))
        s->row = SETTINGS_SHINY_MODE;'''),
        ('    case SETTINGS_EXIT_CONFIRM: case SETTINGS_APPLY_CONFIRM:',
         '    case SETTINGS_EXIT_CONFIRM:'))
