#include "state.h"
#include "../rules_profile.h"
#include "native.h"

#define ENTRY __attribute__((used, noinline))
enum { READY, WITHDRAW_EV, CANCEL_EV, UNREADABLE };

/* Called before commit only on an effective 0 -> 1 transition for stop EV.
 * The Oak entry has no previous courses and precedes training initialization.
 * Do not call ensure(), read flash, advance clocks or consume a preview. */
ENTRY unsigned rules_ev_guard(const void *save, unsigned new_game) {
    if (!save || new_game > 1) return UNREADABLE;
    if (new_game) return READY;

    const TrainingState *s = TRAINING;
    const sgp_train_journal *j = &s->journal;
    if (s->magic != 0x31544E52 || s->save != save || s->writable != 1 ||
        s->record_status > SGP_TRAIN_VALID || s->preview_valid > 1 ||
        j->flags > SGP_TRAIN_SHINY_ONLY || s->enabled != !j->flags ||
        j->initialization_version != 1 || j->reserved || !j->next_serial ||
        j->default_clock > SGP_TRAIN_RTC ||
        (j->jobs[0].active && j->jobs[0].serial == j->jobs[1].serial))
        return UNREADABLE;

    /* record_status can still be ERASED after the first enrollment.
     * Test active, not remaining time. Settlement only happens on retrieval. */
    unsigned reason = READY;
    for (unsigned i = 0; i < 2; ++i) {
        const sgp_train_job *job = &j->jobs[i];
        if (VALIDATE(job, j->policy) != SGP_TRAIN_OK ||
            (job->active && (!s->enabled || job->serial >= j->next_serial)))
            return UNREADABLE;
        if (job->active && (job->kinds & SGP_TRAIN_EV)) reason = WITHDRAW_EV;
    }
    if (s->preview_valid) {
        const sgp_training_request *r = &s->request;
        if (!s->enabled || s->preview_slot >= 6 || r->kind > SGP_TRANSACTION_EV ||
            !r->species || r->species > 493 || r->policy != j->policy || r->reserved)
            return UNREADABLE;
        if (reason == READY && r->kind == SGP_TRANSACTION_EV)
            for (unsigned i = 0; i < 6; ++i)
                if (r->target[i] > r->expected[i]) return CANCEL_EV;
    }
    return reason;
}

/* This call follows compatibility, move selection and the native HM test.
 * All other Bag_TakeItem callers still point directly at the native entry. */
ENTRY int rules_take(void *bag, u16 item, u16 count, u32 heap) {
    if (item >= 328 && item <= 419 && count == 1 && (MASK() & RULES_MACHINES)) return 1;
    return TAKE(bag, item, count, heap);
}
