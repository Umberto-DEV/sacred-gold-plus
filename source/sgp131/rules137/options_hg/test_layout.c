#include <assert.h>
#include <stdio.h>
#include <string.h>

enum { POOL_BYTES = 416, GUARD = 0x75ee311f };
static unsigned directory[32768];
static unsigned pool[POOL_BYTES / 4 + 2];
static unsigned char widths[509];
static SettingsState state;
static SettingsRenderPlan plan;
static SettingsRenderCatalog resources;
static SettingsRenderRequest request = {
    &state, &resources, &plan, sizeof(plan), pool + 1, POOL_BYTES, 1, 0, 0, 0
};
static unsigned cases, peak;


static void check_version(void)
{
    static const unsigned short expected[]=EXPECTED_HEADER;
    unsigned right=0;
    for(unsigned i=0;i<plan.count;i++){
        const SettingsDrawOp *o=&plan.ops[i];
        if(o->y || o->x<146 || !(o->flags&HG_TITLE))continue;
        ++right;
        assert(o->units==sizeof(expected)/sizeof(*expected));
        if(o->kind==SETTINGS_DRAW_TEXT){
            unsigned units=0;
            const unsigned char *src=sr_lookup(&resources,o->id,&units);
            assert(src && units==o->units);
            for(unsigned j=0;j<units;j++)assert(sr16(src+2*j)==expected[j]);
        }else{
            assert(o->kind==SETTINGS_DRAW_PREVIEW);
            const unsigned short *src=(const unsigned short *)((const unsigned char *)(pool+1)+o->offset);
            for(unsigned j=0;j<o->units;j++)assert(src[j]==expected[j]);
        }
    }
    assert(right==1);
}

static void check_layout(unsigned view)
{
    state.view = (SettingsU8)view;
    pool[0] = pool[POOL_BYTES / 4 + 1] = GUARD;
    assert(settings_render_build(&request));
    assert(pool[0] == GUARD && pool[POOL_BYTES / 4 + 1] == GUARD);
    assert(sr_plan(&plan) && plan.view == view && plan.pool_used <= POOL_BYTES);
    if (plan.pool_used > peak) peak = plan.pool_used;
    ++cases;
    if(view==SETTINGS_ROOT && state.notice==SETTINGS_NOTICE_NONE) {
        unsigned first=hg_window(&state);
        unsigned rows=rule_count(&state)-first;
        if(rows>6)rows=6;
        assert(plan.count>=2+2*rows);
        for(unsigned i=0;i<rows;++i) {
            unsigned row=rule_row(&state,first+i);
            unsigned label=row<14 ? SGP_UI_ROW_TEXT+row:HG_RULE+(row==16?45:3+rule_cursor(row));
            assert(plan.ops[2+2*i].id==hg_label(label));
            assert(plan.ops[2+2*i].y==20+i*24 && plan.ops[3+2*i].y==20+i*24);
        }
    }
    unsigned choices = 0;
    for (unsigned i = 0; i < plan.count; ++i) {
        const SettingsDrawOp *op = &plan.ops[i];
        if (op->kind == SETTINGS_DRAW_FRAME) continue;
        if (op->kind == SETTINGS_DRAW_PREVIEW || op->kind == SETTINGS_DRAW_NUMBER) {
            assert(op->units >= 2 && !(op->offset & 1u));
            assert(op->offset + op->units * 2u <= plan.pool_used);
            const unsigned short *words = (const unsigned short *)((const unsigned char *)(pool + 1) + op->offset);
            assert(words[op->units - 1] == 65535);
        }
        if (view == SETTINGS_EXIT_CONFIRM && (op->flags & HG_CHOICE)) {
            unsigned index = choices++;
            assert(index < 2 && op->id == HG_COPY + 2u * hg_txt[22] + 2u + index);
            assert(op->y == 88 + 16 * index && op->w <= 36);
            assert(!!(op->flags & HG_PICKED) == (index == state.choice));
        }
        for (unsigned j = i + 1; j < plan.count; ++j) {
            const SettingsDrawOp *other = &plan.ops[j];
            if (other->kind != SETTINGS_DRAW_FRAME)
                assert(op->x + op->w <= other->x || other->x + other->w <= op->x
                       || op->y + op->h <= other->y || other->y + other->h <= op->y);
        }
    }
    check_version();
    if (view == SETTINGS_EXIT_CONFIRM) assert(choices == 2);
    assert(!!plan.frame == (view == SETTINGS_INFO || view == SETTINGS_EXIT_CONFIRM));
}

static void pages(unsigned origin)
{
    state.info_origin = (SettingsU8)origin;
    for (unsigned i = 0; i < hg_pages(&state); ++i) {
        state.choice = (SettingsU8)i;
        check_layout(SETTINGS_INFO);
    }
}

static void profiles(void)
{
    SettingsSnapshot opened = {0};
    opened.editable_rows = SETTINGS_ALL_ROWS;
    opened.shiny.available = 1;
    for (unsigned profile = 0; profile <= 256; ++profile)
        for (unsigned starter = 0; starter < 2; ++starter)
            for (unsigned pace = 0; pace < 3; ++pace)
                for (unsigned mode = 0; mode < 2; ++mode) {
                    opened.rule_word = profile == 256 ? ~0u : rules_encode(profile);
                    opened.starter_open = starter;
                    opened.plus.pace = pace;
                    opened.shiny.mode = mode;
                    settings_init(&state, &opened);
                    for (unsigned i = 0; i < rule_count(&state); ++i) {
                        state.row = (SettingsU16)rule_row(&state, i);
                        check_layout(SETTINGS_ROOT);
                        pages(SETTINGS_ROOT);
                        state.choice = SETTINGS_EXIT_APPLY;
                        check_layout(SETTINGS_EXIT_CONFIRM);
                        state.choice = SETTINGS_EXIT_DISCARD;
                        check_layout(SETTINGS_EXIT_CONFIRM);
                    }
                }
}

static void menu_colors(void)
{
    SettingsSnapshot opened = {0};
    opened.editable_rows = SETTINGS_ALL_ROWS;
    opened.rule_word = rules_encode(0);
    for (unsigned old = 0; old < 5; ++old) {
        opened.plus.npc = old;
        settings_init(&state, &opened);
        state.row = SETTINGS_NPC;
        for (unsigned color = 0; color < 5; ++color) {
            state.draft.plus.npc = color;
            check_layout(SETTINGS_ROOT);
            pages(SETTINGS_ROOT);
            state.choice = SETTINGS_EXIT_APPLY;
            check_layout(SETTINGS_EXIT_CONFIRM);
            state.choice = SETTINGS_EXIT_DISCARD;
            check_layout(SETTINGS_EXIT_CONFIRM);
        }
        state.view = SETTINGS_ROOT;
        for (unsigned color = 5; color < 256; ++color) {
            state.draft.plus.npc = color;
            assert(!settings_render_build(&request));
        }
    }
}

static void search(void)
{
    SettingsSnapshot opened = {0};
    opened.editable_rows = SETTINGS_ALL_ROWS;
    opened.shiny.available = 1;
    opened.shiny.mode = 1;
    opened.shiny.target = 25;
    opened.shiny.charge = 40;
    opened.shiny.method_mask = 21;
    opened.shiny.counts[0] = 2;
    opened.candidates[0][0] = 25;
    opened.candidates[0][1] = 133;
    settings_init(&state, &opened);
    state.row = SETTINGS_SEARCH_PRO;
    for (unsigned method = 0; method < 5; ++method) {
        state.draft.shiny.method = (SettingsU8)method;
        for (unsigned target = 0; target <= 493; ++target) {
            state.draft.shiny.target = (SettingsU16)target;
            check_layout(SETTINGS_SEARCH);
        }
    }
    for (unsigned row = 0; row < 3; ++row) {
        state.search_row = (SettingsU8)row;
        pages(SETTINGS_SEARCH);
    }
    state.return_view = SETTINGS_SEARCH;
    state.selector_row = SETTINGS_SELECTOR_METHOD;
    state.view = SETTINGS_SELECTOR;
    assert(settings_selector_count(&state) == 3);
    for (unsigned i = 0; i < 3; ++i) {
        state.selector_cursor = (SettingsU16)i;
        state.selector_pending = (SettingsU16)settings_selector_value(&state, i);
        check_layout(SETTINGS_SELECTOR);
    }
}

static void rejects_without_stores(void)
{
    SettingsSnapshot opened = {0};
    settings_init(&state, &opened);
    SettingsRenderPlan old_plan;
    unsigned old_pool[sizeof(pool) / sizeof(*pool)];
    memcpy(&old_plan, &plan, sizeof(plan));
    memcpy(old_pool, pool, sizeof(pool));
    request.pool_bytes = 8;
    assert(!settings_render_build(&request));
    assert(!memcmp(&plan, &old_plan, sizeof(plan)) && !memcmp(pool, old_pool, sizeof(pool)));
    request.pool_bytes = POOL_BYTES;
    memset(widths, 0, sizeof(widths));
    assert(!settings_render_build(&request));
    assert(!memcmp(&plan, &old_plan, sizeof(plan)) && !memcmp(pool, old_pool, sizeof(pool)));
    memset(widths, 16, sizeof(widths));
    assert(!settings_render_build(&request));
    assert(!memcmp(&plan, &old_plan, sizeof(plan)) && !memcmp(pool, old_pool, sizeof(pool)));
}

static void check_style_dirty(void)
{
    SettingsSnapshot opened={0};
    opened.editable_rows=SETTINGS_ALL_ROWS;
    opened.rule_word=rules_encode(0);
    for(unsigned page=0;page<3;page++){
        settings_init(&state,&opened);
        state.row=hg_first(page);
        request.pool_epoch=5;
        check_layout(SETTINGS_ROOT);
        SettingsRenderPlan visible=plan;
        for(unsigned frame=0;frame<20;frame++)for(unsigned style=0;style<5;style++){
            state.draft.native.frame=frame;
            state.draft.plus.npc=style;
            request.pool_epoch=6;
            check_layout(SETTINGS_ROOT);
            assert(plan.ops[0].y==0 && plan.ops[0].x<122 && (plan.ops[0].flags&HG_TITLE));
            assert(plan.ops[0].choice==((frame<<3)|style));
            unsigned full=1;
            unsigned rows=settings_render_dirty(&visible,&plan,0,&full);
            assert(!full && (!!rows==!!(frame || style)));
            if(frame || style)assert((rows&3)==3);
        }
    }
    request.pool_epoch=1;
}

int main(void)
{
    assert(fread(widths, 1, sizeof(widths), stdin) == sizeof(widths));
    assert(fread(text, 1, sizeof(text), stdin) == sizeof(text));
    assert(fread(walking, 1, sizeof(walking), stdin) == sizeof(walking));
    unsigned size = (unsigned)fread(directory, 1, sizeof(directory), stdin);
    assert(size > 104);
    resources = (SettingsRenderCatalog){directory, size, directory[24], directory[25], widths, 509, 1};
    profiles();
    menu_colors();
    check_style_dirty();
    search();
    rejects_without_stores();
    assert(cases > 100000 && peak >= 256 && peak <= POOL_BYTES);
    printf("%u plans, peak %u\n", cases, peak);
}
