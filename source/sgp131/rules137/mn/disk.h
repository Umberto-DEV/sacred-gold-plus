#include "core.h"

/* sgp_cap_get already reconciles the native and expanded pockets. */
static int DISK(void *save, u32 id) {
    const CapBag *bag = GET_BAG(save);
    const CapSlot *tm = bag->slots + 252 + 42 + 30;
    for (u32 i = 0; i < 102; ++i)
        if (tm[i].id == id)
            return tm[i].quantity != 0;
    return 0;
}
