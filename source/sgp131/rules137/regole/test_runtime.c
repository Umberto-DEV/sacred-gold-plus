#include <stdio.h>
#include <string.h>
#include "state.h"
#include "../rules_profile.h"

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr, "%d: %s\n", __LINE__, #expr); return 1; } } while (0)

static unsigned save, other, raw, calls, qty;
static TrainingState live;
#define SGP_RULES_NATIVE_H
#define TRAINING (&live)
#define VALIDATE sgp_train_job_validate
#define MASK() rules_effective(raw)
static unsigned id, count, heap;
static void *bag;
static int TAKE(void *p, u16 item, u16 amount, u32 h) {
    ++calls;
    id = item; count = amount; heap = h; bag = p;
    if (amount > qty) return 0;
    qty -= amount;
    return 1;
}

#include "runtime.c"

static void reset(void) {
    memset(&live, 0, sizeof live);
    live.magic = 0x31544E52;
    live.save = &save;
    live.record_status = SGP_TRAIN_VALID;
    live.writable = live.enabled = 1;
    sgp_train_defaults(&live.journal);
}

static void course(unsigned i, unsigned kinds) {
    sgp_train_job *job = &live.journal.jobs[i];
    job->active = 1;
    job->serial = live.journal.next_serial++;
    job->species = 9;
    job->kinds = kinds;
    job->start_level = 50;
    job->target_level = (kinds & 1) ? 100 : 50;
    job->stat = 255;
    if (kinds & 2) {
        job->stat = 5;
        job->target_evs[5] = 64;
        job->ev_points = 32;
        job->ev_period = 3600;
    }
}

static int courses(void) {
    for (unsigned i = 0; i < 2; ++i) {
        for (unsigned kinds = 1; kinds <= 3; ++kinds) {
            reset();
            course(i, kinds);
            CHECK(sgp_train_job_validate(&live.journal.jobs[i], 0) == 0);
            TrainingState before = live;
            CHECK(rules_ev_guard(&save, 0) == (kinds == 1 ? 0u : 1u));
            CHECK(!memcmp(&before, &live, sizeof live));
            live.journal.jobs[i].credited = (kinds & 1) ? 360000 : 7200;
            CHECK(rules_ev_guard(&save, 0) == (kinds == 1 ? 0u : 1u));
            course(1-i, 1);
            CHECK(rules_ev_guard(&save, 0) == (kinds == 1 ? 0u : 1u));
            live.journal.jobs[i].active = 0; /* dirty inactive slot */
            CHECK(rules_ev_guard(&save, 0) == 3);
        }
    }
    reset();
    course(0, 1); course(1, 1);
    live.journal.jobs[1].serial = live.journal.jobs[0].serial;
    CHECK(rules_ev_guard(&save, 0) == 3);
    reset();
    course(0, 3); course(1, 1);
    sgp_train_job enrolled = live.journal.jobs[0];
    CHECK(sgp_train_withdraw(live.journal.jobs, 0, 0, &enrolled) == 0);
    CHECK(rules_ev_guard(&save, 0) == 0);
    return 0;
}

static int pending(void) {
    reset();
    sgp_training_request *r = &live.request;
    r->species = 1;
    r->kind = SGP_TRANSACTION_EV;
    live.preview_valid = 1;
    for (unsigned i = 0; i < 6; ++i) {
        r->expected[i] = 20;
        CHECK(rules_ev_guard(&save, 0) == 0); /* pure reduction */
        r->target[i] = 21;
        TrainingState before = live;
        CHECK(rules_ev_guard(&save, 0) == 2);
        CHECK(!memcmp(&live, &before, sizeof live));
        r->target[i] = 0;
    }
    r->target[5] = 31;
    r->kind = SGP_TRANSACTION_IV;
    CHECK(rules_ev_guard(&save, 0) == 0);
    r->kind = 2;
    CHECK(rules_ev_guard(&save, 0) == 3);
    r->kind = SGP_TRANSACTION_EV;
    live.preview_slot = 6;
    CHECK(rules_ev_guard(&save, 0) == 3);
    live.preview_valid = 0;
    CHECK(rules_ev_guard(&save, 0) == 0); /* cancellation */
    return 0;
}

static int records(void) {
    memset(&live, 0, sizeof live);
    CHECK(rules_ev_guard(&save, 0) == 3);
    CHECK(rules_ev_guard(&save, 1) == 0);
    CHECK(rules_ev_guard(NULL, 1) == 3);
    reset();
    CHECK(rules_ev_guard(&other, 0) == 3);
    CHECK(rules_ev_guard(&save, 2) == 3);
    CHECK(rules_ev_guard(&save, 0) == 0);
    live.journal.default_clock = 2;
    CHECK(rules_ev_guard(&save, 0) == 3);
    reset();
    live.writable = 0;
    CHECK(rules_ev_guard(&save, 0) == 3);
    reset();
    live.enabled = 0;
    live.journal.flags = SGP_TRAIN_SHINY_ONLY;
    CHECK(rules_ev_guard(&save, 0) == 0);
    live.record_status = SGP_TRAIN_ERASED;
    CHECK(rules_ev_guard(&save, 0) == 0);
    for (unsigned s = 2; s <= 5; ++s) {
        live.record_status = s;
        CHECK(rules_ev_guard(&save, 0) == 3);
    }
    reset();
    live.record_status = SGP_TRAIN_ERASED; /* first enrollment before SAVE */
    course(1, 3);
    CHECK(rules_ev_guard(&save, 0) == 1);
    live.journal.policy = 3;
    CHECK(rules_ev_guard(&save, 0) == 3);
    return 0;
}

static int machines(void) {
    for (unsigned stored = 0; stored < 128; ++stored) {
        raw = 0x32564700 | stored;
        for (unsigned item = 327; item <= 428; ++item) {
            int keep = (stored & 32) && item >= 328 && item <= 419;
            unsigned stock[] = {1, 2, 98, 99};
            for (unsigned i = 0; i < 4; ++i) {
                qty = stock[i]; calls = 0;
                CHECK(rules_take(&save, item, 1, 12) == 1);
                CHECK(qty == stock[i] - !keep);
                CHECK(calls == (unsigned)!keep);
                CHECK(keep || (bag == &save && id == item && count == 1 && heap == 12));
            }
        }
    }
    raw = 0x3256477f;
    qty = 1;
    CHECK(rules_take(&other, 328, 2, 9) == 0);
    CHECK(qty == 1 && bag == &other && id == 328 && count == 2 && heap == 9);
    CHECK(rules_take(&save, 328, 1, 12) == 1 && qty == 1);
    CHECK(rules_take(&save, 328, 1, 12) == 1 && qty == 1);
    raw = 0x31564720; /* unknown profile */
    CHECK(rules_take(&save, 328, 1, 12) == 1 && qty == 0);
    raw = 0;
    CHECK(rules_take(&save, 328, 1, 12) == 0 && qty == 0);
    return 0;
}

int main(void) {
    return courses() | pending() | records() | machines();
}
