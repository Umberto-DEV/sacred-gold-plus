#include <assert.h>
#include <stddef.h>
#include <string.h>

static void check_load_matrix(void)
{
    static const unsigned guards[] = {0, SGP_GUARD};
    for (unsigned g = 0; g < 2; ++g) {
        for (unsigned load = 0; load < 256; ++load) {
            for (unsigned npc = 0; npc < 256; ++npc) {
                memset(&host_plus, 0xA7, sizeof(host_plus));
                host_plus.guard = guards[g];
                host_plus.load_status = load;
                host_plus.chunk.npc = npc;
                const SgpStato before = host_plus;
                host_npc = (SgpNpcStato){.guardia = SGP_GUARD, .tetto = 1};
                s16 list[] = {101, 10, 102};
                unsigned active = g && (load == SGP_LOAD_ABSENT || load == SGP_LOAD_VALID);
                sgp_npc_tetto(list);
                assert(memcmp(&before, &host_plus, sizeof(before)) == 0);
                assert(list[0] == 101 && list[2] == 102 && list[1] == (active ? 1 : 10));
                assert(host_npc.attivo == active && host_npc.giri == 1);
                assert(host_npc.clamp == active && host_npc.salvato == (active ? 10 : 0));
            }
        }
    }
}

static void check_transitions(void)
{
    static const unsigned unusable[] = {SGP_LOAD_NONE, SGP_LOAD_REJECT, 4, 255};
    for (unsigned i = 0; i < sizeof(unusable)/sizeof(unusable[0]); ++i) {
        s16 list[] = {101, 10, 102};
        host_plus = (SgpStato){.guard = SGP_GUARD, .load_status = SGP_LOAD_VALID};
        host_npc = (SgpNpcStato){.guardia = SGP_GUARD, .tetto = 1};
        sgp_npc_tetto(list);
        sgp_npc_tetto(list);
        assert(list[1] == 1 && host_npc.clamp == 1 && host_npc.salvato == 10);
        host_plus.load_status = unusable[i];
        sgp_npc_tetto(NULL);
        assert(host_npc.salvato == 10 && host_npc.attivo == 0);
        sgp_npc_tetto(list);
        assert(list[1] == 10 && host_npc.salvato == 0);
        list[1] = 4;
        sgp_npc_tetto(list);
        assert(list[1] == 4 && host_npc.clamp == 1);
    }
    s16 list[] = {101, 10, 102};
    host_plus = (SgpStato){.guard = SGP_GUARD, .load_status = SGP_LOAD_ABSENT};
    host_npc = (SgpNpcStato){.tetto = 1, .salvato = 8, .giri = 4};
    const SgpNpcStato before = host_npc;
    sgp_npc_tetto(list);
    assert(list[1] == 10 && memcmp(&before, &host_npc, sizeof(before)) == 0);
    host_npc.guardia = SGP_GUARD;
    host_npc.tetto = 0;
    sgp_npc_tetto(list);
    assert(list[1] == 8 && host_npc.attivo == 1 && host_npc.salvato == 0);
    host_npc.tetto = 1;
    sgp_npc_tetto(NULL);
    assert(host_npc.salvato == 0 && host_npc.clamp == 0);
    list[1] = -1;
    sgp_npc_tetto(list);
    assert(list[1] == -1 && host_npc.clamp == 0);
    list[1] = 8;
    sgp_npc_tetto(list);
    host_plus.guard = 0;
    sgp_npc_tetto(list);
    assert(list[1] == 8 && host_npc.attivo == 0 && host_npc.salvato == 0);
}

int main(void)
{
    check_load_matrix();
    check_transitions();
    return 0;
}
