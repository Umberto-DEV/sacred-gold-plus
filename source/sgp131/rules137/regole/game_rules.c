/* Rules for newly acquired and temporarily generated Pokemon only.
 * All addresses below are Thumb entry points on the authenticated 1.3.6 base. */
#include "transaction.h"

typedef sgp_train_u8 u8;
typedef sgp_train_u16 u16;
typedef sgp_train_u32 u32;
#ifndef RULES_HOST
#define FN(address, type) ((type)((address) | 1u))
#endif
#define MASK FN(0x023CA600, u32 (*)(void))
#define GET FN(0x023D126C, u32 (*)(void *, int, void *))
#define SET FN(0x0206EC40, void (*)(void *, int, const void *))
#define CALC FN(0x0206E250, void (*)(void *))
#define ADD FN(0x02074524, int (*)(void *, void *))
#define FINISH FN(0x02073AE4, void (*)(void *))
#define ENTRY __attribute__((used, noinline))

enum { STARTER = 1, CAUGHT = 2, TRAINER_IV = 4, STOP_GAINS = 8, TRAINER_EV = 16 };

static int valid(void *mon) {
    u32 species = GET(mon, 5, 0);
    return species && species <= 493 && !GET(mon, 3, 0) && !GET(mon, 76, 0);
}

static ENTRY void perfect(void *mon) {
    u32 ivs = 0x3FFFFFFF;
    SET(mon, 175, &ivs); /* All six IVs, preserving egg and nickname flags. */
}

static void write_six(void *mon, int first, u32 value) {
    for (int i = 0; i != 6; ++i) SET(mon, first+i, &value);
}

static ENTRY int acquire(void *party, void *mon, u32 bit) {
    if ((MASK() & bit) && valid(mon)) {
        perfect(mon);
        /* Native CALC keeps the HP deficit and preserves fainting. The same
         * mon feeds storage if the party is already full. */
        CALC(mon);
    }
    return ADD(party, mon);
}

ENTRY int rules_starter(void *party, void *mon) { return acquire(party, mon, STARTER); }
ENTRY int rules_caught(void *party, void *mon) { return acquire(party, mon, CAUGHT); }

/* Only battle types emitted by SetupAndStartTrainerBattle at 02051370.
 * Both partners in a local tag fight can use trainer data, but index 2
 * belongs to the player's ally. No link, facility or wildcard mask. */
static ENTRY void finish_trainer(void *mon, unsigned index, u32 type) {
    if ((index == 1 || index == 3) &&
        (type == 1 || type == 3 || type == 0x13 || type == 0x4B || type == 0x801)) {
        u32 flags = MASK();
        if ((flags & (TRAINER_IV | TRAINER_EV)) && valid(mon)) {
            if (flags & TRAINER_IV) perfect(mon);
            if (flags & TRAINER_EV) write_six(mon, 13, 0);
        }
    }
    /* Restores the native ability, stat calculation and friendship path. */
    FINISH(mon);
}

#ifndef RULES_HOST
/* The four format-specific sites share the same 02073604 frame.
 * Read the caller's slot before any stack adjustment, r4 = BattleSetup. */
__attribute__((naked, used)) void rules_trainer(void) {
    __asm__ volatile("ldr r1,[sp,#16]\n ldr r2,[r4]\n push {r3,lr}\n"
                     "bl finish_trainer\n pop {r3,pc}\n");
}
#endif

ENTRY void rules_battle(void *party, int slot, u32 species, u32 form) {
    if (!(MASK() & STOP_GAINS))
        FN(0x023D190C, void (*)(void *, int, u32, u32))(party, slot, species, form);
}

ENTRY int rules_scalar(int value, int others, int delta) {
    if (delta > 0 && (MASK() & STOP_GAINS)) return -1;
    return FN(0x023D17D8, int (*)(int, int, int))(value, others, delta);
}

ENTRY int rules_canuse(void *mon, u16 item, int move, u32 heap) {
    if (((item >= 45 && item <= 49) || item == 52) && (MASK() & STOP_GAINS)) return 0;
    return FN(0x023D1870, int (*)(void *, u16, int, u32))(mon, item, move, heap);
}

static int blocked(const sgp_training_request *request) {
    if (request->kind == SGP_TRANSACTION_EV && (MASK() & STOP_GAINS))
        for (int i = 0; i != 6; ++i)
            if (request->target[i] > request->expected[i]) return 1;
    return 0;
}

/* Op 3 has already taken its snapshot and cleared preview_valid. Only the
 * six scratch target bytes are rolled back to avoid quoting a bogus price. */
ENTRY int rules_preview(const u8 *target, u8 policy, u8 *after) {
    const sgp_training_request *request = (const sgp_training_request *)0x023D3100;
    _Static_assert(__builtin_offsetof(sgp_training_request, target) == 22, "preview ABI");
    if (target == request->target && after == target && blocked(request)) {
        for (int i = 0; i != 6; ++i) after[i] = request->expected[i];
        return SGP_TRAIN_INVALID;
    }
    return FN(0x023D02CE, int (*)(const u8 *, u8, u8 *))(target, policy, after);
}

/* A stale preview cannot authorize a debit after the rule changes. Op 4
 * supplies the fifth argument on the stack and clears the preview on exit. */
ENTRY int rules_confirm(const sgp_training_native_api *api, void *context,
                        void *mon, const sgp_training_request *request, u32 *paid) {
    if (blocked(request)) return SGP_TRAIN_INVALID;
    return FN(0x023D0EDC, __typeof__(&sgp_training_transaction))(api, context, mon, request, paid);
}

/* Only admission of a new EV job. No effect on already enrolled jobs,
 * deposits, retrievals or level-only courses. */
ENTRY int rules_enroll(const sgp_train_job *job, u8 policy) {
    _Static_assert(__builtin_offsetof(sgp_train_job, kinds) == 16, "Day Care ABI");
    if ((job->kinds & SGP_TRAIN_EV) && (MASK() & STOP_GAINS)) return SGP_TRAIN_INVALID;
    return FN(0x023D0324, __typeof__(&sgp_train_job_validate))(job, policy);
}
