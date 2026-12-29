#include <assert.h>
#include "core.h"
#define GET_BAG(p) ((const CapBag *)(p))
#include "disk.h"

int main(void) {
    CapBag bag = {0};
    CapSlot *s = cap_pocket(&bag, 3);
    assert(s == bag.slots + 324 && cap_count(3) == 102);
    for (u16 id = 420; id < 428; ++id)
        for (u32 i = 0; i < 594; ++i)
            for (u16 n = 0; n <= 99; ++n) {
                bag.slots[i] = (CapSlot){id, n};
                assert(DISK(&bag, id) == !!cap_quantity(s, 102, id));
                assert(!DISK(&bag, id+1));
                bag.slots[i] = (CapSlot){0, 0};
            }
    s[0] = (CapSlot){422, 0};
    s[101] = (CapSlot){422, 99};
    assert(!DISK(&bag, 422));
    CapSlot native[487] = {0}, snapshot[487] = {0};
    cap_reconcile(&bag, native, snapshot);
    native[215] = (CapSlot){328, 99};
    cap_reconcile(&bag, native, snapshot);
    assert(DISK(&bag, 422));
}
