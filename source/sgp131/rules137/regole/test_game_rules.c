#include <assert.h>
#include "transaction.h"
#include "../rules_profile.h"

typedef struct {
    unsigned species, corrupt, egg, iv, ev, calcs, added, finished;
} Mon;
static unsigned mask, gains;

static unsigned read_stat(void *p, int id, void *aux) {
    Mon *m = p;
    assert(!aux && (id == 5 || id == 3 || id == 76));
    return id == 5 ? m->species : id == 3 ? m->corrupt : m->egg;
}

static void write_stat(void *p, int id, const void *value) {
    Mon *m = p;
    unsigned n = *(const unsigned *)value;
    if (id == 175) {
        assert(!m->iv && n == 0x3FFFFFFF);
        m->iv++;
    } else {
        assert(id >= 13 && id <= 18 && !n);
        m->ev |= 1u << (id-13);
    }
}

static int add(void *party, Mon *m) {
    assert(!party && m->calcs == m->iv);
    ++m->added;
    return 17;
}

#define RULES_HOST
#define FN(addr,type) stub_##addr
#define stub_0x023CA600() mask
#define stub_0x023D126C read_stat
#define stub_0x0206EC40 write_stat
#define stub_0x0206E250(p) (++((Mon *)(p))->calcs)
#define stub_0x02074524 add
#define stub_0x02073AE4(p) (++((Mon *)(p))->finished)
#define stub_0x023D190C(p,i,s,f) do { assert(!(p) && !(i) && (s) == 1 && !(f)); ++gains; } while (0)
#define stub_0x023D17D8(v,o,d) ((v)+(o)+(d))
#define stub_0x023D1870(p,i,m,h) (!(p) && (i) && !(m) && (h))
#define stub_0x023D02CE(t,p,a) ((t) == (a) && !(p))
#define stub_0x023D0EDC(a,c,m,r,p) ((a) || (c) || (m) || !(r) ? -1 : (int)(*(p) = 300))
#define stub_0x023D0324(j,p) ((j)->active + (p))
#include "game_rules.c"

int main(void) {
    for (unsigned stored = 0; stored < 128; ++stored) {
        unsigned flags = stored & 64 ? stored : 0;
        mask = rules_effective(rules_encode(stored));
        Mon starter = {.species=152}, caught = {.species=323};
        assert(rules_starter(0, &starter) == 17 && starter.added == 1);
        assert(rules_caught(0, &caught) == 17 && caught.added == 1);
        assert(starter.iv == !!(flags & 1) && caught.iv == !!(flags & 2));
        assert(!starter.ev && !caught.ev);
        unsigned types[] = {0, 1, 3, 0x13, 0x4B, 0x801, 0x81};
        for (unsigned i = 0; i < 7; ++i)
            for (unsigned slot = 0; slot < 4; ++slot) {
                unsigned enemy = i > 0 && i < 6 && (slot & 1);
                Mon m = {.species=19};
                finish_trainer(&m, slot, types[i]);
                assert(m.finished == 1 && m.iv == (enemy && (flags & 4)));
                assert(m.ev == ((enemy && (flags & 16)) ? 63u : 0));
            }
        int stop = !!(flags & 8);
        gains = 0;
        rules_battle(0, 0, 1, 0);
        assert(gains == (unsigned)!stop);
        assert(rules_scalar(10, 0, 1) == (stop ? -1 : 11));
        assert(rules_scalar(10, 0, -1) == 9);
        for (unsigned item = 44; item <= 53; ++item)
            assert(rules_canuse(0, item, 0, 1) == !(stop && ((item >= 45 && item <= 49) || item == 52)));
        sgp_training_request request = {.kind=SGP_TRANSACTION_EV, .target={1}};
        unsigned paid = 0;
        assert(rules_confirm(0, 0, 0, &request, &paid) == (stop ? SGP_TRAIN_INVALID : 300));
        assert(paid == (stop ? 0u : 300u));
        request.expected[0] = 2;
        assert(rules_confirm(0, 0, 0, &request, &paid) == 300);
        sgp_train_job job = {.kinds=SGP_TRAIN_EV};
        assert(rules_enroll(&job, 0) == (stop ? SGP_TRAIN_INVALID : 0));
        job.kinds = 1;
        assert(rules_enroll(&job, 0) == 0);
    }
    Mon invalid[] = {{0}, {.species=494}, {.species=1,.corrupt=1}, {.species=1,.egg=1}};
    mask = 63;
    for (unsigned i = 0; i < 4; ++i) {
        rules_caught(0, &invalid[i]);
        finish_trainer(&invalid[i], 1, 1);
        assert(!invalid[i].iv && !invalid[i].ev && !invalid[i].calcs);
    }
}
