/*
 * Thumb payload for separately enabled PC Box timing changes.
 * Bind the symbols only after checking the exact overlay and its call sites.
 * Cursor hook replaces the Move Pokemon grid callback table entry.
 * Tray hook runs after the native D-pad move with a held icon.
 * Scroll hooks replace only the two calls from the idle title-key branches.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

enum {
    BOX_SLOTS = 30,
    BOX_TITLE = 30,
    MOVE_POKEMON = 2,
    MOVE_MODE_INPUT = 12,
    NO_SLOT = 255,
    SCROLL_STEPS = 23,
};

typedef struct {
    uint8_t x, y, dx, dy;
    uint32_t flags_and_frames;
} CursorSlide;

typedef struct Work Work;
typedef int (*Update)(Work *);
typedef int (*StartScroll)(Work *, int);

typedef struct {
    const void *touch_regions;
    const void *dpad_positions;
    uint32_t buttons;
    uint8_t mode_switch_lag;
    uint8_t target;
} Grid;

typedef struct {
    void *vblank;
    Update volatile update;
    Update pending;
    CursorSlide *slide;
    uint16_t substate;
    volatile uint16_t counter;
    void *bg, *palette, *printer, *messages, *format, *string;
    Grid *grid;
    uint8_t windows[44 * 16];
    void *panels;
} ViewPrefix;

/* The compiled ARM target is 32-bit. Host stubs use the same named fields. */
typedef struct {
    void *object;
    uint32_t transfer[3];
} TextObject;

typedef struct {
    ViewPrefix prefix;
    void *sprite_system, *sprite_manager;
    void *sprites[69];
    void *font;
    TextObject text[2];
    void *yes_no_prompt;
    uint16_t yes_no_handler, reserved;
    uint32_t row_cursor, fade_state, delay;
    int8_t wallpaper_scroll;
    uint8_t wallpaper_buffer, party_panel_lowered, cursor_holding;
} View;

typedef struct {
    uint8_t reserved[8];
    int32_t mode;
} Args;

struct Work {
    const Args *args;
    uint8_t reserved[0x21 - sizeof(const Args *)];
    uint8_t selected_slot;
    uint8_t layout, party_open, tray_open;
    uint8_t reserved2[0x30 - 0x25];
    int32_t next_state;
    View *view;
};

_Static_assert(offsetof(CursorSlide, flags_and_frames) == 4, "cursor flags");
_Static_assert(offsetof(Work, selected_slot) == 0x21, "selected slot");
_Static_assert(offsetof(Work, tray_open) == 0x24, "tray state");
_Static_assert(offsetof(Work, next_state) == 0x30, "next state");
#if UINTPTR_MAX == UINT32_MAX
_Static_assert(offsetof(Grid, buttons) == 8 && offsetof(Grid, target) == 13, "grid state");
_Static_assert(offsetof(ViewPrefix, slide) == 0x0c, "cursor slide");
_Static_assert(offsetof(ViewPrefix, counter) == 0x12, "scroll counter");
_Static_assert(offsetof(ViewPrefix, grid) == 0x2c, "grid");
_Static_assert(offsetof(ViewPrefix, panels) == 0x2f0, "panels");
_Static_assert(offsetof(View, cursor_holding) == 0x44b, "holding");
_Static_assert(offsetof(Work, view) == 0x34, "view");
#endif

#ifndef SGP_PC_TRAY
#define SGP_PC_TRAY 0
#endif
#ifndef SGP_PC_CURSOR
#define SGP_PC_CURSOR 1
#endif
#ifndef SGP_PC_SCROLL
#define SGP_PC_SCROLL 1
#endif

#ifdef SGP_PC_LINKED
#define THUMB(signature, entry) ((signature)(uintptr_t)(entry))
#define PCBox_MoveModeGridOnKeyMove THUMB(void (*)(Work *, uint32_t, uint32_t), BOX_CURSOR_NATIVE)
#define PCBox_TrayGridOnKeyMove THUMB(void (*)(Work *, uint32_t, uint32_t), BOX_TRAY_NATIVE)
#define PCBox_IsActionMenuOpen THUMB(int (*)(void *), BOX_MENU_NATIVE)
#define PCBox_UpdateScrollToPrevBox THUMB(Update, BOX_UPDATE_PREV_NATIVE)
#define PCBox_UpdateScrollToNextBox THUMB(Update, BOX_UPDATE_NEXT_NATIVE)
#define PCBox_ScrollToPrevBox THUMB(StartScroll, BOX_START_PREV_NATIVE)
#define PCBox_ScrollToNextBox THUMB(StartScroll, BOX_START_NEXT_NATIVE)
#else
extern void PCBox_TrayGridOnKeyMove(Work *, uint32_t, uint32_t);
extern void PCBox_MoveModeGridOnKeyMove(Work *, uint32_t new_slot, uint32_t previous_slot);
extern int PCBox_IsActionMenuOpen(void *panels);
extern int PCBox_UpdateScrollToPrevBox(Work *);
extern int PCBox_UpdateScrollToNextBox(Work *);
extern int PCBox_ScrollToPrevBox(Work *, int);
extern int PCBox_ScrollToNextBox(Work *, int);
#endif

#if SGP_PC_CURSOR || SGP_PC_SCROLL
static bool browsing(const Work *work)
{
    const View *view = work->view;
    return work->args->mode == MOVE_POKEMON && work->selected_slot == NO_SLOT
        && !view->cursor_holding && view->prefix.grid->buttons == 1
        && !PCBox_IsActionMenuOpen(view->prefix.panels);
}

#endif

#if SGP_PC_CURSOR
void sgp_pc_cursor(Work *work, uint32_t new_slot, uint32_t previous_slot)
{
    PCBox_MoveModeGridOnKeyMove(work, new_slot, previous_slot);
    if (new_slot >= BOX_SLOTS || previous_slot >= BOX_SLOTS || !browsing(work)) {
        return;
    }
    CursorSlide *slide = work->view->prefix.slide;
    if (slide->flags_and_frames >> 2 == 4 && slide->dx <= 127 && slide->dy <= 127) {
        slide->dx *= 2;
        slide->dy *= 2;
        slide->flags_and_frames = (slide->flags_and_frames & 3) | (2u << 2);
    }
}

#endif

#if SGP_PC_SCROLL
static int scroll_batch(Work *work, Update step)
{
    ViewPrefix *view = &work->view->prefix;
    bool accelerate = work->next_state == MOVE_MODE_INPUT && browsing(work)
        && view->grid->target == BOX_TITLE;
    int running = step(work);
    /* Finish on the next VBlank, after all 23 native positions were drawn. */
    for (unsigned i = 1; i < 4 && running && accelerate && view->counter < SCROLL_STEPS; ++i) {
        running = step(work);
    }
    return running;
}

int sgp_pc_scroll_prev(Work *work)
{
    return scroll_batch(work, PCBox_UpdateScrollToPrevBox);
}

int sgp_pc_scroll_next(Work *work)
{
    return scroll_batch(work, PCBox_UpdateScrollToNextBox);
}

#ifdef SGP_PC_LINKED
#define IME (*(volatile uint16_t *)0x04000208u)
#else
static volatile uint16_t synthetic_ime;
#define IME synthetic_ime
#endif

static __attribute__((noinline)) int start_scroll(Work *work, int next, StartScroll native,
                                                  Update update, Update fast)
{
    ViewPrefix *view = &work->view->prefix;
    bool accelerate = next == MOVE_MODE_INPUT && browsing(work)
        && view->grid->target == BOX_TITLE;
    int state = native(work, next);
    if (!accelerate) {
        return state;
    }

    /* Native may have needed interrupts for loading resources. Hold IME only
     * for the callback handover. If VBlank already ran, retain the native path. */
    uint16_t previous = IME;
    IME = 0;
    if (view->update == update && view->counter == 0) {
        view->update = fast;
    }
    IME = previous;
    return state;
}

int sgp_pc_start_prev(Work *work, int next)
{
    return start_scroll(work, next, PCBox_ScrollToPrevBox, PCBox_UpdateScrollToPrevBox,
                        sgp_pc_scroll_prev);
}

int sgp_pc_start_next(Work *work, int next)
{
    return start_scroll(work, next, PCBox_ScrollToNextBox, PCBox_UpdateScrollToNextBox,
                        sgp_pc_scroll_next);
}
#endif

#if SGP_PC_TRAY
void sgp_pc_tray(Work *work, uint32_t next, uint32_t prev)
{
    /* Native code resolves wrapping, refreshes the thumbnails and installs
     * its own completion callback. Its two unsigned deltas are each at most
     * 255 / 4. Keep both direction bits and the native final snap. */
    PCBox_TrayGridOnKeyMove(work, next, prev);
    View *view = work->view;
    CursorSlide *slide = view->prefix.slide;
    if (work->args->mode == MOVE_POKEMON && work->tray_open == 1
        && work->selected_slot < 36 && view->cursor_holding == 1
        && view->prefix.grid->buttons == 1 && slide && slide->flags_and_frames >> 2 == 4) {
        slide->dx *= 2;
        slide->dy *= 2;
        slide->flags_and_frames = (slide->flags_and_frames & 3) | (2u << 2);
    }
}
#endif
