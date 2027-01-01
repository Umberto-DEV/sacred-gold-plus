/* Run the actual D-pad wrappers against a small native callback contract. */
#include <assert.h>

#define SGP_PC_CURSOR 0
#define SGP_PC_TRAY 1
#include "ritmo.c"

static unsigned moves, steps, direction;
static int menu;
static CursorSlide prepared;

int PCBox_IsActionMenuOpen(void *unused)
{
    (void)unused;
    return menu;
}

static int update(Work *w, unsigned next)
{
    assert(direction == next);
    ++steps;
    if (w->view->prefix.counter == SCROLL_STEPS) {
        w->view->prefix.counter = 0;
        return 0;
    }
    ++w->view->prefix.counter;
    return 1;
}

int PCBox_UpdateScrollToPrevBox(Work *w) { return update(w, 0); }
int PCBox_UpdateScrollToNextBox(Work *w) { return update(w, 1); }

int PCBox_ScrollToPrevBox(Work *w, int next)
{
    w->view->prefix.update = PCBox_UpdateScrollToPrevBox;
    return next;
}

int PCBox_ScrollToNextBox(Work *w, int next)
{
    w->view->prefix.update = PCBox_UpdateScrollToNextBox;
    return next;
}

void PCBox_TrayGridOnKeyMove(Work *w, uint32_t to, uint32_t from)
{
    assert(to != from);
    ++moves;
    w->view->prefix.pending = PCBox_UpdateScrollToNextBox;
    w->view->prefix.slide = &prepared;
}

static void tray(void)
{
    for (unsigned fault = 0; fault <= 6; ++fault) {
        for (unsigned flags = 0; flags < 4; ++flags) {
            Args args = {.mode = fault == 1 ? 1 : MOVE_POKEMON};
            Grid grid = {.buttons = fault == 2 ? 0 : 1};
            View view = {.prefix.grid = &grid, .cursor_holding = fault != 3};
            Work w = {.args = &args, .view = &view, .tray_open = fault != 4,
                      .selected_slot = fault == 5 ? NO_SLOT : 35};
            unsigned frames = fault == 6 ? 3 : 4;
            prepared = (CursorSlide){2, 8, 63, 5, (frames << 2) | flags};
            moves = 0;
            sgp_pc_tray(&w, 42, 37);
            assert(moves == 1 && view.prefix.slide == &prepared);
            assert(view.prefix.pending == PCBox_UpdateScrollToNextBox);
            assert(prepared.x == 2 && prepared.y == 8);
            assert(prepared.dx == (fault ? 63 : 126) && prepared.dy == (fault ? 5 : 10));
            assert(prepared.flags_and_frames == (((fault ? frames : 2) << 2) | flags));
        }
    }
}

static void title(void)
{
    for (direction = 0; direction < 2; ++direction) {
        for (unsigned fault = 0; fault <= 7; ++fault) {
            Args args = {.mode = fault == 1 ? 1 : MOVE_POKEMON};
            Grid grid = {.buttons = fault != 2, .target = fault == 3 ? 0 : BOX_TITLE};
            View view = {.prefix.grid = &grid, .cursor_holding = fault == 4};
            Work w = {.args = &args, .view = &view, .selected_slot = fault == 5 ? 2 : NO_SLOT,
                      .next_state = fault == 6 ? 3 : MOVE_MODE_INPUT};
            menu = fault == 7;
            IME = direction;
            steps = 0;
            StartScroll begin = direction ? sgp_pc_start_next : sgp_pc_start_prev;
            assert(begin(&w, w.next_state) == w.next_state && IME == direction);
            Update start = view.prefix.update;
            assert(start);
            unsigned cycles = 0;
            while (start(&w)) {
                ++cycles;
                assert(cycles <= 23);
                assert(view.prefix.counter == (fault ? cycles : (cycles == 6 ? 23 : 4 * cycles)));
            }
            assert(cycles == (fault ? 23 : 6) && steps == 24);
            assert(!view.prefix.counter);
        }
    }
}

int main(void)
{
    tray();
    title();
    return 0;
}
