/* Let the cursor take its two native steps during the panel redraw. The
 * regular wait still owns the final snap and releases the slide allocation. */
#include <stddef.h>
#include <stdint.h>

struct Work;
typedef int (*Update)(struct Work *);
typedef void (*Prepare)(struct Work *, uint32_t, uint32_t);

struct Slide {
    uint8_t x, y, dx, dy;
    volatile uint32_t flags_frames;
};

struct Cell {
    void *tilemap;
    volatile uint16_t flags;
    uint8_t rest[10];
};

struct Panels {
    void *bg;
    struct Cell *cells;
};

struct Grid {
    const void *touch, *positions;
    uint32_t buttons;
    uint8_t mode_lag, target, previous;
};

struct View {
    void *vblank;
    Update volatile update, pending;
    struct Slide *volatile slide;
    uint8_t native_state[0x1c];
    struct Grid *grid;
    uint8_t windows[44 * 16];
    const struct Panels *panels;
    uint8_t native_sprites[0x44b-0x2f4];
    uint8_t holding;
    uint8_t native_graphics[0x88d2-0x44c];
    volatile uint16_t sprite_lock;
};

struct Args {
    uint8_t prefix[8];
    uint32_t mode;
};

struct Work {
    const struct Args *args;
    uint8_t prefix[0x21-sizeof(const struct Args *)];
    uint8_t selected, layout, party_open, tray_open;
    uint8_t native_state[0x34-0x25];
    struct View *view;
};

#if UINTPTR_MAX == UINT32_MAX
_Static_assert(sizeof(struct Slide) == 8 && sizeof(struct Cell) == 16, "cursor / panel record");
_Static_assert(offsetof(struct Cell, flags) == 4 && offsetof(struct Panels, cells) == 4, "panel layout");
_Static_assert(offsetof(struct Grid, buttons) == 8 && offsetof(struct Grid, target) == 13
               && offsetof(struct Grid, previous) == 14, "grid layout");
_Static_assert(offsetof(struct View, update) == 4 && offsetof(struct View, pending) == 8
               && offsetof(struct View, slide) == 12 && offsetof(struct View, grid) == 0x2c
               && offsetof(struct View, panels) == 0x2f0 && offsetof(struct View, holding) == 0x44b
               && offsetof(struct View, sprite_lock) == 0x88d2, "view layout");
_Static_assert(offsetof(struct Work, selected) == 0x21 && offsetof(struct Work, party_open) == 0x23
               && offsetof(struct Work, tray_open) == 0x24 && offsetof(struct Work, view) == 0x34,
               "work layout");
#endif

#ifdef BOX_EARLY_LINKED
#define PREPARE ((Prepare)(uintptr_t)0x023DA501)
#define NATIVE_UPDATE ((Update)(uintptr_t)0x021E9F21)
#define IME (*(volatile uint16_t *)0x04000208u)
#define AFTER_PREPARE(work) ((void)(work))
#else
void host_prepare(struct Work *, uint32_t, uint32_t);
int host_update(struct Work *);
void host_after_prepare(struct Work *);
static volatile uint16_t host_ime;
#define PREPARE host_prepare
#define NATIVE_UPDATE host_update
#define IME host_ime
#define AFTER_PREPARE(work) host_after_prepare(work)
#endif

static int early_update(struct Work *work)
{
    const struct View *view = work->view;
    const struct Slide *slide = view->slide;
    if (!slide || view->pending != NATIVE_UPDATE || (slide->flags_frames >> 2) == 0) {
        return 0;
    }
    /* The native step also ticks Summary. A stationary cell makes that tick read-only. */
    if (view->sprite_lock || (view->panels->cells[15].flags >> 13)) {
        return 1;
    }
    return NATIVE_UPDATE(work);
}

void early_grid(struct Work *work, uint32_t next, uint32_t previous)
{
    PREPARE(work, next, previous);
    AFTER_PREPARE(work);
    struct View *view = work->view;
    /* Two frames, checked in the critical section below, prove that the
     * linked cursor preparation passed its mode, menu, selection and holding guards. */
    if (next >= 30 || previous >= 30 || next == previous || work->party_open || work->tray_open ||
        view->sprite_lock) {
        return;
    }
    uint16_t previous_ime = IME;
    if (!previous_ime) {
        return;
    }
    IME = 0;
    const struct Slide *slide = view->slide;
    if (!view->update && view->pending == NATIVE_UPDATE && slide && slide->flags_frames >> 2 == 2) {
        view->update = early_update;
    }
    IME = previous_ime;
}
