#include <assert.h>
#include <stdbool.h>
#include <string.h>

#include "anticipo.c"

static struct Slide tmp;
static struct Grid grid;
static struct Cell cells[17];
static struct Panels panels;
static struct View view;
static struct Args args;
static struct Work work;
static bool menu_open, corrupt_pending, allocation_missing, before_arm_tick;
static unsigned prepares, steps, finalizations, panel_accesses, sound_events, releases;

static void vblank(void)
{
    if (host_ime && view.update && !view.update(&work)) {
        view.update = 0;
    }
}

static int foreign_update(struct Work *w)
{
    assert(w == &work);
    return 1;
}

void host_prepare(struct Work *w, uint32_t next, uint32_t previous)
{
    assert(w == &work);
    ++prepares;
    tmp.flags_frames = 4u << 2 | 3;
    if (next < 30 && previous < 30 && args.mode == 2 && work.selected == 255 && !view.holding &&
        grid.buttons == 1 && !menu_open) {
        tmp.flags_frames = 2u << 2 | 3;
    }
    view.slide = allocation_missing ? 0 : &tmp;
    view.pending = corrupt_pending ? foreign_update : host_update;
}

int host_update(struct Work *w)
{
    assert(w == &work && releases == 0 && view.slide == &tmp);
    if (tmp.flags_frames >> 2) {
        ++steps;
        tmp.flags_frames -= 4;
        return 1;
    }
    ++finalizations;
    return 0;
}

void host_after_prepare(struct Work *w)
{
    assert(w == &work);
    if (before_arm_tick) {
        vblank();
    }
}

static void reset(void)
{
    memset(&view, 0, sizeof(view));
    memset(cells, 0, sizeof(cells));
    grid.buttons = 1;
    panels.cells = cells;
    view.grid = &grid;
    view.panels = &panels;
    args.mode = 2;
    work = (struct Work){.args = &args, .selected = 255, .view = &view};
    host_ime = 1;
    menu_open = corrupt_pending = allocation_missing = before_arm_tick = false;
    prepares = steps = finalizations = panel_accesses = sound_events = releases = 0;
}

static void native_show_and_wait(unsigned boundary_tick)
{
    assert(view.pending == host_update && prepares == 1);
    ++panel_accesses;
    ++sound_events;
    Update published = view.pending;
    if (boundary_tick == 0) {
        vblank();
    }
    view.update = published;
    if (boundary_tick == 1) {
        vblank();
    }
    view.pending = 0;
    if (boundary_tick == 2) {
        vblank();
    }
    for (unsigned i = 0; i < 5; ++i) {
        vblank();
    }
    assert(!view.update && steps == 2 && finalizations == 1 && panel_accesses == 1 && sound_events == 1);
    assert(view.slide == &tmp && releases == 0);
    ++releases;
    vblank();
    assert(finalizations == 1 && releases == 1);
}

static void intervals(void)
{
    for (unsigned ticks = 0; ticks <= 5; ++ticks) {
        for (unsigned blocker = 0; blocker < 3; ++blocker) {
            for (unsigned handover = 0; handover < 4; ++handover) {
                reset();
                before_arm_tick = true;
                early_grid(&work, 1, 0);
                assert(view.update == early_update && view.pending == host_update && host_ime == 1);
                for (unsigned i = 0; i < ticks; ++i) {
                    view.sprite_lock = blocker == 1;
                    cells[15].flags = blocker == 2 ? (uint16_t)(1u << 13) : 0;
                    vblank();
                }
                assert(steps == (blocker ? 0 : (ticks < 2 ? ticks : 2)) && finalizations == 0 && releases == 0);
                assert(view.pending == host_update && (tmp.flags_frames & 3) == 3);
                view.sprite_lock = 0;
                cells[15].flags = 0;
                native_show_and_wait(handover);
            }
        }
    }
}

static void fallback(unsigned test)
{
    reset();
    uint32_t next = 1, previous = 0;
    switch (test) {
    case 0: next = 30; break;
    case 1: previous = 30; break;
    case 2: previous = next; break;
    case 3: args.mode = 3; break;
    case 4: work.selected = 0; break;
    case 5: view.holding = 1; break;
    case 6: menu_open = true; break;
    case 7: grid.buttons = 0; break;
    case 8: view.sprite_lock = 1; break;
    case 9: work.party_open = 1; break;
    case 10: work.tray_open = 1; break;
    case 11: view.update = foreign_update; before_arm_tick = true; break;
    case 12: corrupt_pending = true; break;
    case 13: allocation_missing = true; break;
    case 14: host_ime = 0; break;
    default: assert(false);
    }
    uint16_t ime = host_ime;
    early_grid(&work, next, previous);
    assert(view.update == (test == 11 ? foreign_update : 0) && host_ime == ime);
    assert(view.pending == (test == 12 ? foreign_update : host_update));
    assert(prepares == 1 && steps == 0 && finalizations == 0 && releases == 0 && sound_events == 0);
}

int main(void)
{
    _Static_assert(sizeof(host_ime) == 2, "IME halfword");
    intervals();
    for (unsigned value = 0; value <= UINT16_MAX; ++value) {
        reset();
        host_ime = (uint16_t)value;
        early_grid(&work, 1, 0);
        assert(host_ime == value && view.pending == host_update);
        assert(view.update == (value ? early_update : 0));
        assert(prepares == 1 && steps == 0 && finalizations == 0);
    }
    for (unsigned test = 0; test < 15; ++test) {
        fallback(test);
    }
    return 0;
}
